"use client";

import { useState, useEffect } from "react";
import { useAuth } from "@/components/auth/AuthProvider";
import { apiClient } from "@/helper/commonHelper";
import { useToast } from "@/components/ui/ToastProvider";
import {
  Brain,
  Upload,
  BarChart3,
  Users,
  Shield,
  RefreshCw,
  Download,
  Eye,
  EyeOff,
  CheckCircle,
  XCircle,
} from "lucide-react";

const ModelDashboard = () => {
  const { user } = useAuth();
  const { showToast } = useToast();

  const [consent, setConsent] = useState({
    share_updates: false,
    receive_updates: false,
  });

  const [globalModel, setGlobalModel] = useState(null);
  const [localModels, setLocalModels] = useState([]);
  const [userData, setUserData] = useState({
    data_count: 0,
    public_data: 0,
  });

  const [loading, setLoading] = useState({
    consent: false,
    models: false,
  });

  useEffect(() => {
    if (user) {
      fetchConsent();
      fetchModels();
      fetchGlobalModel();
    }
  }, [user]);

  const fetchConsent = async () => {
    try {
      const response = await apiClient.get("/api/v1/federated/consent");
      setConsent(response.data);
    } catch (error) {
      console.error("Error fetching consent:", error);
    }
  };

  const fetchModels = async () => {
    setLoading((prev) => ({ ...prev, models: true }));
    try {
      const response = await apiClient.get("/api/v1/federated/my-models");
      setLocalModels(response.data.local_models || []);
      setUserData({
        data_count: response.data.data_count || 0,
        public_data: response.data.public_data || 0,
      });
    } catch (error) {
      console.error("Error fetching models:", error);
    } finally {
      setLoading((prev) => ({ ...prev, models: false }));
    }
  };

  const fetchGlobalModel = async () => {
    try {
      const response = await apiClient.get("/api/v1/federated/global-model");
      setGlobalModel(response.data);
    } catch (error) {
      console.error("Error fetching global model:", error);
    }
  };

  const updateConsent = async (type, value) => {
    setLoading((prev) => ({ ...prev, consent: true }));
    try {
      const newConsent = { ...consent, [type]: value };
      await apiClient.post("/api/v1/federated/consent", newConsent);
      setConsent(newConsent);
      showToast(`Consent ${value ? "enabled" : "disabled"}`, "success");

      // Refresh models if receiving updates changed
      if (type === "receive_updates") {
        setTimeout(fetchModels, 1000);
      }
    } catch (error) {
      console.error("Error updating consent:", error);
      showToast("Failed to update consent", "error");
    } finally {
      setLoading((prev) => ({ ...prev, consent: false }));
    }
  };

  const withdrawConsent = async (type) => {
    try {
      await apiClient.post(`/api/v1/federated/consent/withdraw/${type}`);
      setConsent((prev) => ({ ...prev, [type]: false }));
      showToast(`Withdrew ${type} consent`, "success");
    } catch (error) {
      console.error("Error withdrawing consent:", error);
      showToast("Failed to withdraw consent", "error");
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="bg-white dark:bg-slate-800 rounded-xl p-6 shadow-lg">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-bold text-slate-900 dark:text-white flex items-center gap-2">
              <Brain className="w-6 h-6 text-emerald-500" />
              Federated Learning Dashboard
            </h1>
            <p className="text-slate-600 dark:text-slate-400 mt-1">
              Contribute to and benefit from collective ECG analysis
            </p>
          </div>
          <div className="flex items-center gap-4">
            <div className="text-right">
              <div className="text-sm text-slate-500 dark:text-slate-400">
                Data Points
              </div>
              <div className="text-xl font-bold text-slate-900 dark:text-white">
                {userData.data_count}
              </div>
            </div>
            <div className="h-8 w-px bg-slate-300 dark:bg-slate-600" />
            <div className="text-right">
              <div className="text-sm text-slate-500 dark:text-slate-400">
                Shared
              </div>
              <div className="text-xl font-bold text-emerald-600 dark:text-emerald-400">
                {userData.public_data}
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Consent Management */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Share Updates Card */}
        <div className="bg-white dark:bg-slate-800 rounded-xl p-6 shadow-lg border border-slate-200 dark:border-slate-700">
          <div className="flex items-center justify-between mb-4">
            <div className="flex items-center gap-3">
              <div
                className={`p-2 rounded-lg ${
                  consent.share_updates
                    ? "bg-emerald-100 dark:bg-emerald-900/30"
                    : "bg-slate-100 dark:bg-slate-700"
                }`}
              >
                <Upload
                  className={`w-5 h-5 ${
                    consent.share_updates
                      ? "text-emerald-600 dark:text-emerald-400"
                      : "text-slate-400"
                  }`}
                />
              </div>
              <div>
                <h3 className="font-semibold text-slate-900 dark:text-white">
                  Share Updates
                </h3>
                <p className="text-sm text-slate-500 dark:text-slate-400">
                  Contribute to global model
                </p>
              </div>
            </div>
            <button
              onClick={() =>
                updateConsent("share_updates", !consent.share_updates)
              }
              disabled={loading.consent}
              className={`relative inline-flex h-6 w-11 items-center rounded-full transition-colors ${
                consent.share_updates
                  ? "bg-emerald-500 hover:bg-emerald-600"
                  : "bg-slate-300 dark:bg-slate-600 hover:bg-slate-400"
              }`}
            >
              <span
                className={`inline-block h-4 w-4 transform rounded-full bg-white transition-transform ${
                  consent.share_updates ? "translate-x-6" : "translate-x-1"
                }`}
              />
            </button>
          </div>
          <p className="text-sm text-slate-600 dark:text-slate-400 mb-4">
            Allow your local model updates to improve the global ECG
            classification model. Your data remains private—only model updates
            are shared.
          </p>
          {consent.share_updates && (
            <button
              onClick={() => withdrawConsent("share")}
              className="text-sm text-red-600 dark:text-red-400 hover:text-red-700 dark:hover:text-red-300"
            >
              Click here to withdraw this consent
            </button>
          )}
        </div>

        {/* Receive Updates Card */}
        <div className="bg-white dark:bg-slate-800 rounded-xl p-6 shadow-lg border border-slate-200 dark:border-slate-700">
          <div className="flex items-center justify-between mb-4">
            <div className="flex items-center gap-3">
              <div
                className={`p-2 rounded-lg ${
                  consent.receive_updates
                    ? "bg-blue-100 dark:bg-blue-900/30"
                    : "bg-slate-100 dark:bg-slate-700"
                }`}
              >
                <Download
                  className={`w-5 h-5 ${
                    consent.receive_updates
                      ? "text-blue-600 dark:text-blue-400"
                      : "text-slate-400"
                  }`}
                />
              </div>
              <div>
                <h3 className="font-semibold text-slate-900 dark:text-white">
                  Receive Updates
                </h3>
                <p className="text-sm text-slate-500 dark:text-slate-400">
                  Get improved models
                </p>
              </div>
            </div>
            <button
              onClick={() =>
                updateConsent("receive_updates", !consent.receive_updates)
              }
              disabled={loading.consent}
              className={`relative inline-flex h-6 w-11 items-center rounded-full transition-colors ${
                consent.receive_updates
                  ? "bg-blue-500 hover:bg-blue-600"
                  : "bg-slate-300 dark:bg-slate-600 hover:bg-slate-400"
              }`}
            >
              <span
                className={`inline-block h-4 w-4 transform rounded-full bg-white transition-transform ${
                  consent.receive_updates ? "translate-x-6" : "translate-x-1"
                }`}
              />
            </button>
          </div>
          <p className="text-sm text-slate-600 dark:text-slate-400 mb-4">
            Receive improved global model updates for better ECG predictions.
            Your local model will be enhanced with collective knowledge.
          </p>
          {consent.receive_updates && (
            <button
              onClick={() => withdrawConsent("receive")}
              className="text-sm text-red-600 dark:text-red-400 hover:text-red-700 dark:hover:text-red-300"
            >
              Click here to withdraw this consent
            </button>
          )}
        </div>
      </div>

      {/* Global Model Stats */}
      {globalModel && (
        <div className="bg-gradient-to-r from-emerald-500 to-emerald-600 rounded-xl p-6 text-white">
          <div className="flex items-center justify-between mb-6">
            <div>
              <h2 className="text-xl font-bold flex items-center gap-2">
                <Users className="w-5 h-5" />
                Global Model v{globalModel.model_version}
              </h2>
              <p className="text-emerald-100">
                Collective intelligence from all participants
              </p>
            </div>
            <div className="bg-white/20 rounded-lg px-4 py-2">
              <div className="text-sm">Participants</div>
              <div className="text-2xl font-bold">
                {globalModel.participants || 0}
              </div>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="bg-white/10 rounded-lg p-4">
              <div className="text-sm text-emerald-100">Accuracy</div>
              <div className="text-3xl font-bold">
                {(globalModel.accuracy * 100).toFixed(1)}%
              </div>
            </div>
            <div className="bg-white/10 rounded-lg p-4">
              <div className="text-sm text-emerald-100">Data Samples</div>
              <div className="text-3xl font-bold">
                {globalModel.data_samples?.toLocaleString() || "0"}
              </div>
            </div>
            <div className="bg-white/10 rounded-lg p-4">
              <div className="text-sm text-emerald-100">Last Updated</div>
              <div className="text-lg font-bold">
                {new Date(globalModel.last_updated).toLocaleDateString()}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Local Models */}
      <div className="bg-white dark:bg-slate-800 rounded-xl p-6 shadow-lg">
        <div className="flex items-center justify-between mb-6">
          <div>
            <h2 className="text-xl font-bold text-slate-900 dark:text-white flex items-center gap-2">
              <Brain className="w-5 h-5 text-blue-500" />
              Your Local Models
            </h2>
            <p className="text-slate-600 dark:text-slate-400">
              Trained on your private data
            </p>
          </div>
          <button
            onClick={fetchModels}
            disabled={loading.models}
            className="flex items-center gap-2 px-4 py-2 bg-slate-100 dark:bg-slate-700 hover:bg-slate-200 dark:hover:bg-slate-600 rounded-lg transition-colors"
          >
            <RefreshCw
              className={`w-4 h-4 ${loading.models ? "animate-spin" : ""}`}
            />
            Refresh
          </button>
        </div>

        {loading.models ? (
          <div className="text-center py-8">
            <div className="inline-block animate-spin rounded-full h-8 w-8 border-b-2 border-emerald-500"></div>
            <p className="mt-2 text-slate-600 dark:text-slate-400">
              Loading models...
            </p>
          </div>
        ) : localModels.length > 0 ? (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {localModels.map((model, index) => (
              <div
                key={index}
                className="border border-slate-200 dark:border-slate-700 rounded-lg p-4 hover:bg-slate-50 dark:hover:bg-slate-700/50 transition-colors"
              >
                <div className="flex items-center justify-between mb-3">
                  <h3 className="font-semibold text-slate-900 dark:text-white">
                    {model.model_name}
                  </h3>
                  {model.accuracy > 0.8 ? (
                    <CheckCircle className="w-5 h-5 text-emerald-500" />
                  ) : (
                    <Eye className="w-5 h-5 text-amber-500" />
                  )}
                </div>
                <div className="space-y-2">
                  <div className="flex justify-between text-sm">
                    <span className="text-slate-500 dark:text-slate-400">
                      Accuracy
                    </span>
                    <span className="font-semibold">
                      {(model.accuracy * 100).toFixed(1)}%
                    </span>
                  </div>
                  <div className="flex justify-between text-sm">
                    <span className="text-slate-500 dark:text-slate-400">
                      Samples
                    </span>
                    <span>{model.data_samples}</span>
                  </div>
                  <div className="flex justify-between text-sm">
                    <span className="text-slate-500 dark:text-slate-400">
                      Updated
                    </span>
                    <span>
                      {new Date(model.updated_at).toLocaleDateString()}
                    </span>
                  </div>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="text-center py-8">
            <div className="inline-flex items-center justify-center w-12 h-12 rounded-full bg-slate-100 dark:bg-slate-700 mb-4">
              <Brain className="w-6 h-6 text-slate-400" />
            </div>
            <h3 className="font-semibold text-slate-900 dark:text-white mb-1">
              No Local Models Yet
            </h3>
            <p className="text-slate-600 dark:text-slate-400">
              Upload ECG data and train your first local model
            </p>
          </div>
        )}
      </div>

      {/* Quick Actions */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <a
          href="/upload"
          className="bg-white dark:bg-slate-800 rounded-lg p-4 shadow border border-slate-200 dark:border-slate-700 hover:bg-slate-50 dark:hover:bg-slate-700/50 transition-colors group"
        >
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-lg bg-blue-100 dark:bg-blue-900/30 group-hover:bg-blue-200 dark:group-hover:bg-blue-900/50 transition-colors">
              <Upload className="w-5 h-5 text-blue-600 dark:text-blue-400" />
            </div>
            <div>
              <h3 className="font-semibold text-slate-900 dark:text-white">
                Upload Data
              </h3>
              <p className="text-sm text-slate-600 dark:text-slate-400">
                Add ECG samples
              </p>
            </div>
          </div>
        </a>

        <a
          href="/train"
          className="bg-white dark:bg-slate-800 rounded-lg p-4 shadow border border-slate-200 dark:border-slate-700 hover:bg-slate-50 dark:hover:bg-slate-700/50 transition-colors group"
        >
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-lg bg-emerald-100 dark:bg-emerald-900/30 group-hover:bg-emerald-200 dark:group-hover:bg-emerald-900/50 transition-colors">
              <RefreshCw className="w-5 h-5 text-emerald-600 dark:text-emerald-400" />
            </div>
            <div>
              <h3 className="font-semibold text-slate-900 dark:text-white">
                Train Model
              </h3>
              <p className="text-sm text-slate-600 dark:text-slate-400">
                Improve local accuracy
              </p>
            </div>
          </div>
        </a>

        <a
          href="/predict"
          className="bg-white dark:bg-slate-800 rounded-lg p-4 shadow border border-slate-200 dark:border-slate-700 hover:bg-slate-50 dark:hover:bg-slate-700/50 transition-colors group"
        >
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-lg bg-purple-100 dark:bg-purple-900/30 group-hover:bg-purple-200 dark:group-hover:bg-purple-900/50 transition-colors">
              <BarChart3 className="w-5 h-5 text-purple-600 dark:text-purple-400" />
            </div>
            <div>
              <h3 className="font-semibold text-slate-900 dark:text-white">
                Make Prediction
              </h3>
              <p className="text-sm text-slate-600 dark:text-slate-400">
                Analyze new ECG
              </p>
            </div>
          </div>
        </a>
      </div>
    </div>
  );
};

export default ModelDashboard;
