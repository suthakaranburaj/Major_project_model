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
} from "lucide-react";

export default function UploadPage() {
  const { user } = useAuth();
  const { showToast } = useToast();
  const router = useRouter();

  const [file, setFile] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [formData, setFormData] = useState({
    data_type: "ecg_image",
    data_label: "Normal",
    is_public: false,
    description: "",
  });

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
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();

    if (!file) {
      showToast("Please select a file", "error");
      return;
    }

    setUploading(true);

    const uploadFormData = new FormData();
    uploadFormData.append("file", file);
    uploadFormData.append("data_type", formData.data_type);
    uploadFormData.append("data_label", formData.data_label);
    uploadFormData.append("is_public", formData.is_public.toString());

    if (formData.description) {
      uploadFormData.append("description", formData.description);
    }

    try {
      const response = await apiClient.post(
        "/api/v1/federated/upload",
        uploadFormData,
        {
          headers: {
            "Content-Type": "multipart/form-data",
          },
        }
      );

      showToast("ECG data uploaded successfully!", "success");

      // Reset form
      setFile(null);
      setFormData({
        data_type: "ecg_image",
        data_label: "Normal",
        is_public: false,
        description: "",
      });

      // Navigate to training page
      setTimeout(() => {
        router.push("/train");
      }, 1500);
    } catch (error) {
      console.error("Upload error:", error);
      showToast("Upload failed. Please try again.", "error");
    } finally {
      setUploading(false);
    }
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
    <div className="min-h-screen bg-gradient-to-b from-slate-50 to-white dark:from-slate-950 dark:to-slate-900 py-12">
      <div className="max-w-4xl mx-auto px-4">
        <div className="text-center mb-10">
          <h1 className="text-4xl font-bold text-slate-900 dark:text-white mb-3">
            Upload ECG Data
          </h1>
          <p className="text-lg text-slate-600 dark:text-slate-400">
            Add your ECG samples to train models and contribute to federated
            learning
          </p>
        </div>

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
                    onClick={() =>
                      setFormData({ ...formData, data_label: label })
                    }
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
                    onClick={() =>
                      setFormData({
                        ...formData,
                        is_public: !formData.is_public,
                      })
                    }
                    className={`relative inline-flex h-6 w-11 items-center rounded-full transition-colors ${
                      formData.is_public
                        ? "bg-emerald-500 hover:bg-emerald-600"
                        : "bg-slate-300 dark:bg-slate-600 hover:bg-slate-400"
                    }`}
                  >
                    <span
                      className={`inline-block h-4 w-4 transform rounded-full bg-white transition-transform ${
                        formData.is_public ? "translate-x-6" : "translate-x-1"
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
                      setFormData({ ...formData, description: e.target.value })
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
                    Uploading...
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

        {/* Info Section */}
        <div className="mt-8 grid grid-cols-1 md:grid-cols-3 gap-6">
          <div className="bg-blue-50 dark:bg-blue-900/20 rounded-xl p-6">
            <div className="w-12 h-12 rounded-full bg-blue-100 dark:bg-blue-800 flex items-center justify-center mb-4">
              <Shield className="w-6 h-6 text-blue-600 dark:text-blue-400" />
            </div>
            <h4 className="font-semibold text-slate-900 dark:text-white mb-2">
              Privacy First
            </h4>
            <p className="text-sm text-slate-600 dark:text-slate-400">
              Your raw data never leaves your device. Only encrypted model
              updates are shared.
            </p>
          </div>

          <div className="bg-emerald-50 dark:bg-emerald-900/20 rounded-xl p-6">
            <div className="w-12 h-12 rounded-full bg-emerald-100 dark:bg-emerald-800 flex items-center justify-center mb-4">
              <Eye className="w-6 h-6 text-emerald-600 dark:text-emerald-400" />
            </div>
            <h4 className="font-semibold text-slate-900 dark:text-white mb-2">
              Granular Control
            </h4>
            <p className="text-sm text-slate-600 dark:text-slate-400">
              Choose exactly what to share and receive. Withdraw consent
              anytime.
            </p>
          </div>

          <div className="bg-purple-50 dark:bg-purple-900/20 rounded-xl p-6">
            <div className="w-12 h-12 rounded-full bg-purple-100 dark:bg-purple-800 flex items-center justify-center mb-4">
              <CheckCircle className="w-6 h-6 text-purple-600 dark:text-purple-400" />
            </div>
            <h4 className="font-semibold text-slate-900 dark:text-white mb-2">
              Better Predictions
            </h4>
            <p className="text-sm text-slate-600 dark:text-slate-400">
              Collective intelligence improves accuracy for everyone while
              keeping data private.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
