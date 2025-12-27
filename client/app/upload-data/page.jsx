"use client";

import { useState, useCallback, useEffect } from "react";
import { motion } from "framer-motion";
import { useRouter } from "next/navigation";
import {
  Upload,
  File,
  Image,
  Database,
  Brain,
  Globe,
  Shield,
  AlertCircle,
  Check,
  X,
  BarChart3,
  Clock,
  Users,
} from "lucide-react";
import { Navbar } from "@/components/layout/Navbar";
import { useToast } from "@/components/ui/ToastProvider";
import { useAuth } from "@/components/auth/AuthProvider";
import { apiClient } from "@/helper/commonHelper";

const FADE_IN_STAGGER_VARIANTS = {
  hidden: { opacity: 0, y: 20 },
  show: {
    opacity: 1,
    y: 0,
    transition: { staggerChildren: 0.1 },
  },
};

const FADE_IN_UP_VARIANTS = {
  hidden: { opacity: 0, y: 20 },
  show: { opacity: 1, y: 0 },
};

const DataCard = ({ title, description, icon, color }) => (
  <div className="bg-white/60 dark:bg-slate-900/60 backdrop-blur-lg ring-1 ring-slate-900/10 dark:ring-slate-100/10 rounded-xl p-6">
    <div
      className={`inline-flex items-center justify-center w-12 h-12 rounded-full ${color} mb-4`}
    >
      {icon}
    </div>
    <h3 className="text-lg font-semibold text-slate-900 dark:text-slate-50 mb-2">
      {title}
    </h3>
    <p className="text-sm text-slate-600 dark:text-slate-400">{description}</p>
  </div>
);

const UploadZone = ({ onDrop, isDragActive }) => (
  <div
    className={`border-3 border-dashed rounded-2xl p-12 text-center cursor-pointer transition-all duration-300 ${
      isDragActive
        ? "border-emerald-500 bg-emerald-50/50 dark:bg-emerald-900/20"
        : "border-slate-300 dark:border-slate-700 hover:border-emerald-400 dark:hover:border-emerald-600"
    }`}
  >
    <Upload className="w-16 h-16 mx-auto mb-6 text-slate-400" />
    <h3 className="text-xl font-semibold mb-3">
      {isDragActive ? "Drop your ECG files here" : "Drag & drop ECG data"}
    </h3>
    <p className="text-slate-500 dark:text-slate-400 mb-4">
      Supported formats: CSV, DICOM, NIfTI, PNG, JPG
    </p>
    <button className="px-6 py-2.5 bg-emerald-600 text-white rounded-lg hover:bg-emerald-700 transition-colors">
      Browse Files
    </button>
  </div>
);

export default function DataUploadPage() {
  const router = useRouter();
  const { showToast } = useToast();
  const { user } = useAuth();
  const [files, setFiles] = useState([]);
  const [isUploading, setIsUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [datasetInfo, setDatasetInfo] = useState(null);
  const [isDragActive, setIsDragActive] = useState(false);
  const [selectedModel, setSelectedModel] = useState("local");
  const [sharingPreferences, setSharingPreferences] = useState({
    shareWithGlobal: false,
    shareGradientsOnly: true,
    anonymizeData: true,
  });

  useEffect(() => {
    fetchDatasetInfo();
  }, []);

  const fetchDatasetInfo = async () => {
    try {
      const response = await apiClient.get("/api/v1/data/info");
      if (response.data) {
        setDatasetInfo(response.data);
      }
    } catch (error) {
      console.error("Failed to fetch dataset info:", error);
    }
  };

  const handleDragEnter = useCallback((e) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragActive(true);
  }, []);

  const handleDragLeave = useCallback((e) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragActive(false);
  }, []);

  const handleDragOver = useCallback((e) => {
    e.preventDefault();
    e.stopPropagation();
  }, []);

  const handleDrop = useCallback(
    async (e) => {
      e.preventDefault();
      e.stopPropagation();
      setIsDragActive(false);

      const droppedFiles = Array.from(e.dataTransfer.files);
      if (droppedFiles.length === 0) return;

      // Filter for medical/ECG files
      const validExtensions = [
        ".csv",
        ".dcm",
        ".nii",
        ".nii.gz",
        ".png",
        ".jpg",
        ".jpeg",
      ];
      const validFiles = droppedFiles.filter((file) => {
        const ext = file.name
          .toLowerCase()
          .substring(file.name.lastIndexOf("."));
        return validExtensions.includes(ext);
      });

      if (validFiles.length === 0) {
        showToast(
          "Please upload valid ECG files (CSV, DICOM, NIfTI, PNG, JPG)",
          "error"
        );
        return;
      }

      setFiles(validFiles);
    },
    [showToast]
  );

  const handleFileInput = (e) => {
    const selectedFiles = Array.from(e.target.files);
    setFiles((prev) => [...prev, ...selectedFiles]);
  };

  const removeFile = (index) => {
    setFiles((prev) => prev.filter((_, i) => i !== index));
  };

  const uploadFiles = async () => {
    if (files.length === 0) {
      showToast("Please select files to upload", "error");
      return;
    }

    setIsUploading(true);
    setUploadProgress(0);

    try {
      for (let i = 0; i < files.length; i++) {
        const formData = new FormData();
        formData.append("file", files[i]);
        formData.append("model_type", selectedModel);
        formData.append(
          "sharing_preferences",
          JSON.stringify(sharingPreferences)
        );
        formData.append(
          "metadata",
          JSON.stringify({
            original_name: files[i].name,
            size: files[i].size,
            type: files[i].type,
          })
        );

        const response = await apiClient.post("/api/v1/data/upload", formData, {
          headers: {
            "Content-Type": "multipart/form-data",
          },
          onUploadProgress: (progressEvent) => {
            const percentCompleted = Math.round(
              (progressEvent.loaded * 100) / progressEvent.total
            );
            setUploadProgress(percentCompleted);
          },
        });

        if (!response.data) {
          throw new Error(`Failed to upload ${files[i].name}`);
        }

        // Update progress for each file
        setUploadProgress(((i + 1) / files.length) * 100);
      }

      showToast("Files uploaded successfully!", "success");
      setFiles([]);
      fetchDatasetInfo();
    } catch (error) {
      console.error("Upload error:", error);
      showToast("Upload failed. Please try again.", "error");
    } finally {
      setIsUploading(false);
      setUploadProgress(0);
    }
  };

  const prepareTraining = async () => {
    if (!datasetInfo || datasetInfo.total_samples < 10) {
      showToast("Need at least 10 samples to start training", "warning");
      return;
    }

    try {
      const response = await apiClient.post("/api/v1/train/prepare", {
        model_type: selectedModel,
        use_global_data: sharingPreferences.shareWithGlobal,
      });

      if (response.data) {
        router.push("/train");
      }
    } catch (error) {
      console.error("Training preparation failed:", error);
      showToast("Failed to prepare training", "error");
    }
  };

  return (
    <div className="relative min-h-screen overflow-hidden bg-slate-50 dark:bg-slate-950 p-4 pt-16 mt-10">
      <Navbar />
      <div className="absolute inset-0 -z-10 bg-[radial-gradient(45rem_45rem_at_50%_50%,_theme(colors.emerald.100),_transparent_80%)] dark:bg-[radial-gradient(45rem_45rem_at_50%_50%,_theme(colors.emerald.950/40%),_transparent_80%)]" />

      <motion.div
        initial="hidden"
        animate="show"
        variants={FADE_IN_STAGGER_VARIANTS}
        className="max-w-7xl mx-auto"
      >
        {/* Header */}
        <motion.div variants={FADE_IN_UP_VARIANTS} className="mb-8">
          <h1 className="text-3xl font-bold text-slate-900 dark:text-slate-50 mb-2">
            Medical Data Management
          </h1>
          <p className="text-slate-600 dark:text-slate-400">
            Upload ECG data for training local and global diagnostic models
          </p>
        </motion.div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
          {/* Left Column - Upload Section */}
          <motion.div
            variants={FADE_IN_UP_VARIANTS}
            className="lg:col-span-2 space-y-8"
          >
            {/* Model Selection */}
            <div className="bg-white/60 dark:bg-slate-900/60 backdrop-blur-lg ring-1 ring-slate-900/10 dark:ring-slate-100/10 rounded-2xl p-6">
              <h2 className="text-xl font-semibold mb-4">
                Select Training Target
              </h2>
              <div className="grid grid-cols-2 gap-4">
                <button
                  onClick={() => setSelectedModel("local")}
                  className={`p-4 rounded-xl border-2 transition-all duration-200 ${
                    selectedModel === "local"
                      ? "border-emerald-500 bg-emerald-50 dark:bg-emerald-900/20"
                      : "border-slate-200 dark:border-slate-800 hover:border-emerald-300"
                  }`}
                >
                  <Brain className="w-8 h-8 mx-auto mb-3 text-emerald-500" />
                  <h3 className="font-semibold mb-1">Local Model</h3>
                  <p className="text-sm text-slate-500 dark:text-slate-400">
                    Train on your private data only
                  </p>
                </button>
                <button
                  onClick={() => setSelectedModel("global")}
                  className={`p-4 rounded-xl border-2 transition-all duration-200 ${
                    selectedModel === "global"
                      ? "border-blue-500 bg-blue-50 dark:bg-blue-900/20"
                      : "border-slate-200 dark:border-slate-800 hover:border-blue-300"
                  }`}
                >
                  <Globe className="w-8 h-8 mx-auto mb-3 text-blue-500" />
                  <h3 className="font-semibold mb-1">Global Model</h3>
                  <p className="text-sm text-slate-500 dark:text-slate-400">
                    Contribute to federated learning
                  </p>
                </button>
              </div>
            </div>

            {/* Upload Zone */}
            <div
              onDragEnter={handleDragEnter}
              onDragLeave={handleDragLeave}
              onDragOver={handleDragOver}
              onDrop={handleDrop}
              className="bg-white/60 dark:bg-slate-900/60 backdrop-blur-lg ring-1 ring-slate-900/10 dark:ring-slate-100/10 rounded-2xl p-6"
            >
              <h2 className="text-xl font-semibold mb-6">Upload ECG Data</h2>
              <input
                type="file"
                multiple
                onChange={handleFileInput}
                className="hidden"
                id="file-upload"
                accept=".csv,.dcm,.nii,.nii.gz,.png,.jpg,.jpeg"
              />
              <label htmlFor="file-upload">
                <UploadZone onDrop={handleDrop} isDragActive={isDragActive} />
              </label>

              {/* File List */}
              {files.length > 0 && (
                <div className="mt-6">
                  <h3 className="font-semibold mb-4">
                    Selected Files ({files.length})
                  </h3>
                  <div className="space-y-3 max-h-64 overflow-y-auto">
                    {files.map((file, index) => (
                      <div
                        key={index}
                        className="flex items-center justify-between p-4 bg-slate-50/50 dark:bg-slate-800/40 rounded-lg"
                      >
                        <div className="flex items-center">
                          <File className="w-5 h-5 mr-3 text-slate-400" />
                          <div>
                            <p className="font-medium">{file.name}</p>
                            <p className="text-sm text-slate-500 dark:text-slate-400">
                              {(file.size / 1024 / 1024).toFixed(2)} MB
                            </p>
                          </div>
                        </div>
                        <button
                          onClick={() => removeFile(index)}
                          className="text-red-500 hover:text-red-700"
                        >
                          <X className="w-5 h-5" />
                        </button>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Sharing Preferences */}
              <div className="mt-6 space-y-4">
                <h3 className="font-semibold">Sharing Preferences</h3>
                <div className="space-y-3">
                  <label className="flex items-center">
                    <input
                      type="checkbox"
                      checked={sharingPreferences.shareWithGlobal}
                      onChange={(e) =>
                        setSharingPreferences((prev) => ({
                          ...prev,
                          shareWithGlobal: e.target.checked,
                        }))
                      }
                      className="mr-3 h-4 w-4 rounded border-slate-300 dark:border-slate-600 text-emerald-500"
                    />
                    <span>Share gradients with global model</span>
                  </label>
                  <label className="flex items-center">
                    <input
                      type="checkbox"
                      checked={sharingPreferences.shareGradientsOnly}
                      onChange={(e) =>
                        setSharingPreferences((prev) => ({
                          ...prev,
                          shareGradientsOnly: e.target.checked,
                        }))
                      }
                      className="mr-3 h-4 w-4 rounded border-slate-300 dark:border-slate-600 text-emerald-500"
                    />
                    <span>Share gradients only (no raw data)</span>
                  </label>
                  <label className="flex items-center">
                    <input
                      type="checkbox"
                      checked={sharingPreferences.anonymizeData}
                      onChange={(e) =>
                        setSharingPreferences((prev) => ({
                          ...prev,
                          anonymizeData: e.target.checked,
                        }))
                      }
                      className="mr-3 h-4 w-4 rounded border-slate-300 dark:border-slate-600 text-emerald-500"
                    />
                    <span>Anonymize patient data</span>
                  </label>
                </div>
              </div>

              {/* Upload Button */}
              <div className="mt-8">
                <button
                  onClick={uploadFiles}
                  disabled={isUploading || files.length === 0}
                  className="w-full py-3 bg-emerald-600 text-white rounded-lg hover:bg-emerald-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
                >
                  {isUploading ? (
                    <div className="flex items-center justify-center">
                      <div className="w-4 h-4 mr-2 border-2 border-current border-t-transparent rounded-full animate-spin"></div>
                      Uploading... {uploadProgress}%
                    </div>
                  ) : (
                    "Upload & Process Data"
                  )}
                </button>
              </div>
            </div>
          </motion.div>

          {/* Right Column - Stats & Info */}
          <motion.div variants={FADE_IN_UP_VARIANTS} className="space-y-8">
            {/* Dataset Stats */}
            <div className="bg-white/60 dark:bg-slate-900/60 backdrop-blur-lg ring-1 ring-slate-900/10 dark:ring-slate-100/10 rounded-2xl p-6">
              <h2 className="text-xl font-semibold mb-6">Dataset Statistics</h2>
              {datasetInfo ? (
                <div className="space-y-4">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center">
                      <Database className="w-5 h-5 mr-3 text-emerald-500" />
                      <span className="text-slate-600 dark:text-slate-400">
                        Total Samples
                      </span>
                    </div>
                    <span className="font-semibold">
                      {datasetInfo.total_samples}
                    </span>
                  </div>
                  <div className="flex items-center justify-between">
                    <div className="flex items-center">
                      <Image className="w-5 h-5 mr-3 text-blue-500" />
                      <span className="text-slate-600 dark:text-slate-400">
                        Images
                      </span>
                    </div>
                    <span className="font-semibold">
                      {datasetInfo.image_count}
                    </span>
                  </div>
                  <div className="flex items-center justify-between">
                    <div className="flex items-center">
                      <BarChart3 className="w-5 h-5 mr-3 text-purple-500" />
                      <span className="text-slate-600 dark:text-slate-400">
                        CSV Files
                      </span>
                    </div>
                    <span className="font-semibold">
                      {datasetInfo.csv_count}
                    </span>
                  </div>
                  <div className="flex items-center justify-between">
                    <div className="flex items-center">
                      <Clock className="w-5 h-5 mr-3 text-orange-500" />
                      <span className="text-slate-600 dark:text-slate-400">
                        Last Updated
                      </span>
                    </div>
                    <span className="font-semibold text-sm">
                      {new Date(datasetInfo.last_updated).toLocaleDateString()}
                    </span>
                  </div>
                </div>
              ) : (
                <div className="text-center py-8">
                  <div className="w-8 h-8 mx-auto mb-3 border-2 border-emerald-500 border-t-transparent rounded-full animate-spin"></div>
                  <p className="text-slate-500 dark:text-slate-400">
                    Loading statistics...
                  </p>
                </div>
              )}
            </div>

            {/* Data Cards */}
            <div className="space-y-4">
              <DataCard
                title="Data Privacy"
                description="Your data is encrypted and never leaves your device without consent"
                icon={<Shield className="w-6 h-6 text-white" />}
                color="bg-emerald-500"
              />
              <DataCard
                title="Federated Learning"
                description="Train global models without sharing raw data, only gradients"
                icon={<Users className="w-6 h-6 text-white" />}
                color="bg-blue-500"
              />
            </div>

            {/* Start Training Button */}
            <button
              onClick={prepareTraining}
              disabled={!datasetInfo || datasetInfo.total_samples < 10}
              className="w-full py-3 bg-gradient-to-r from-emerald-600 to-blue-600 text-white rounded-lg hover:from-emerald-700 hover:to-blue-700 disabled:opacity-50 disabled:cursor-not-allowed transition-all duration-300"
            >
              Prepare Training Session
            </button>
          </motion.div>
        </div>
      </motion.div>
    </div>
  );
}
