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
  Bot,
  Sparkles,
  Layers,
  TrendingUp,
} from "lucide-react";
import { Navbar } from "@/components/layout/Navbar";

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
  const [trainingProgress, setTrainingProgress] = useState(0);
  const [currentStep, setCurrentStep] = useState("");
  const [agentMessages, setAgentMessages] = useState([
    {
      type: "agent",
      text: "Welcome to model training! I'm ready to help you train your personalized ECG model.",
      timestamp: new Date(),
    },
    {
      type: "agent",
      text: "Select your ECG samples below. I'll optimize the training process for your data.",
      timestamp: new Date(),
    },
  ]);

  useEffect(() => {
    fetchTrainingData();
  }, []);

  const fetchTrainingData = async () => {
    setLoading(true);
    setAgentMessages((prev) => [
      ...prev,
      {
        type: "agent",
        text: "Loading your ECG datasets...",
        timestamp: new Date(),
      },
    ]);

    try {
      // Simulate API delay
      await new Promise((resolve) => setTimeout(resolve, 1200));

      // Mock data - in real app, fetch from API
      const mockData = [
        {
          id: "1",
          label: "Normal ECG",
          date: "2024-01-15",
          is_public: true,
          samples: 245,
        },
        {
          id: "2",
          label: "AFib Sample",
          date: "2024-01-16",
          is_public: false,
          samples: 128,
        },
        {
          id: "3",
          label: "VTach Sample",
          date: "2024-01-17",
          is_public: true,
          samples: 94,
        },
        {
          id: "4",
          label: "Bradycardia",
          date: "2024-01-18",
          is_public: true,
          samples: 76,
        },
        {
          id: "5",
          label: "Tachycardia",
          date: "2024-01-19",
          is_public: false,
          samples: 112,
        },
        {
          id: "6",
          label: "Mixed Arrhythmia",
          date: "2024-01-20",
          is_public: true,
          samples: 203,
        },
      ];

      setTrainingData(mockData);

      setAgentMessages((prev) => [
        ...prev,
        {
          type: "agent",
          text: `Found ${mockData.length} datasets with ${mockData.reduce(
            (acc, d) => acc + d.samples,
            0
          )} total ECG samples. Ready for training!`,
          timestamp: new Date(),
        },
      ]);
    } catch (error) {
      console.error("Error fetching data:", error);
      showToast("Failed to load training data", "error");
    } finally {
      setLoading(false);
    }
  };

  const toggleDataSelection = (id) => {
    if (selectedData.includes(id)) {
      setSelectedData(selectedData.filter((dataId) => dataId !== id));
      setAgentMessages((prev) => [
        ...prev,
        {
          type: "agent",
          text: "Removed dataset from training selection.",
          timestamp: new Date(),
        },
      ]);
    } else {
      setSelectedData([...selectedData, id]);
      const selected = trainingData.find((d) => d.id === id);
      setAgentMessages((prev) => [
        ...prev,
        {
          type: "agent",
          text: `Added "${selected.label}" to training set. This will improve model accuracy.`,
          timestamp: new Date(),
        },
      ]);
    }
  };

  const simulateTraining = async () => {
    const steps = [
      "Initializing model architecture...",
      "Loading pre-trained weights...",
      "Preprocessing ECG signals...",
      "Augmenting training data...",
      "Training epoch 1/5...",
      "Training epoch 2/5...",
      "Training epoch 3/5...",
      "Training epoch 4/5...",
      "Training epoch 5/5...",
      "Calculating validation metrics...",
      "Generating federated updates...",
      "Finalizing model...",
    ];

    for (let i = 0; i < steps.length; i++) {
      setCurrentStep(steps[i]);
      setTrainingProgress(Math.round(((i + 1) / steps.length) * 100));

      // Add agent updates for key steps
      if (i === 2 || i === 5 || i === 8) {
        setAgentMessages((prev) => [
          ...prev,
          {
            type: "agent",
            text: `Training progress: ${steps[i]}`,
            timestamp: new Date(),
          },
        ]);
      }

      await new Promise((resolve) => setTimeout(resolve, 1200));
    }
  };

  const startTraining = async () => {
    if (selectedData.length === 0) {
      showToast("Please select data for training", "error");
      return;
    }

    setTraining(true);
    setTrainingProgress(0);
    setCurrentStep("");
    setResults(null);

    setAgentMessages((prev) => [
      ...prev,
      {
        type: "agent",
        text: `Starting federated training with ${selectedData.length} datasets. I'll optimize the model specifically for your data.`,
        timestamp: new Date(),
      },
    ]);

    try {
      // Simulate training process
      await simulateTraining();

      // Simulate API response
      await new Promise((resolve) => setTimeout(resolve, 2000));

      const mockResults = {
        accuracy: 0.92 + Math.random() * 0.05,
        loss: 0.15 + Math.random() * 0.05,
        data_samples: selectedData.reduce((acc, id) => {
          const data = trainingData.find((d) => d.id === id);
          return acc + (data?.samples || 0);
        }, 0),
        will_share_update: user?.federated_consent?.share_updates || false,
        training_time: 42 + Math.random() * 30,
        model_size: "45.2 MB",
        improvements: ["25% better specificity", "18% higher recall"],
      };

      setResults(mockResults);

      setAgentMessages((prev) => [
        ...prev,
        {
          type: "agent",
          text: `Training complete! Achieved ${(
            mockResults.accuracy * 100
          ).toFixed(1)}% accuracy. Model is ready for predictions.`,
          timestamp: new Date(),
        },
      ]);

      showToast("Training completed successfully!", "success");

      // Refresh data
      setTimeout(fetchTrainingData, 2000);
    } catch (error) {
      console.error("Training error:", error);
      showToast("Training failed. Please try again.", "error");
    } finally {
      setTraining(false);
      setTrainingProgress(0);
      setCurrentStep("");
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
        Uploaded: {data.date} • {data.samples} samples
      </div>
    </div>
  );

  return (
    <>
      <Navbar />
      <div className="min-h-screen bg-gradient-to-b from-slate-50 to-white dark:from-slate-950 dark:to-slate-900 pt-20 pb-12">
        <div className="max-w-7xl mx-auto px-4">
          <div className="text-center mb-10">
            <h1 className="text-4xl font-bold text-slate-900 dark:text-white mb-3">
              Train Local Model
            </h1>
            <p className="text-lg text-slate-600 dark:text-slate-400">
              Train your personalized ECG model with your private data
            </p>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-4 gap-8">
            {/* AI Agent Chat */}
            <div className="lg:col-span-1">
              <div className="bg-white dark:bg-slate-800 rounded-2xl shadow-xl p-6 h-full">
                <div className="flex items-center mb-6">
                  <div className="w-12 h-12 rounded-full bg-gradient-to-br from-blue-500 to-blue-600 flex items-center justify-center mr-3">
                    <Brain className="w-6 h-6 text-white" />
                  </div>
                  <div>
                    <h3 className="font-bold text-slate-900 dark:text-white">
                      AI Trainer
                    </h3>
                    <p className="text-sm text-slate-600 dark:text-slate-400">
                      Model Optimization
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
                        <div className="w-8 h-8 rounded-full bg-blue-100 dark:bg-blue-900/30 flex items-center justify-center mr-2 flex-shrink-0">
                          <Brain className="w-4 h-4 text-blue-600 dark:text-blue-400" />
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

                {/* Training Progress */}
                {training && (
                  <div className="mt-6 p-4 bg-slate-50 dark:bg-slate-700/50 rounded-xl">
                    <h4 className="font-semibold text-slate-900 dark:text-white mb-3 flex items-center">
                      <Layers className="w-4 h-4 mr-2" />
                      Training Progress
                    </h4>
                    <div className="mb-4">
                      <div className="flex justify-between text-sm mb-1">
                        <span className="text-slate-600 dark:text-slate-400">
                          {currentStep}
                        </span>
                        <span className="font-medium">{trainingProgress}%</span>
                      </div>
                      <div className="h-2 bg-slate-200 dark:bg-slate-600 rounded-full overflow-hidden">
                        <div
                          className="h-full bg-gradient-to-r from-blue-500 to-emerald-500 rounded-full transition-all duration-500"
                          style={{ width: `${trainingProgress}%` }}
                        />
                      </div>
                    </div>
                    <p className="text-xs text-slate-500 dark:text-slate-400">
                      This may take a few minutes. The model is learning from
                      your unique ECG patterns.
                    </p>
                  </div>
                )}
              </div>
            </div>

            {/* Main Content */}
            <div className="lg:col-span-3 space-y-8">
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
                          onChange={(e) => {
                            const epochs = parseInt(e.target.value);
                            setTrainingConfig({
                              ...trainingConfig,
                              epochs,
                            });
                            setAgentMessages((prev) => [
                              ...prev,
                              {
                                type: "agent",
                                text: `Training epochs set to ${epochs}. More epochs typically lead to better accuracy.`,
                                timestamp: new Date(),
                              },
                            ]);
                          }}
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
                              onClick={() => {
                                setTrainingConfig({
                                  ...trainingConfig,
                                  batch_size: size,
                                });
                                setAgentMessages((prev) => [
                                  ...prev,
                                  {
                                    type: "agent",
                                    text: `Batch size set to ${size}. This affects memory usage and convergence speed.`,
                                    timestamp: new Date(),
                                  },
                                ]);
                              }}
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
                              Start from collective knowledge for better
                              accuracy
                            </p>
                          </div>
                        </div>
                        <button
                          type="button"
                          onClick={() => {
                            const newValue = !trainingConfig.use_pretrained;
                            setTrainingConfig({
                              ...trainingConfig,
                              use_pretrained: newValue,
                            });
                            setAgentMessages((prev) => [
                              ...prev,
                              {
                                type: "agent",
                                text: newValue
                                  ? "Using pre-trained weights from global model. This accelerates convergence."
                                  : "Training from scratch. This may take longer but could find unique patterns.",
                                timestamp: new Date(),
                              },
                            ]);
                          }}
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
                          {selectedData.length} datasets
                        </span>
                      </div>
                      <div className="flex justify-between">
                        <span className="text-emerald-100">Total Samples:</span>
                        <span className="font-bold">
                          {selectedData.reduce((acc, id) => {
                            const data = trainingData.find((d) => d.id === id);
                            return acc + (data?.samples || 0);
                          }, 0)}
                        </span>
                      </div>
                      <div className="flex justify-between">
                        <span className="text-emerald-100">
                          Estimated Time:
                        </span>
                        <span className="font-bold">
                          {Math.round(
                            (selectedData.reduce((acc, id) => {
                              const data = trainingData.find(
                                (d) => d.id === id
                              );
                              return acc + (data?.samples || 0);
                            }, 0) *
                              trainingConfig.epochs) /
                              5000
                          )}{" "}
                          min
                        </span>
                      </div>
                      <div className="flex justify-between">
                        <span className="text-emerald-100">
                          Will Share Update:
                        </span>
                        <span className="font-bold">
                          {user?.federated_consent?.share_updates
                            ? "Yes"
                            : "No"}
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
                          <div className="flex items-center">
                            <TrendingUp className="w-5 h-5 text-emerald-500 mr-3" />
                            <span className="text-slate-700 dark:text-slate-300">
                              Accuracy
                            </span>
                          </div>
                          <span className="text-2xl font-bold text-emerald-600 dark:text-emerald-400">
                            {(results.accuracy * 100).toFixed(1)}%
                          </span>
                        </div>

                        <div className="flex items-center justify-between p-3 bg-slate-50 dark:bg-slate-700/50 rounded-lg">
                          <span className="text-slate-700 dark:text-slate-300">
                            Training Time
                          </span>
                          <span className="text-xl font-semibold">
                            {results.training_time.toFixed(0)}s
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

                        <div className="flex items-center justify-between p-3 bg-slate-50 dark:bg-slate-700/50 rounded-lg">
                          <span className="text-slate-700 dark:text-slate-300">
                            Model Size
                          </span>
                          <span className="text-xl font-semibold">
                            {results.model_size}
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
                              ? "✓ Your model update will contribute to the global model"
                              : "Enable sharing in settings to contribute"}
                          </p>
                          {results.improvements && (
                            <div className="mt-2">
                              <p className="text-sm font-medium text-slate-700 dark:text-slate-300">
                                Improvements:
                              </p>
                              <ul className="text-sm text-slate-600 dark:text-slate-400 mt-1 space-y-1">
                                {results.improvements.map((imp, idx) => (
                                  <li key={idx} className="flex items-center">
                                    <div className="w-1.5 h-1.5 rounded-full bg-emerald-500 mr-2"></div>
                                    {imp}
                                  </li>
                                ))}
                              </ul>
                            </div>
                          )}
                        </div>
                      </div>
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
