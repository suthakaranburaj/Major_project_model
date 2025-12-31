"use client";

import { useState, useEffect } from "react";
import { useAuth } from "@/components/auth/AuthProvider";
import { apiClient } from "@/helper/commonHelper";
import { useToast } from "@/components/ui/ToastProvider";
import {
  Upload,
  BarChart3,
  Cpu,
  Users,
  Shield,
  AlertCircle,
  CheckCircle,
  Brain,
  Loader2,
} from "lucide-react";

export default function PredictPage() {
  const { user } = useAuth();
  const { showToast } = useToast();

  const [file, setFile] = useState(null);
  const [preview, setPreview] = useState(null);
  const [modelType, setModelType] = useState("global");
  const [confidenceThreshold, setConfidenceThreshold] = useState(0.7);
  const [predicting, setPredicting] = useState(false);
  const [prediction, setPrediction] = useState(null);
  const [userConsent, setUserConsent] = useState({
    share_updates: false,
    receive_updates: false,
  });

  useEffect(() => {
    fetchUserConsent();
  }, []);

  const fetchUserConsent = async () => {
    try {
      const response = await apiClient.get("/api/v1/federated/consent");
      setUserConsent(response.data);
    } catch (error) {
      console.error("Error fetching consent:", error);
    }
  };

  const handleFileChange = (e) => {
    const selectedFile = e.target.files[0];
    if (selectedFile) {
      setFile(selectedFile);

      // Create preview
      const reader = new FileReader();
      reader.onloadend = () => {
        setPreview(reader.result);
      };
      reader.readAsDataURL(selectedFile);
    }
  };

  const makePrediction = async () => {
    if (!file) {
      showToast("Please select an ECG file", "error");
      return;
    }

    setPredicting(true);
    setPrediction(null);

    const formData = new FormData();
    formData.append("file", file);

    try {
      // In a real app, upload file first then predict
      // For demo, simulate prediction
      setTimeout(() => {
        const demoPrediction = {
          prediction: "Atrial Fibrillation",
          confidence: 0.89,
          probabilities: {
            Normal: 0.05,
            "Atrial Fibrillation": 0.89,
            "Ventricular Tachycardia": 0.03,
            "Sinus Bradycardia": 0.02,
            "Sinus Tachycardia": 0.01,
          },
          model_used:
            modelType === "global" ? "Global Model v3" : "Your Local Model",
          model_version: 3,
          processing_time: 1.2,
          recommendations: [
            "High confidence prediction",
            "Consult with cardiologist for confirmation",
            "Consider 24-hour Holter monitoring",
          ],
        };

        setPrediction(demoPrediction);
        setPredicting(false);

        if (demoPrediction.confidence > confidenceThreshold) {
          showToast("Prediction completed with high confidence", "success");
        } else {
          showToast("Prediction completed with low confidence", "warning");
        }
      }, 2000);

      // Real API call would be:
      // const response = await apiClient.post('/api/v1/federated/predict', {
      //   ecg_data: file,
      //   model_type: modelType,
      //   confidence_threshold: confidenceThreshold,
      // });
      // setPrediction(response.data);
    } catch (error) {
      console.error("Prediction error:", error);
      showToast("Prediction failed. Please try again.", "error");
      setPredicting(false);
    }
  };

  const arrhythmiaClasses = [
    { name: "Normal", color: "bg-emerald-500" },
    { name: "Atrial Fibrillation", color: "bg-red-500" },
    { name: "Ventricular Tachycardia", color: "bg-orange-500" },
    { name: "Sinus Bradycardia", color: "bg-blue-500" },
    { name: "Sinus Tachycardia", color: "bg-purple-500" },
  ];

  return (
    <div className="min-h-screen bg-gradient-to-b from-slate-50 to-white dark:from-slate-950 dark:to-slate-900 py-12">
      <div className="max-w-6xl mx-auto px-4">
        <div className="text-center mb-10">
          <h1 className="text-4xl font-bold text-slate-900 dark:text-white mb-3">
            ECG Analysis & Prediction
          </h1>
          <p className="text-lg text-slate-600 dark:text-slate-400">
            Upload an ECG for instant analysis using federated learning models
          </p>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
          {/* Left Column - Upload & Configuration */}
          <div className="lg:col-span-2 space-y-8">
            {/* File Upload */}
            <div className="bg-white dark:bg-slate-800 rounded-2xl shadow-xl p-6">
              <h2 className="text-xl font-bold text-slate-900 dark:text-white mb-6 flex items-center">
                <Upload className="w-5 h-5 mr-2 text-emerald-500" />
                Upload ECG File
              </h2>

              <div className="border-2 border-dashed border-slate-300 dark:border-slate-600 rounded-xl p-8 text-center hover:border-emerald-500 dark:hover:border-emerald-500 transition-colors mb-6">
                <input
                  type="file"
                  onChange={handleFileChange}
                  accept="image/*"
                  className="hidden"
                  id="ecg-upload"
                />
                <label
                  htmlFor="ecg-upload"
                  className="cursor-pointer flex flex-col items-center"
                >
                  {preview ? (
                    <div className="mb-4">
                      <img
                        src={preview}
                        alt="ECG Preview"
                        className="max-h-48 rounded-lg shadow-lg"
                      />
                    </div>
                  ) : (
                    <div className="w-16 h-16 rounded-full bg-emerald-100 dark:bg-emerald-900/30 flex items-center justify-center mb-4">
                      <Upload className="w-8 h-8 text-emerald-600 dark:text-emerald-400" />
                    </div>
                  )}
                  <div className="mb-2">
                    <span className="font-semibold text-emerald-600 dark:text-emerald-400">
                      {file ? "Change file" : "Click to upload"}
                    </span>
                    <span className="text-slate-600 dark:text-slate-400">
                      {" "}
                      or drag and drop
                    </span>
                  </div>
                  <p className="text-sm text-slate-500 dark:text-slate-400">
                    PNG, JPG up to 10MB
                  </p>
                </label>
              </div>

              {file && (
                <div className="flex items-center justify-between p-4 bg-slate-50 dark:bg-slate-700 rounded-lg">
                  <div className="flex items-center">
                    <CheckCircle className="w-5 h-5 text-emerald-500 mr-3" />
                    <div>
                      <p className="font-medium text-slate-900 dark:text-white">
                        {file.name}
                      </p>
                      <p className="text-sm text-slate-500 dark:text-slate-400">
                        {(file.size / 1024 / 1024).toFixed(2)} MB
                      </p>
                    </div>
                  </div>
                  <button
                    onClick={() => {
                      setFile(null);
                      setPreview(null);
                    }}
                    className="text-red-600 dark:text-red-400 hover:text-red-700 dark:hover:text-red-300"
                  >
                    Remove
                  </button>
                </div>
              )}
            </div>

            {/* Model Selection */}
            <div className="bg-white dark:bg-slate-800 rounded-2xl shadow-xl p-6">
              <h2 className="text-xl font-bold text-slate-900 dark:text-white mb-6 flex items-center">
                <Cpu className="w-5 h-5 mr-2 text-blue-500" />
                Model Selection
              </h2>

              <div className="space-y-6">
                {/* Model Type */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <button
                    onClick={() => setModelType("global")}
                    className={`p-4 rounded-xl border-2 transition-all ${
                      modelType === "global"
                        ? "border-blue-500 bg-blue-50 dark:bg-blue-900/20"
                        : "border-slate-300 dark:border-slate-600 hover:border-blue-400"
                    }`}
                  >
                    <div className="flex items-center mb-2">
                      <Users
                        className={`w-5 h-5 mr-3 ${
                          modelType === "global"
                            ? "text-blue-600 dark:text-blue-400"
                            : "text-slate-400"
                        }`}
                      />
                      <span className="font-semibold text-slate-900 dark:text-white">
                        Global Model
                      </span>
                    </div>
                    <p className="text-sm text-slate-600 dark:text-slate-400 text-left">
                      Trained on collective data from all participants
                    </p>
                  </button>

                  <button
                    onClick={() => setModelType("local")}
                    className={`p-4 rounded-xl border-2 transition-all ${
                      modelType === "local"
                        ? "border-emerald-500 bg-emerald-50 dark:bg-emerald-900/20"
                        : "border-slate-300 dark:border-slate-600 hover:border-emerald-400"
                    }`}
                  >
                    <div className="flex items-center mb-2">
                      <Brain
                        className={`w-5 h-5 mr-3 ${
                          modelType === "local"
                            ? "text-emerald-600 dark:text-emerald-400"
                            : "text-slate-400"
                        }`}
                      />
                      <span className="font-semibold text-slate-900 dark:text-white">
                        Your Local Model
                      </span>
                    </div>
                    <p className="text-sm text-slate-600 dark:text-slate-400 text-left">
                      Personalized model trained on your private data
                    </p>
                  </button>
                </div>

                {/* Confidence Threshold */}
                <div>
                  <div className="flex items-center justify-between mb-3">
                    <label className="text-sm font-semibold text-slate-900 dark:text-white">
                      Confidence Threshold:{" "}
                      {(confidenceThreshold * 100).toFixed(0)}%
                    </label>
                    <span className="text-sm text-slate-600 dark:text-slate-400">
                      Higher = More conservative
                    </span>
                  </div>
                  <input
                    type="range"
                    min="50"
                    max="95"
                    step="5"
                    value={confidenceThreshold * 100}
                    onChange={(e) =>
                      setConfidenceThreshold(parseInt(e.target.value) / 100)
                    }
                    className="w-full h-2 bg-slate-200 dark:bg-slate-700 rounded-lg appearance-none cursor-pointer"
                  />
                  <div className="flex justify-between text-sm text-slate-600 dark:text-slate-400 mt-2">
                    <span>50%</span>
                    <span>75%</span>
                    <span>95%</span>
                  </div>
                </div>
              </div>
            </div>
          </div>

          {/* Right Column - Prediction & Results */}
          <div className="space-y-8">
            {/* Prediction Control */}
            <div className="bg-gradient-to-br from-purple-500 to-purple-600 rounded-2xl shadow-xl p-6 text-white">
              <div className="mb-8">
                <h2 className="text-xl font-bold mb-2 flex items-center">
                  <BarChart3 className="w-5 h-5 mr-2" />
                  Analyze ECG
                </h2>
                <p className="text-purple-100">
                  Get instant arrhythmia classification
                </p>
              </div>

              <div className="space-y-4 mb-8">
                <div className="flex justify-between">
                  <span className="text-purple-100">Selected Model:</span>
                  <span className="font-bold">
                    {modelType === "global" ? "Global Model" : "Local Model"}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-purple-100">Confidence Threshold:</span>
                  <span className="font-bold">
                    {(confidenceThreshold * 100).toFixed(0)}%
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-purple-100">Your Consent:</span>
                  <span className="font-bold">
                    {userConsent.receive_updates
                      ? "Receiving updates"
                      : "Not receiving"}
                  </span>
                </div>
              </div>

              <button
                onClick={makePrediction}
                disabled={!file || predicting}
                className="w-full py-3 bg-white text-purple-600 font-bold rounded-lg hover:bg-purple-50 transition-colors disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center"
              >
                {predicting ? (
                  <>
                    <Loader2 className="w-5 h-5 mr-2 animate-spin" />
                    Analyzing...
                  </>
                ) : (
                  "Analyze ECG"
                )}
              </button>
            </div>

            {/* Results Display */}
            {prediction && (
              <div className="bg-white dark:bg-slate-800 rounded-2xl shadow-xl p-6">
                <h2 className="text-xl font-bold text-slate-900 dark:text-white mb-6 flex items-center">
                  <CheckCircle className="w-5 h-5 mr-2 text-emerald-500" />
                  Analysis Results
                </h2>

                {/* Main Prediction */}
                <div
                  className={`p-4 rounded-lg mb-6 ${
                    prediction.confidence > confidenceThreshold
                      ? "bg-emerald-50 dark:bg-emerald-900/20 border border-emerald-200 dark:border-emerald-800"
                      : "bg-amber-50 dark:bg-amber-900/20 border border-amber-200 dark:border-amber-800"
                  }`}
                >
                  <div className="flex items-center justify-between mb-2">
                    <span className="font-semibold text-slate-900 dark:text-white">
                      Prediction
                    </span>
                    <span
                      className={`px-3 py-1 rounded-full text-sm font-semibold ${
                        prediction.confidence > confidenceThreshold
                          ? "bg-emerald-100 dark:bg-emerald-800 text-emerald-800 dark:text-emerald-200"
                          : "bg-amber-100 dark:bg-amber-800 text-amber-800 dark:text-amber-200"
                      }`}
                    >
                      {prediction.confidence > confidenceThreshold
                        ? "High Confidence"
                        : "Low Confidence"}
                    </span>
                  </div>
                  <div className="text-3xl font-bold text-slate-900 dark:text-white mb-2">
                    {prediction.prediction}
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-slate-600 dark:text-slate-400">
                      Confidence: {(prediction.confidence * 100).toFixed(1)}%
                    </span>
                    <span className="text-sm text-slate-500 dark:text-slate-400">
                      Model: {prediction.model_used}
                    </span>
                  </div>
                </div>

                {/* Probability Distribution */}
                <div className="mb-6">
                  <h3 className="font-semibold text-slate-900 dark:text-white mb-4">
                    Probability Distribution
                  </h3>
                  <div className="space-y-3">
                    {arrhythmiaClasses.map((cls) => (
                      <div key={cls.name} className="space-y-1">
                        <div className="flex justify-between text-sm">
                          <span className="text-slate-700 dark:text-slate-300">
                            {cls.name}
                          </span>
                          <span className="font-semibold">
                            {(
                              (prediction.probabilities[cls.name] || 0) * 100
                            ).toFixed(1)}
                            %
                          </span>
                        </div>
                        <div className="h-2 bg-slate-200 dark:bg-slate-700 rounded-full overflow-hidden">
                          <div
                            className={`h-full ${cls.color} rounded-full transition-all duration-500`}
                            style={{
                              width: `${
                                (prediction.probabilities[cls.name] || 0) * 100
                              }%`,
                            }}
                          />
                        </div>
                      </div>
                    ))}
                  </div>
                </div>

                {/* Recommendations */}
                {prediction.recommendations &&
                  prediction.recommendations.length > 0 && (
                    <div className="bg-blue-50 dark:bg-blue-900/20 rounded-lg p-4">
                      <div className="flex items-center mb-3">
                        <AlertCircle className="w-5 h-5 text-blue-600 dark:text-blue-400 mr-2" />
                        <h4 className="font-semibold text-slate-900 dark:text-white">
                          Recommendations
                        </h4>
                      </div>
                      <ul className="space-y-2">
                        {prediction.recommendations.map((rec, index) => (
                          <li key={index} className="flex items-start text-sm">
                            <div className="w-1.5 h-1.5 rounded-full bg-blue-500 mt-1.5 mr-2 flex-shrink-0" />
                            <span className="text-slate-700 dark:text-slate-300">
                              {rec}
                            </span>
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}
              </div>
            )}

            {/* Federated Info */}
            <div className="bg-slate-50 dark:bg-slate-800/50 rounded-2xl p-6">
              <div className="flex items-center mb-4">
                <Shield className="w-5 h-5 text-slate-500 dark:text-slate-400 mr-3" />
                <h3 className="font-semibold text-slate-900 dark:text-white">
                  How Predictions Improve
                </h3>
              </div>
              <div className="space-y-3 text-sm text-slate-600 dark:text-slate-400">
                <p>
                  <span className="font-semibold text-emerald-600 dark:text-emerald-400">
                    Global Model:
                  </span>{" "}
                  Continuously improves as participants share encrypted model
                  updates
                </p>
                <p>
                  <span className="font-semibold text-blue-600 dark:text-blue-400">
                    Your Privacy:
                  </span>{" "}
                  Your ECG data never leaves your device
                </p>
                <p>
                  <span className="font-semibold text-purple-600 dark:text-purple-400">
                    Collective Intelligence:
                  </span>{" "}
                  Every analysis contributes to better healthcare for all
                </p>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
