"use client";

import { useState, useEffect } from "react";
import { motion } from "framer-motion";
import Link from "next/link";
import {
  Eye,
  EyeOff,
  ShieldCheck,
  Sparkles,
  User,
  Lock,
  Mail,
  Building,
  Stethoscope,
  GraduationCap,
  Briefcase,
} from "lucide-react";
import { Navbar } from "@/components/layout/Navbar";
import { apiClient } from "@/helper/commonHelper";
import { useRouter } from "next/navigation";
import { useToast } from "@/components/ui/ToastProvider";

const FADE_IN_STAGGER_VARIANTS = {
  hidden: { opacity: 0, y: 20 },
  show: {
    opacity: 1,
    y: 0,
    transition: {
      staggerChildren: 0.1,
    },
  },
};

const InputField = ({
  icon,
  id,
  type,
  placeholder,
  value,
  onChange,
  required = true,
}) => (
  <div className="relative">
    <div className="absolute inset-y-0 left-0 pl-4 flex items-center pointer-events-none">
      {icon}
    </div>
    <input
      id={id}
      name={id}
      type={type}
      placeholder={placeholder}
      value={value}
      onChange={onChange}
      required={required}
      className="w-full pl-12 pr-4 py-3 bg-white/10 text-white rounded-lg border border-white/20 focus:ring-2 focus:ring-green-400 focus:border-green-400 transition-all placeholder-gray-400"
    />
  </div>
);

const PasswordField = ({ id, placeholder, value, onChange }) => {
  const [showPassword, setShowPassword] = useState(false);
  return (
    <div className="relative">
      <div className="absolute inset-y-0 left-0 pl-4 flex items-center pointer-events-none">
        <Lock className="w-5 h-5 text-gray-400" />
      </div>
      <input
        id={id}
        name={id}
        type={showPassword ? "text" : "password"}
        placeholder={placeholder}
        value={value}
        onChange={onChange}
        required
        className="w-full pl-12 pr-12 py-3 bg-white/10 text-white rounded-lg border border-white/20 focus:ring-2 focus:ring-green-400 focus:border-green-400 transition-all placeholder-gray-400"
      />
      <button
        type="button"
        onClick={() => setShowPassword(!showPassword)}
        className="absolute inset-y-0 right-0 pr-4 flex items-center text-gray-400 hover:text-white"
      >
        {showPassword ? (
          <EyeOff className="w-5 h-5" />
        ) : (
          <Eye className="w-5 h-5" />
        )}
      </button>
    </div>
  );
};

const PasswordStrengthIndicator = ({ password }) => {
  const getStrength = () => {
    let score = 0;
    if (password.length >= 8) score++;
    if (/[A-Z]/.test(password)) score++;
    if (/[a-z]/.test(password)) score++;
    if (/[0-9]/.test(password)) score++;
    if (/[^A-Za-z0-9]/.test(password)) score++;
    return score;
  };

  const strength = getStrength();
  const color = [
    "",
    "bg-red-500",
    "bg-orange-500",
    "bg-yellow-500",
    "bg-blue-500",
    "bg-green-500",
  ][strength];
  const width = `${(strength / 5) * 100}%`;

  return (
    <div>
      <div className="h-1.5 w-full bg-white/20 rounded-full mt-1">
        <div
          className={`h-full rounded-full transition-all duration-300 ${color}`}
          style={{ width }}
        ></div>
      </div>
      <p className="text-xs text-gray-400 mt-1">
        A strong password has uppercase, lowercase, numbers, and symbols.
      </p>
    </div>
  );
};

export default function RegisterPage() {
  const router = useRouter();
  const { showToast } = useToast();
  const [formData, setFormData] = useState({
    email: "",
    password: "",
    confirmPassword: "",
    userType: "Patient",
    institutionName: "",
    registrationId: "",
    agreeTerms: false,
    agreeDataConsent: false,
  });

  const [isProfessional, setIsProfessional] = useState(false);

  useEffect(() => {
    setIsProfessional(
      formData.userType === "Doctor" || formData.userType === "Researcher"
    );
  }, [formData.userType]);

  const handleChange = (e) => {
    const { name, value, type, checked } = e.target;
    setFormData((prev) => ({
      ...prev,
      [name]: type === "checkbox" ? checked : value,
    }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    // Basic client-side validation
    if (formData.password !== formData.confirmPassword) {
      showToast("Passwords do not match", "error");
      return;
    }

    const payload = {
      email: formData.email,
      password: formData.password,
      name: formData.userType === "Patient" ? "" : formData.institutionName || "",
    };

    const { data, error } = await apiClient.post("/users/create", payload);
    if (error) {
      showToast(error || "Registration failed", "error");
      return;
    }

    showToast("Account created — please sign in", "success");
    router.push("/login");
  };

  const userTypes = [
    {
      value: "Patient",
      label: "Patient",
      icon: <User className="w-5 h-5 mr-2" />,
    },
    {
      value: "Doctor",
      label: "Doctor",
      icon: <Stethoscope className="w-5 h-5 mr-2" />,
    },
    {
      value: "Researcher",
      label: "Researcher",
      icon: <Briefcase className="w-5 h-5 mr-2" />,
    },
    {
      value: "Medical Student",
      label: "Medical Student",
      icon: <GraduationCap className="w-5 h-5 mr-2" />,
    },
  ];

  return (
    <>
      <div className="relative min-h-screen overflow-hidden bg-gray-900 text-white flex items-center justify-center p-4 pt-16">
        <Navbar />

        {/* Animated Blobs */}
        <div className="absolute top-0 -left-1/4 w-96 h-96 bg-blue-600 rounded-full mix-blend-screen filter blur-3xl opacity-20 animate-blob"></div>
        <div className="absolute top-0 -right-1/4 w-96 h-96 bg-green-600 rounded-full mix-blend-screen filter blur-3xl opacity-20 animate-blob animation-delay-2000"></div>
        <div className="absolute -bottom-8 left-1/3 w-96 h-96 bg-emerald-500 rounded-full mix-blend-screen filter blur-3xl opacity-20 animate-blob animation-delay-4000"></div>

        <motion.div
          initial="hidden"
          animate="show"
          variants={FADE_IN_STAGGER_VARIANTS}
          className="max-w-lg w-full relative z-10"
        >
          <div className="w-full bg-gray-800/50 backdrop-blur-lg rounded-2xl shadow-2xl border border-white/10 overflow-hidden">
            <div className="p-8 sm:p-10">
              <div className="text-center mb-8">
                <div className="inline-flex items-center justify-center w-16 h-16 rounded-full bg-gradient-to-r from-blue-600 to-green-600 mb-4 shadow-lg">
                  <Sparkles className="w-8 h-8 text-white" />
                </div>
                <h1 className="text-3xl font-bold text-white mb-1">
                  Create Secure Account
                </h1>
                <p className="text-gray-400">
                  Join the future of ECG diagnostics.
                </p>
              </div>

              <form onSubmit={handleSubmit} className="space-y-6">
                {/* Section: Account Details */}
                <div>
                  <h2 className="text-lg font-semibold text-green-400 mb-3">
                    Account Details
                  </h2>
                  <div className="space-y-4">
                    <InputField
                      icon={<Mail className="w-5 h-5 text-gray-400" />}
                      id="email"
                      type="email"
                      placeholder="Email Address"
                      value={formData.email}
                      onChange={handleChange}
                    />
                    <PasswordField
                      id="password"
                      placeholder="Password"
                      value={formData.password}
                      onChange={handleChange}
                    />
                    <PasswordStrengthIndicator password={formData.password} />
                    <PasswordField
                      id="confirmPassword"
                      placeholder="Confirm Password"
                      value={formData.confirmPassword}
                      onChange={handleChange}
                    />
                  </div>
                </div>

                {/* Section: Professional Context */}
                <div>
                  <h2 className="text-lg font-semibold text-green-400 mb-3">
                    Professional Context
                  </h2>
                  <div className="relative">
                    <div className="absolute inset-y-0 left-0 pl-4 flex items-center pointer-events-none">
                      <User className="w-5 h-5 text-gray-400" />
                    </div>
                    <select
                      id="userType"
                      name="userType"
                      value={formData.userType}
                      onChange={handleChange}
                      className="w-full pl-12 pr-4 py-3 bg-white/10 text-white rounded-lg border border-white/20 focus:ring-2 focus:ring-green-400 focus:border-green-400 appearance-none"
                    >
                      {userTypes.map((type) => (
                        <option
                          key={type.value}
                          value={type.value}
                          className="bg-gray-800"
                        >
                          {type.label}
                        </option>
                      ))}
                    </select>
                  </div>

                  {isProfessional && (
                    <motion.div
                      initial={{ opacity: 0, height: 0 }}
                      animate={{ opacity: 1, height: "auto" }}
                      transition={{ duration: 0.3 }}
                      className="space-y-4 mt-4 overflow-hidden"
                    >
                      <InputField
                        icon={<Building className="w-5 h-5 text-gray-400" />}
                        id="institutionName"
                        type="text"
                        placeholder="Hospital/Institution Name"
                        value={formData.institutionName}
                        onChange={handleChange}
                      />
                      <InputField
                        icon={<Briefcase className="w-5 h-5 text-gray-400" />}
                        id="registrationId"
                        type="text"
                        placeholder="Registration Number/ID"
                        value={formData.registrationId}
                        onChange={handleChange}
                      />
                    </motion.div>
                  )}
                </div>

                {/* Section: Legal & Security */}
                <div>
                  <h2 className="text-lg font-semibold text-green-400 mb-3">
                    Legal & Security
                  </h2>
                  <div className="space-y-4">
                    <label
                      htmlFor="agreeTerms"
                      className="flex items-start cursor-pointer text-sm text-gray-400"
                    >
                      <input
                        id="agreeTerms"
                        name="agreeTerms"
                        type="checkbox"
                        checked={formData.agreeTerms}
                        onChange={handleChange}
                        required
                        className="h-5 w-5 rounded border-gray-500 bg-white/20 text-green-500 focus:ring-green-500 mr-3 mt-0.5"
                      />
                      <span>
                        I agree to the{" "}
                        <Link
                          href="/terms"
                          className="text-green-400 hover:underline"
                        >
                          Terms of Service
                        </Link>{" "}
                        and{" "}
                        <Link
                          href="/privacy"
                          className="text-green-400 hover:underline"
                        >
                          Privacy Policy
                        </Link>
                        .
                      </span>
                    </label>
                    <label
                      htmlFor="agreeDataConsent"
                      className="flex items-start cursor-pointer text-sm text-gray-400"
                    >
                      <input
                        id="agreeDataConsent"
                        name="agreeDataConsent"
                        type="checkbox"
                        checked={formData.agreeDataConsent}
                        onChange={handleChange}
                        required
                        className="h-5 w-5 rounded border-gray-500 bg-white/20 text-green-500 focus:ring-green-500 mr-3 mt-0.5"
                      />
                      <span>
                        I understand and consent to the use of my uploaded ECG
                        data for diagnostic classification by the AI model.
                      </span>
                    </label>
                  </div>
                </div>

                <button
                  type="submit"
                  className="w-full flex justify-center items-center px-4 py-4 bg-gradient-to-r from-blue-600 to-green-600 text-white font-bold rounded-lg hover:from-blue-700 hover:to-green-700 transition-all duration-300 shadow-lg hover:shadow-xl disabled:opacity-60 transform hover:-translate-y-1"
                  disabled={!formData.agreeTerms || !formData.agreeDataConsent}
                >
                  Create Secure Account
                  <ShieldCheck className="w-5 h-5 ml-2" />
                </button>
              </form>

              <div className="mt-8 text-center">
                <p className="text-sm text-gray-400">
                  Already have an account?{" "}
                  <Link
                    href="/login"
                    className="font-medium text-green-400 hover:underline"
                  >
                    Sign In
                  </Link>
                </p>
              </div>
            </div>

            <div className="px-6 py-4 bg-black/20 border-t border-white/10">
              <Link
                href="/setup-2fa"
                className="group flex items-center justify-center text-sm text-gray-400 hover:text-white transition-colors"
              >
                <ShieldCheck className="w-5 h-5 text-green-500 mr-2" />
                Set up Two-Factor Authentication (Recommended)
              </Link>
            </div>
          </div>
        </motion.div>
      </div>
      <style jsx>{`
        @keyframes blob {
          0% {
            transform: translate(0px, 0px) scale(1);
          }
          33% {
            transform: translate(30px, -50px) scale(1.1);
          }
          66% {
            transform: translate(-20px, 20px) scale(0.9);
          }
          100% {
            transform: translate(0px, 0px) scale(1);
          }
        }
        .animate-blob {
          animation: blob 7s infinite;
        }
        .animation-delay-2000 {
          animation-delay: 2s;
        }
        .animation-delay-4000 {
          animation-delay: 4s;
        }
      `}</style>
    </>
  );
}
