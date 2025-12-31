"use client";

import { useState, useEffect } from "react";
import { useAuth } from "@/components/auth/AuthProvider";
import { apiClient } from "@/helper/commonHelper";
import { useToast } from "@/components/ui/ToastProvider";
import {
  Brain,
  Cpu,
  BarChart3,
  Clock,
  Users,
  Shield,
  RefreshCw,
  CheckCircle,
  AlertCircle,
} from "lucide-react";

export default function TrainPage() {
  const { user } = useAuth();
  const { showToast } = useToast();

  const [trainingData, setTrainingData] = useState([]);
  const [selectedData, setSelectedData] = useState([]);
  const [trainingConfig, setTrainingConfig] = useState({
    epochs: 5,
    batch_size: 32,
    use_pretrained: true,
  });
  const [training, setTraining] = useState(false);
  const [results, setResults] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchTrainingData();
  }, []);

  const fetchTrainingData = async () => {
    setLoading(true);
    try {
      const response = await apiClient.get("/api/v1/federated/my-models");
      // In a real app, fetch actual data
      setTrainingData([
        { id: "1", label: "Normal ECG", date: "2024-01-15", is_public: true },
        { id: "2", label: "AFib Sample", date: "2024-01-16", is_public: false },
        { id: "3", label: "VTach Sample", date: "2024-01-17", is_public: true },
      ]);
    } catch (error) {
      console.error("Error fetching data:", error);
    } finally {
      setLoading(false);
    }
  };

  const toggleDataSelection = (id) => {
    if (selectedData.includes(id)) {
      setSelectedData(selectedData.filter((dataId) => dataId !== id));
    } else {
      setSelectedData([...selectedData, id]);
    }
  };

  const startTraining = async () => {
    if (selectedData.length === 0) {
      showToast("Please select data for training", "error");
      return;
    }

    setTraining(true);
    setResults(null);

    try {
      const response = await apiClient.post("/api/v1/federated/train", {
        data_ids: selectedData,
        ...trainingConfig,
      });

      setResults(response.data);
      showToast("Training completed successfully!", "success");

      // Refresh data
      setTimeout(fetchTrainingData, 2000);
    } catch (error) {
      console.error("Training error:", error);
      showToast("Training failed. Please try again.", "error");
    } finally {
      setTraining(false);
    }
  };

  const TrainingCard = ({ data, isSelected }) => (
    <div
      onClick={() => toggleDataSelection(data.id)}
      className={`p-4 rounded-xl border-2 transition-all cursor-pointer ${
        isSelected
          ? "border-emerald-500 bg-emerald-50 dark:bg-emerald-900/20"
          : "border-slate-300 dark:border-slate-700 hover:border-emerald-400 dark:hover:border-emerald-500"
      }`}
    >
      <div className="flex items-center justify-between mb-3">
        <div className="flex items-center">
          <div
            className={`w-3 h-3 rounded-full mr-3 ${
              isSelected ? "bg-emerald-500" : "bg-slate-300 dark:bg-slate-600"
            }`}
          />
          <span className="font-medium text-slate-900 dark:text-white">
            {data.label}
          </span>
        </div>
        {data.is_public && (
          <span className="px-2 py-1 text-xs bg-blue-100 dark:bg-blue-900/30 text-blue-700 dark:text-blue-300 rounded">
            Public
          </span>
        )}
      </div>
      <div className="text-sm text-slate-600 dark:text-slate-400">
        Uploaded: {data.date}
      </div>
    </div>
  );

  return (
    <div className="min-h-screen bg-gradient-to-b from-slate-50 to-white dark:from-slate-950 dark:to-slate-900 py-12">
      <div className="max-w-6xl mx-auto px-4">
        <div className="text-center mb-10">
          <h1 className="text-4xl font-bold text-slate-900 dark:text-white mb-3">
            Train Local Model
          </h1>
          <p className="text-lg text-slate-600 dark:text-slate-400">
            Train your personalized ECG model with your private data
          </p>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
          {/* Left Column - Data Selection */}
          <div className="lg:col-span-2 space-y-8">
            {/* Data Selection */}
            <div className="bg-white dark:bg-slate-800 rounded-2xl shadow-xl p-6">
              <div className="flex items-center justify-between mb-6">
                <div>
                  <h2 className="text-xl font-bold text-slate-900 dark:text-white flex items-center">
                    <Brain className="w-5 h-5 mr-2 text-emerald-500" />
                    Select Training Data
                  </h2>
                  <p className="text-slate-600 dark:text-slate-400">
                    Choose ECG samples for training ({selectedData.length}{" "}
                    selected)
                  </p>
                </div>
                <button
                  onClick={fetchTrainingData}
                  className="flex items-center gap-2 px-4 py-2 bg-slate-100 dark:bg-slate-700 hover:bg-slate-200 dark:hover:bg-slate-600 rounded-lg transition-colors"
                >
                  <RefreshCw className="w-4 h-4" />
                  Refresh
                </button>
              </div>

              {loading ? (
                <div className="text-center py-12">
                  <div className="inline-block animate-spin rounded-full h-8 w-8 border-b-2 border-emerald-500"></div>
                  <p className="mt-4 text-slate-600 dark:text-slate-400">
                    Loading data...
                  </p>
                </div>
              ) : (
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  {trainingData.map((data) => (
                    <TrainingCard
                      key={data.id}
                      data={data}
                      isSelected={selectedData.includes(data.id)}
                    />
                  ))}
                </div>
              )}
            </div>

            {/* Training Configuration */}
            <div className="bg-white dark:bg-slate-800 rounded-2xl shadow-xl p-6">
              <h2 className="text-xl font-bold text-slate-900 dark:text-white mb-6 flex items-center">
                <Cpu className="w-5 h-5 mr-2 text-blue-500" />
                Training Configuration
              </h2>

              <div className="space-y-6">
                {/* Epochs */}
                <div>
                  <label className="block text-sm font-semibold text-slate-900 dark:text-white mb-3">
                    Training Epochs: {trainingConfig.epochs}
                  </label>
                  <input
                    type="range"
                    min="1"
                    max="20"
                    value={trainingConfig.epochs}
                    onChange={(e) =>
                      setTrainingConfig({
                        ...trainingConfig,
                        epochs: parseInt(e.target.value),
                      })
                    }
                    className="w-full h-2 bg-slate-200 dark:bg-slate-700 rounded-lg appearance-none cursor-pointer"
                  />
                  <div className="flex justify-between text-sm text-slate-600 dark:text-slate-400 mt-2">
                    <span>Faster (1)</span>
                    <span>More Accurate (20)</span>
                  </div>
                </div>

                {/* Batch Size */}
                <div>
                  <label className="block text-sm font-semibold text-slate-900 dark:text-white mb-3">
                    Batch Size: {trainingConfig.batch_size}
                  </label>
                  <div className="flex gap-4">
                    {[8, 16, 32, 64].map((size) => (
                      <button
                        key={size}
                        type="button"
                        onClick={() =>
                          setTrainingConfig({
                            ...trainingConfig,
                            batch_size: size,
                          })
                        }
                        className={`px-4 py-2 rounded-lg border transition-all ${
                          trainingConfig.batch_size === size
                            ? "border-emerald-500 bg-emerald-50 dark:bg-emerald-900/20 text-emerald-700 dark:text-emerald-300"
                            : "border-slate-300 dark:border-slate-600 hover:border-emerald-400"
                        }`}
                      >
                        {size}
                      </button>
                    ))}
                  </div>
                </div>

                {/* Use Pretrained */}
                <div className="flex items-center justify-between p-4 bg-slate-50 dark:bg-slate-700/50 rounded-lg">
                  <div className="flex items-center">
                    <Users className="w-5 h-5 text-slate-500 dark:text-slate-400 mr-3" />
                    <div>
                      <h4 className="font-medium text-slate-900 dark:text-white">
                        Use Global Model Weights
                      </h4>
                      <p className="text-sm text-slate-600 dark:text-slate-400">
                        Start from collective knowledge for better accuracy
                      </p>
                    </div>
                  </div>
                  <button
                    type="button"
                    onClick={() =>
                      setTrainingConfig({
                        ...trainingConfig,
                        use_pretrained: !trainingConfig.use_pretrained,
                      })
                    }
                    className={`relative inline-flex h-6 w-11 items-center rounded-full transition-colors ${
                      trainingConfig.use_pretrained
                        ? "bg-blue-500 hover:bg-blue-600"
                        : "bg-slate-300 dark:bg-slate-600 hover:bg-slate-400"
                    }`}
                  >
                    <span
                      className={`inline-block h-4 w-4 transform rounded-full bg-white transition-transform ${
                        trainingConfig.use_pretrained
                          ? "translate-x-6"
                          : "translate-x-1"
                      }`}
                    />
                  </button>
                </div>
              </div>
            </div>
          </div>

          {/* Right Column - Training Control & Results */}
          <div className="space-y-8">
            {/* Training Control */}
            <div className="bg-gradient-to-br from-emerald-500 to-emerald-600 rounded-2xl shadow-xl p-6 text-white">
              <div className="mb-8">
                <h2 className="text-xl font-bold mb-2 flex items-center">
                  <RefreshCw className="w-5 h-5 mr-2" />
                  Start Training
                </h2>
                <p className="text-emerald-100">
                  Train your personalized ECG model
                </p>
              </div>

              <div className="space-y-4 mb-8">
                <div className="flex justify-between">
                  <span className="text-emerald-100">Selected Data:</span>
                  <span className="font-bold">
                    {selectedData.length} samples
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-emerald-100">Estimated Time:</span>
                  <span className="font-bold">
                    {Math.round(
                      (selectedData.length * trainingConfig.epochs) / 100
                    )}{" "}
                    min
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-emerald-100">Will Share Update:</span>
                  <span className="font-bold">
                    {user?.federated_consent?.share_updates ? "Yes" : "No"}
                  </span>
                </div>
              </div>

              <button
                onClick={startTraining}
                disabled={selectedData.length === 0 || training}
                className="w-full py-3 bg-white text-emerald-600 font-bold rounded-lg hover:bg-emerald-50 transition-colors disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center"
              >
                {training ? (
                  <>
                    <div className="w-5 h-5 border-2 border-current border-t-transparent rounded-full animate-spin mr-2" />
                    Training in Progress...
                  </>
                ) : (
                  "Start Training"
                )}
              </button>
            </div>

            {/* Results Display */}
            {results && (
              <div className="bg-white dark:bg-slate-800 rounded-2xl shadow-xl p-6">
                <h2 className="text-xl font-bold text-slate-900 dark:text-white mb-6 flex items-center">
                  <CheckCircle className="w-5 h-5 mr-2 text-emerald-500" />
                  Training Results
                </h2>

                <div className="space-y-4">
                  <div className="flex items-center justify-between p-3 bg-emerald-50 dark:bg-emerald-900/20 rounded-lg">
                    <span className="text-slate-700 dark:text-slate-300">
                      Accuracy
                    </span>
                    <span className="text-2xl font-bold text-emerald-600 dark:text-emerald-400">
                      {(results.accuracy * 100).toFixed(1)}%
                    </span>
                  </div>

                  <div className="flex items-center justify-between p-3 bg-slate-50 dark:bg-slate-700/50 rounded-lg">
                    <span className="text-slate-700 dark:text-slate-300">
                      Loss
                    </span>
                    <span className="text-xl font-semibold">
                      {results.loss.toFixed(4)}
                    </span>
                  </div>

                  <div className="flex items-center justify-between p-3 bg-slate-50 dark:bg-slate-700/50 rounded-lg">
                    <span className="text-slate-700 dark:text-slate-300">
                      Samples Used
                    </span>
                    <span className="text-xl font-semibold">
                      {results.data_samples}
                    </span>
                  </div>

                  <div className="p-3 bg-blue-50 dark:bg-blue-900/20 rounded-lg">
                    <div className="flex items-center mb-2">
                      <Shield className="w-4 h-4 mr-2 text-blue-500" />
                      <span className="font-medium text-slate-900 dark:text-white">
                        Federated Update
                      </span>
                    </div>
                    <p className="text-sm text-slate-600 dark:text-slate-400">
                      {results.will_share_update
                        ? "Your model update will contribute to the global model"
                        : "Enable sharing in settings to contribute"}
                    </p>
                  </div>
                </div>
              </div>
            )}

            {/* Info Panel */}
            <div className="bg-slate-50 dark:bg-slate-800/50 rounded-2xl p-6">
              <h3 className="font-semibold text-slate-900 dark:text-white mb-4">
                How Federated Training Works
              </h3>
              <div className="space-y-4">
                <div className="flex items-start">
                  <div className="w-8 h-8 rounded-full bg-emerald-100 dark:bg-emerald-900/30 flex items-center justify-center mr-3 flex-shrink-0">
                    <span className="text-sm font-bold text-emerald-600 dark:text-emerald-400">
                      1
                    </span>
                  </div>
                  <p className="text-sm text-slate-600 dark:text-slate-400">
                    Train locally on your private data
                  </p>
                </div>
                <div className="flex items-start">
                  <div className="w-8 h-8 rounded-full bg-blue-100 dark:bg-blue-900/30 flex items-center justify-center mr-3 flex-shrink-0">
                    <span className="text-sm font-bold text-blue-600 dark:text-blue-400">
                      2
                    </span>
                  </div>
                  <p className="text-sm text-slate-600 dark:text-slate-400">
                    Only model updates (not data) are encrypted and shared
                  </p>
                </div>
                <div className="flex items-start">
                  <div className="w-8 h-8 rounded-full bg-purple-100 dark:bg-purple-900/30 flex items-center justify-center mr-3 flex-shrink-0">
                    <span className="text-sm font-bold text-purple-600 dark:text-purple-400">
                      3
                    </span>
                  </div>
                  <p className="text-sm text-slate-600 dark:text-slate-400">
                    Updates are aggregated to improve the global model
                  </p>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
