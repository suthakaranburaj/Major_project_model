"use client";

import { useState } from "react";
import { useAuth } from "@/components/auth/AuthProvider";
import { apiClient } from "@/helper/commonHelper";
import { useToast } from "@/components/ui/ToastProvider";
import { useRouter } from "next/navigation";
import {
  Upload,
  Shield,
  Eye,
  EyeOff,
  AlertCircle,
  CheckCircle,
  Loader2,
  MessageSquare,
  Bot,
  Sparkles,
} from "lucide-react";
import { Navbar } from "@/components/layout/Navbar";

export default function UploadPage() {
  const { user } = useAuth();
  const { showToast } = useToast();
  const router = useRouter();

  const [file, setFile] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [agentMessages, setAgentMessages] = useState([
    {
      type: "agent",
      text: "Hello! I'm your AI assistant. Ready to help you upload ECG data for federated learning.",
      timestamp: new Date(),
    },
    {
      type: "agent",
      text: "Please select an ECG image file to begin. I'll help you classify and prepare it for training.",
      timestamp: new Date(),
    },
  ]);
  const [formData, setFormData] = useState({
    data_type: "ecg_image",
    data_label: "Normal",
    is_public: false,
    description: "",
  });
  const [processingSteps, setProcessingSteps] = useState([]);

  const handleFileChange = (e) => {
    const selectedFile = e.target.files[0];
    if (selectedFile) {
      // Validate file type
      if (!selectedFile.type.startsWith("image/")) {
        showToast("Please select an image file", "error");
        return;
      }

      // Validate file size (max 10MB)
      if (selectedFile.size > 10 * 1024 * 1024) {
        showToast("File size should be less than 10MB", "error");
        return;
      }

      setFile(selectedFile);

      // Add agent message
      setAgentMessages((prev) => [
        ...prev,
        {
          type: "agent",
          text: `Great! I've received your file: ${selectedFile.name}. Analyzing ECG patterns...`,
          timestamp: new Date(),
        },
      ]);

      // Simulate AI analysis
      setTimeout(() => {
        setAgentMessages((prev) => [
          ...prev,
          {
            type: "agent",
            text: "I detect a 12-lead ECG recording. Based on preliminary analysis, this appears to be a normal sinus rhythm.",
            timestamp: new Date(),
          },
        ]);
      }, 1500);
    }
  };

  const simulateProcessing = async () => {
    const steps = [
      { id: 1, title: "Validating file format", completed: false },
      { id: 2, title: "Extracting ECG signals", completed: false },
      { id: 3, title: "Analyzing rhythm patterns", completed: false },
      { id: 4, title: "Applying noise reduction", completed: false },
      { id: 5, title: "Generating embeddings", completed: false },
      { id: 6, title: "Encrypting for federated learning", completed: false },
    ];

    setProcessingSteps(steps);

    for (let i = 0; i < steps.length; i++) {
      await new Promise((resolve) => setTimeout(resolve, 800));
      setProcessingSteps((prev) =>
        prev.map((step) =>
          step.id === i + 1 ? { ...step, completed: true } : step
        )
      );
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();

    if (!file) {
      showToast("Please select a file", "error");
      return;
    }

    setUploading(true);

    // Add processing messages
    setAgentMessages((prev) => [
      ...prev,
      {
        type: "agent",
        text: "Starting upload process. I'll guide you through each step of preparing your ECG data for federated learning.",
        timestamp: new Date(),
      },
    ]);

    // Start simulation
    await simulateProcessing();

    // Simulate API call
    setTimeout(async () => {
      try {
        // In real app, this would be actual API call
        // const response = await apiClient.post("/api/v1/federated/upload", uploadFormData);

        setAgentMessages((prev) => [
          ...prev,
          {
            type: "agent",
            text: "Perfect! Your ECG data has been successfully processed and is ready for federated training. The model will learn from this data while keeping it private.",
            timestamp: new Date(),
          },
        ]);

        showToast("ECG data uploaded and processed successfully!", "success");

        // Reset form
        setFile(null);
        setProcessingSteps([]);
        setFormData({
          data_type: "ecg_image",
          data_label: "Normal",
          is_public: false,
          description: "",
        });

        // Navigate to training page
        setTimeout(() => {
          router.push("/train");
        }, 2000);
      } catch (error) {
        console.error("Upload error:", error);
        showToast("Upload failed. Please try again.", "error");
      } finally {
        setUploading(false);
      }
    }, 1000);
  };

  const arrhythmiaClasses = [
    "Normal",
    "Atrial Fibrillation",
    "Ventricular Tachycardia",
    "Sinus Bradycardia",
    "Sinus Tachycardia",
    "Other",
  ];

  return (
    <>
      <Navbar />
      <div className="min-h-screen bg-gradient-to-b from-slate-50 to-white dark:from-slate-950 dark:to-slate-900 pt-20 pb-12">
        <div className="max-w-6xl mx-auto px-4">
          <div className="text-center mb-10">
            <h1 className="text-4xl font-bold text-slate-900 dark:text-white mb-3">
              Upload ECG Data
            </h1>
            <p className="text-lg text-slate-600 dark:text-slate-400">
              Add your ECG samples to train models and contribute to federated
              learning
            </p>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
            {/* AI Agent Chat */}
            <div className="lg:col-span-1">
              <div className="bg-white dark:bg-slate-800 rounded-2xl shadow-xl p-6 h-full">
                <div className="flex items-center mb-6">
                  <div className="w-12 h-12 rounded-full bg-gradient-to-br from-emerald-500 to-emerald-600 flex items-center justify-center mr-3">
                    <Bot className="w-6 h-6 text-white" />
                  </div>
                  <div>
                    <h3 className="font-bold text-slate-900 dark:text-white">
                      AI Assistant
                    </h3>
                    <p className="text-sm text-slate-600 dark:text-slate-400">
                      Federated Learning Specialist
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
                        <div className="w-8 h-8 rounded-full bg-emerald-100 dark:bg-emerald-900/30 flex items-center justify-center mr-2 flex-shrink-0">
                          <Bot className="w-4 h-4 text-emerald-600 dark:text-emerald-400" />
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

                {/* Processing Steps */}
                {processingSteps.length > 0 && (
                  <div className="mt-6 p-4 bg-slate-50 dark:bg-slate-700/50 rounded-xl">
                    <h4 className="font-semibold text-slate-900 dark:text-white mb-4 flex items-center">
                      <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                      Processing Steps
                    </h4>
                    <div className="space-y-3">
                      {processingSteps.map((step) => (
                        <div key={step.id} className="flex items-center">
                          <div
                            className={`w-6 h-6 rounded-full flex items-center justify-center mr-3 ${
                              step.completed
                                ? "bg-emerald-500 text-white"
                                : "bg-slate-200 dark:bg-slate-600 text-slate-400"
                            }`}
                          >
                            {step.completed ? "✓" : step.id}
                          </div>
                          <span
                            className={`text-sm ${
                              step.completed
                                ? "text-emerald-600 dark:text-emerald-400 font-medium"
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

            {/* Upload Form */}
            <div className="lg:col-span-2">
              <div className="bg-white dark:bg-slate-800 rounded-2xl shadow-xl p-8">
                <form onSubmit={handleSubmit} className="space-y-8">
                  {/* File Upload */}
                  <div>
                    <label className="block text-sm font-semibold text-slate-900 dark:text-white mb-3">
                      ECG File
                    </label>
                    <div className="border-2 border-dashed border-slate-300 dark:border-slate-600 rounded-xl p-8 text-center hover:border-emerald-500 dark:hover:border-emerald-500 transition-colors">
                      <input
                        type="file"
                        onChange={handleFileChange}
                        accept="image/*"
                        className="hidden"
                        id="file-upload"
                      />
                      <label
                        htmlFor="file-upload"
                        className="cursor-pointer flex flex-col items-center"
                      >
                        <div className="w-16 h-16 rounded-full bg-emerald-100 dark:bg-emerald-900/30 flex items-center justify-center mb-4">
                          <Upload className="w-8 h-8 text-emerald-600 dark:text-emerald-400" />
                        </div>
                        <div className="mb-2">
                          <span className="font-semibold text-emerald-600 dark:text-emerald-400">
                            Click to upload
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
                      <div className="mt-4 p-4 bg-slate-50 dark:bg-slate-700 rounded-lg flex items-center justify-between">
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
                          type="button"
                          onClick={() => setFile(null)}
                          className="text-red-600 dark:text-red-400 hover:text-red-700 dark:hover:text-red-300"
                        >
                          Remove
                        </button>
                      </div>
                    )}
                  </div>

                  {/* Data Label */}
                  <div>
                    <label className="block text-sm font-semibold text-slate-900 dark:text-white mb-3">
                      Arrhythmia Classification
                    </label>
                    <div className="grid grid-cols-2 md:grid-cols-3 gap-3">
                      {arrhythmiaClasses.map((label) => (
                        <button
                          key={label}
                          type="button"
                          onClick={() => {
                            setFormData({ ...formData, data_label: label });
                            setAgentMessages((prev) => [
                              ...prev,
                              {
                                type: "agent",
                                text: `Classification set to: ${label}. I'll use this label to train the model.`,
                                timestamp: new Date(),
                              },
                            ]);
                          }}
                          className={`p-3 rounded-lg border transition-all ${
                            formData.data_label === label
                              ? "border-emerald-500 bg-emerald-50 dark:bg-emerald-900/20 text-emerald-700 dark:text-emerald-300"
                              : "border-slate-300 dark:border-slate-600 hover:border-emerald-400 dark:hover:border-emerald-500"
                          }`}
                        >
                          {label}
                        </button>
                      ))}
                    </div>
                  </div>

                  {/* Privacy Settings */}
                  <div className="border-t border-slate-200 dark:border-slate-700 pt-8">
                    <div className="flex items-center justify-between mb-6">
                      <div className="flex items-center">
                        <Shield className="w-5 h-5 text-slate-500 dark:text-slate-400 mr-3" />
                        <div>
                          <h3 className="font-semibold text-slate-900 dark:text-white">
                            Federated Learning Consent
                          </h3>
                          <p className="text-sm text-slate-600 dark:text-slate-400">
                            Control how your data contributes to collective
                            intelligence
                          </p>
                        </div>
                      </div>
                    </div>

                    <div className="space-y-6">
                      {/* Public Sharing */}
                      <div className="flex items-center justify-between p-4 bg-slate-50 dark:bg-slate-700/50 rounded-lg">
                        <div className="flex items-center">
                          <div
                            className={`p-2 rounded-lg mr-4 ${
                              formData.is_public
                                ? "bg-emerald-100 dark:bg-emerald-900/30"
                                : "bg-slate-200 dark:bg-slate-600"
                            }`}
                          >
                            {formData.is_public ? (
                              <Eye className="w-5 h-5 text-emerald-600 dark:text-emerald-400" />
                            ) : (
                              <EyeOff className="w-5 h-5 text-slate-500 dark:text-slate-400" />
                            )}
                          </div>
                          <div>
                            <h4 className="font-medium text-slate-900 dark:text-white">
                              Share for Federated Learning
                            </h4>
                            <p className="text-sm text-slate-600 dark:text-slate-400">
                              Allow this data to improve the global model (data
                              remains private, only model updates are shared)
                            </p>
                          </div>
                        </div>
                        <button
                          type="button"
                          onClick={() => {
                            const newValue = !formData.is_public;
                            setFormData({
                              ...formData,
                              is_public: newValue,
                            });
                            setAgentMessages((prev) => [
                              ...prev,
                              {
                                type: "agent",
                                text: newValue
                                  ? "Enabled federated sharing. Your encrypted model updates will contribute to the global AI model."
                                  : "Federated sharing disabled. Your data will remain completely private.",
                                timestamp: new Date(),
                              },
                            ]);
                          }}
                          className={`relative inline-flex h-6 w-11 items-center rounded-full transition-colors ${
                            formData.is_public
                              ? "bg-emerald-500 hover:bg-emerald-600"
                              : "bg-slate-300 dark:bg-slate-600 hover:bg-slate-400"
                          }`}
                        >
                          <span
                            className={`inline-block h-4 w-4 transform rounded-full bg-white transition-transform ${
                              formData.is_public
                                ? "translate-x-6"
                                : "translate-x-1"
                            }`}
                          />
                        </button>
                      </div>

                      {/* Description */}
                      <div>
                        <label className="block text-sm font-semibold text-slate-900 dark:text-white mb-3">
                          Description (Optional)
                        </label>
                        <textarea
                          value={formData.description}
                          onChange={(e) =>
                            setFormData({
                              ...formData,
                              description: e.target.value,
                            })
                          }
                          placeholder="Add notes about this ECG sample..."
                          rows={3}
                          className="w-full px-4 py-3 bg-slate-50 dark:bg-slate-700 border border-slate-300 dark:border-slate-600 rounded-lg focus:ring-2 focus:ring-emerald-500 focus:border-transparent transition-all"
                        />
                      </div>
                    </div>
                  </div>

                  {/* Submit Button */}
                  <div className="flex items-center justify-between pt-6 border-t border-slate-200 dark:border-slate-700">
                    <div className="text-sm text-slate-600 dark:text-slate-400">
                      {formData.is_public ? (
                        <div className="flex items-center">
                          <AlertCircle className="w-4 h-4 mr-2 text-emerald-500" />
                          This data will contribute to federated learning
                        </div>
                      ) : (
                        <div className="flex items-center">
                          <Shield className="w-4 h-4 mr-2 text-slate-500" />
                          This data will remain private
                        </div>
                      )}
                    </div>
                    <button
                      type="submit"
                      disabled={!file || uploading}
                      className="px-8 py-3 bg-emerald-600 hover:bg-emerald-700 dark:bg-emerald-500 dark:hover:bg-emerald-600 text-white font-semibold rounded-lg transition-colors disabled:opacity-50 disabled:cursor-not-allowed flex items-center"
                    >
                      {uploading ? (
                        <>
                          <Loader2 className="w-5 h-5 mr-2 animate-spin" />
                          Processing...
                        </>
                      ) : (
                        <>
                          <Upload className="w-5 h-5 mr-2" />
                          Upload ECG Data
                        </>
                      )}
                    </button>
                  </div>
                </form>
              </div>
            </div>
          </div>
        </div>
      </div>
    </>
  );
}
