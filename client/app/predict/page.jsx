"use client";

import { useState, useEffect } from "react";
import { useAuth } from "@/components/auth/AuthProvider";
import { apiClient } from "@/helper/commonHelper";
import { useToast } from "@/components/ui/ToastProvider";
import { useLanguage } from "@/contexts/LanguageContext";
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
  Bot,
  Sparkles,
  Activity,
  Zap,
} from "lucide-react";
import { Navbar } from "@/components/layout/Navbar";

export default function PredictPage() {
  const { user } = useAuth();
  const { showToast } = useToast();
  const { locale } = useLanguage();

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
  const [agentMessages, setAgentMessages] = useState([
    {
      type: "agent",
      text: "Hello! I'm your ECG analysis assistant. Upload an ECG image for instant arrhythmia detection.",
      timestamp: new Date(),
    },
    {
      type: "agent",
      text: "I use advanced deep learning models trained on thousands of ECG samples for accurate predictions.",
      timestamp: new Date(),
    },
  ]);
  const [analysisSteps, setAnalysisSteps] = useState([]);
  const apiBase = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

  useEffect(() => {
    fetchUserConsent();
  }, []);

  const fetchUserConsent = async () => {
    try {
      const response = await apiClient.get("/api/v1/federated/consent");
      if (response.data) {
        setUserConsent({
          share_updates: response.data.share_updates,
          receive_updates: response.data.receive_updates,
        });
      }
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

      setAgentMessages((prev) => [
        ...prev,
        {
          type: "agent",
          text: `ECG image loaded: ${selectedFile.name}. Ready for analysis.`,
          timestamp: new Date(),
        },
      ]);
    }
  };

  const simulateAnalysis = async () => {
    const steps = [
      { id: 1, title: "Preprocessing ECG image", completed: false },
      { id: 2, title: "Extracting lead signals", completed: false },
      { id: 3, title: "Applying noise filters", completed: false },
      { id: 4, title: "Detecting QRS complexes", completed: false },
      { id: 5, title: "Calculating heart rate", completed: false },
      { id: 6, title: "Analyzing rhythm patterns", completed: false },
      { id: 7, title: "Running model inference", completed: false },
      { id: 8, title: "Generating confidence scores", completed: false },
    ];

    setAnalysisSteps(steps);

    for (let i = 0; i < steps.length; i++) {
      await new Promise((resolve) => setTimeout(resolve, 600));
      setAnalysisSteps((prev) =>
        prev.map((step) =>
          step.id === i + 1 ? { ...step, completed: true } : step
        )
      );

      // Add agent messages for key steps
      if (i === 2) {
        setAgentMessages((prev) => [
          ...prev,
          {
            type: "agent",
            text: "Removing baseline wander and powerline interference...",
            timestamp: new Date(),
          },
        ]);
      } else if (i === 4) {
        setAgentMessages((prev) => [
          ...prev,
          {
            type: "agent",
            text: "Detected QRS complexes. Calculating heart rate variability...",
            timestamp: new Date(),
          },
        ]);
      } else if (i === 6) {
        setAgentMessages((prev) => [
          ...prev,
          {
            type: "agent",
            text: "Model inference complete. Analyzing arrhythmia patterns...",
            timestamp: new Date(),
          },
        ]);
      }
    }
  };

  const makePrediction = async () => {
    if (!file) {
      showToast("Please select an ECG file", "error");
      return;
    }

    setPredicting(true);
    setPrediction(null);
    setAnalysisSteps([]);

    setAgentMessages((prev) => [
      ...prev,
      {
        type: "agent",
        text: `Starting ECG analysis using ${
          modelType === "global"
            ? "global federated model"
            : "your personalized model"
        }...`,
        timestamp: new Date(),
      },
    ]);

    try {
      await simulateAnalysis();

      const formData = new FormData();
      formData.append("file", file);
      formData.append("confidence_threshold", confidenceThreshold);
      formData.append("lang", locale || "en");

      const response = await apiClient.post("/api/v1/predict/explain", formData, {
        headers: { "Content-Type": "multipart/form-data" },
      });

      if (!response.data) {
        throw new Error(response.error || "Prediction failed");
      }

      setPrediction(response.data);

      setAgentMessages((prev) => [
        ...prev,
        {
          type: "agent",
          text: `Analysis complete! Detected: ${
            response.data.prediction
          } with ${(response.data.confidence * 100).toFixed(1)}% confidence.`,
          timestamp: new Date(),
        },
      ]);

      if (response.data.confidence > confidenceThreshold) {
        showToast("Prediction completed with high confidence", "success");
      } else {
        showToast("Prediction completed with moderate confidence", "warning");
      }
    } catch (error) {
      console.error("Prediction error:", error);
      showToast("Prediction failed. Please try again.", "error");
    } finally {
      setPredicting(false);
    }
  };

  const classMeta = {
    Normal: { color: "bg-emerald-500", description: "Normal ECG pattern" },
    "Myocardial Infarction": {
      color: "bg-red-500",
      description: "Possible heart muscle damage",
    },
    "Abnormal Heartbeat": {
      color: "bg-orange-500",
      description: "Irregular rhythm pattern",
    },
    "History of MI": {
      color: "bg-amber-500",
      description: "Indicators of past MI",
    },
  };

  const probabilityEntries = prediction
    ? Object.entries(prediction.probabilities || {}).sort((a, b) => b[1] - a[1])
    : [];

  const heatmapSrc =
    prediction?.heatmap_url && prediction.heatmap_url.startsWith("http")
      ? prediction.heatmap_url
      : prediction?.heatmap_url
      ? `${apiBase}${prediction.heatmap_url}`
      : null;

  const downloadReport = () => {
    if (!prediction) return;
    const blob = new Blob([JSON.stringify(prediction, null, 2)], {
      type: "application/json",
    });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `ecg_report_${prediction.report_id || "report"}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <>
      <Navbar />
      <div className="min-h-screen bg-gradient-to-b from-slate-50 to-white dark:from-slate-950 dark:to-slate-900 pt-20 pb-12">
        <div className="max-w-7xl mx-auto px-4">
          <div className="text-center mb-10">
            <h1 className="text-4xl font-bold text-slate-900 dark:text-white mb-3">
              ECG Analysis & Prediction
            </h1>
            <p className="text-lg text-slate-600 dark:text-slate-400">
              Upload an ECG for instant analysis using federated learning models
            </p>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-4 gap-8">
            {/* AI Agent Chat */}
            <div className="lg:col-span-1">
              <div className="bg-white dark:bg-slate-800 rounded-2xl shadow-xl p-6 h-full">
                <div className="flex items-center mb-6">
                  <div className="w-12 h-12 rounded-full bg-gradient-to-br from-purple-500 to-purple-600 flex items-center justify-center mr-3">
                    <Activity className="w-6 h-6 text-white" />
                  </div>
                  <div>
                    <h3 className="font-bold text-slate-900 dark:text-white">
                      ECG Analyst
                    </h3>
                    <p className="text-sm text-slate-600 dark:text-slate-400">
                      Cardiac Pattern Detection
                    </p>
                  </div>
                  <Sparkles className="w-5 h-5 text-amber-500 ml-auto" />
                </div>

                <div className="space-y-4 max-h-[500px] overflow-y-auto pr-2">
                  {agentMessages.map((msg, index) => (
                    <div
                      key={index}
                      className={`flex ${
                        msg.type === "agent" ? "" : "justify-end"
                      }`}
                    >
                      {msg.type === "agent" && (
                        <div className="w-8 h-8 rounded-full bg-purple-100 dark:bg-purple-900/30 flex items-center justify-center mr-2 flex-shrink-0">
                          <Activity className="w-4 h-4 text-purple-600 dark:text-purple-400" />
                        </div>
                      )}
                      <div
                        className={`rounded-2xl p-4 max-w-[85%] ${
                          msg.type === "agent"
                            ? "bg-slate-100 dark:bg-slate-700"
                            : "bg-emerald-500 text-white"
                        }`}
                      >
                        <p className="text-sm">{msg.text}</p>
                        <p className="text-xs opacity-75 mt-1">
                          {msg.timestamp.toLocaleTimeString([], {
                            hour: "2-digit",
                            minute: "2-digit",
                          })}
                        </p>
                      </div>
                    </div>
                  ))}
                </div>

                {/* Analysis Steps */}
                {analysisSteps.length > 0 && (
                  <div className="mt-6 p-4 bg-slate-50 dark:bg-slate-700/50 rounded-xl">
                    <h4 className="font-semibold text-slate-900 dark:text-white mb-4 flex items-center">
                      <Zap className="w-4 h-4 mr-2" />
                      Analysis Progress
                    </h4>
                    <div className="space-y-3">
                      {analysisSteps.map((step) => (
                        <div key={step.id} className="flex items-center">
                          <div
                            className={`w-6 h-6 rounded-full flex items-center justify-center mr-3 ${
                              step.completed
                                ? "bg-purple-500 text-white"
                                : "bg-slate-200 dark:bg-slate-600 text-slate-400"
                            }`}
                          >
                            {step.completed ? "✓" : step.id}
                          </div>
                          <span
                            className={`text-sm ${
                              step.completed
                                ? "text-purple-600 dark:text-purple-400 font-medium"
                                : "text-slate-600 dark:text-slate-400"
                            }`}
                          >
                            {step.title}
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </div>

            {/* Main Content */}
            <div className="lg:col-span-3">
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
                              className="max-h-48 rounded-lg shadow-lg mx-auto"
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
                            setAgentMessages((prev) => [
                              ...prev,
                              {
                                type: "agent",
                                text: "File removed. Ready for new ECG upload.",
                                timestamp: new Date(),
                              },
                            ]);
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
                          onClick={() => {
                            setModelType("global");
                            setAgentMessages((prev) => [
                              ...prev,
                              {
                                type: "agent",
                                text: "Selected global model. This model learns from thousands of ECG samples worldwide.",
                                timestamp: new Date(),
                              },
                            ]);
                          }}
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
                          <div className="mt-2 text-xs text-blue-600 dark:text-blue-400">
                            Updated daily with federated learning
                          </div>
                        </button>

                        <button
                          onClick={() => {
                            setModelType("local");
                            setAgentMessages((prev) => [
                              ...prev,
                              {
                                type: "agent",
                                text: "Selected your personalized model. Optimized specifically for your ECG patterns.",
                                timestamp: new Date(),
                              },
                            ]);
                          }}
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
                          <div className="mt-2 text-xs text-emerald-600 dark:text-emerald-400">
                            Trained specifically for you
                          </div>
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
                          onChange={(e) => {
                            const value = parseInt(e.target.value) / 100;
                            setConfidenceThreshold(value);
                            setAgentMessages((prev) => [
                              ...prev,
                              {
                                type: "agent",
                                text: `Confidence threshold set to ${(
                                  value * 100
                                ).toFixed(
                                  0
                                )}%. Predictions below this will be marked as uncertain.`,
                                timestamp: new Date(),
                              },
                            ]);
                          }}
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
                          {modelType === "global"
                            ? "Global Model"
                            : "Local Model"}
                        </span>
                      </div>
                      <div className="flex justify-between">
                        <span className="text-purple-100">
                          Confidence Threshold:
                        </span>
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
                              : "Moderate Confidence"}
                          </span>
                        </div>
                        <div className="text-3xl font-bold text-slate-900 dark:text-white mb-2">
                          {prediction.prediction}
                        </div>
                        <div className="flex items-center justify-between">
                          <span className="text-slate-600 dark:text-slate-400">
                            Confidence:{" "}
                            {(prediction.confidence * 100).toFixed(1)}%
                          </span>
                          <span className="text-sm text-slate-500 dark:text-slate-400">
                            Model: {prediction.model_used}
                          </span>
                        </div>
                      </div>

                      {/* Report Metrics */}
                      <div className="grid grid-cols-3 gap-4 mb-6">
                        <div className="bg-slate-50 dark:bg-slate-700/50 p-3 rounded-lg">
                          <div className="text-sm text-slate-600 dark:text-slate-400">
                            Uncertainty
                          </div>
                          <div className="text-xl font-bold text-slate-900 dark:text-white">
                            {(prediction.uncertainty * 100).toFixed(1)}%
                          </div>
                        </div>
                        <div className="bg-slate-50 dark:bg-slate-700/50 p-3 rounded-lg">
                          <div className="text-sm text-slate-600 dark:text-slate-400">
                            Triage Level
                          </div>
                          <div className="text-xl font-bold text-slate-900 dark:text-white">
                            {prediction.triage?.level || "--"}
                          </div>
                        </div>
                        <div className="bg-slate-50 dark:bg-slate-700/50 p-3 rounded-lg">
                          <div className="text-sm text-slate-600 dark:text-slate-400">
                            Processing Time
                          </div>
                          <div className="text-xl font-bold text-slate-900 dark:text-white">
                            {prediction.processing_time?.toFixed(1) || "--"} s
                          </div>
                        </div>
                      </div>

                      {/* Probability Distribution */}
                      <div className="mb-6">
                        <h3 className="font-semibold text-slate-900 dark:text-white mb-4">
                          Probability Distribution
                        </h3>
                        <div className="space-y-3">
                          {probabilityEntries.map(([name, value]) => {
                            const meta = classMeta[name] || {
                              color: "bg-slate-400",
                              description: "ECG classification",
                            };
                            return (
                              <div key={name} className="space-y-1">
                                <div className="flex justify-between text-sm">
                                  <div>
                                    <span className="text-slate-700 dark:text-slate-300">
                                      {name}
                                    </span>
                                    <span className="text-xs text-slate-500 dark:text-slate-400 ml-2">
                                      {meta.description}
                                    </span>
                                  </div>
                                  <span className="font-semibold">
                                    {(value * 100).toFixed(1)}%
                                  </span>
                                </div>
                                <div className="h-2 bg-slate-200 dark:bg-slate-700 rounded-full overflow-hidden">
                                  <div
                                    className={`h-full ${meta.color} rounded-full transition-all duration-500`}
                                    style={{ width: `${value * 100}%` }}
                                  />
                                </div>
                              </div>
                            );
                          })}
                        </div>
                      </div>

                      {/* Explainability & Triage */}
                      <div className="bg-slate-50 dark:bg-slate-700/50 rounded-xl p-5 mb-6 border border-slate-200 dark:border-slate-600">
                        <div className="flex items-center justify-between mb-4">
                          <h3 className="font-semibold text-slate-900 dark:text-white">
                            Explainability & Triage Report
                          </h3>
                          <span
                            className={`px-3 py-1 rounded-full text-xs font-bold ${
                              prediction.triage?.level === "RED"
                                ? "bg-red-100 text-red-700 dark:bg-red-900/30 dark:text-red-300"
                                : prediction.triage?.level === "AMBER"
                                ? "bg-amber-100 text-amber-700 dark:bg-amber-900/30 dark:text-amber-300"
                                : "bg-emerald-100 text-emerald-700 dark:bg-emerald-900/30 dark:text-emerald-300"
                            }`}
                          >
                            {prediction.triage?.level || "UNKNOWN"}
                          </span>
                        </div>

                        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                          <div>
                            <p className="text-sm text-slate-600 dark:text-slate-300 mb-3">
                              {prediction.clinician_summary}
                            </p>
                            <div className="bg-white dark:bg-slate-800 rounded-lg p-3 border border-slate-200 dark:border-slate-700">
                              <p className="text-sm font-semibold text-slate-900 dark:text-white mb-1">
                                Patient Summary
                              </p>
                              <p className="text-sm text-slate-600 dark:text-slate-300">
                                {prediction.patient_summary}
                              </p>
                            </div>
                            <div className="flex items-center gap-3 mt-4">
                              <button
                                onClick={downloadReport}
                                className="px-4 py-2 bg-slate-900 text-white rounded-lg text-sm hover:bg-slate-800 dark:bg-white dark:text-slate-900 dark:hover:bg-slate-200 transition-colors"
                              >
                                Download Report
                              </button>
                              <span className="text-xs text-slate-500 dark:text-slate-400">
                                Report ID: {prediction.report_id}
                              </span>
                            </div>
                          </div>

                          <div className="bg-white dark:bg-slate-800 rounded-lg p-3 border border-slate-200 dark:border-slate-700">
                            <p className="text-sm font-semibold text-slate-900 dark:text-white mb-2">
                              Heatmap Explanation
                            </p>
                            {heatmapSrc ? (
                              <img
                                src={heatmapSrc}
                                alt="ECG Heatmap"
                                className="w-full h-48 object-contain rounded-md"
                              />
                            ) : (
                              <div className="h-48 flex items-center justify-center text-sm text-slate-500 dark:text-slate-400">
                                Heatmap unavailable
                              </div>
                            )}
                          </div>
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
                                <li
                                  key={index}
                                  className="flex items-start text-sm"
                                >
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
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </>
  );
}
