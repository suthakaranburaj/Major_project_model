"use client";

import { useState, useEffect } from "react";
import { motion } from "framer-motion";
import Link from "next/link";
import { useRouter } from "next/navigation";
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
  AlertCircle,
  ArrowRight,
} from "lucide-react";
import { Navbar } from "@/components/layout/Navbar";
import { apiClient } from "@/helper/commonHelper";
import { useToast } from "@/components/ui/ToastProvider";
import { useGoogleLogin } from "@react-oauth/google";

// Animation variants from the Hero component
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

const FADE_IN_UP_VARIANTS = {
  hidden: { opacity: 0, y: 20 },
  show: { opacity: 1, y: 0 },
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
    <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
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
      className="block w-full pl-10 pr-3 py-2.5 bg-slate-50/50 dark:bg-slate-800/40 text-slate-900 dark:text-slate-50 rounded-lg ring-1 ring-inset ring-slate-900/10 dark:ring-slate-100/10 placeholder:text-slate-400 dark:placeholder:text-slate-500 focus:ring-2 focus:ring-inset focus:ring-emerald-500 transition-all duration-200"
    />
  </div>
);

const PasswordField = ({ id, placeholder, value, onChange }) => {
  const [showPassword, setShowPassword] = useState(false);
  return (
    <div className="relative">
      <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
        <Lock className="h-5 w-5 text-slate-400" />
      </div>
      <input
        id={id}
        name={id}
        type={showPassword ? "text" : "password"}
        placeholder={placeholder}
        value={value}
        onChange={onChange}
        required
        className="block w-full pl-10 pr-12 py-2.5 bg-slate-50/50 dark:bg-slate-800/40 text-slate-900 dark:text-slate-50 rounded-lg ring-1 ring-inset ring-slate-900/10 dark:ring-slate-100/10 placeholder:text-slate-400 dark:placeholder:text-slate-500 focus:ring-2 focus:ring-inset focus:ring-emerald-500 transition-all duration-200"
      />
      <button
        type="button"
        onClick={() => setShowPassword(!showPassword)}
        className="absolute inset-y-0 right-0 pr-3 flex items-center text-slate-400 hover:text-slate-600 dark:hover:text-slate-300 transition-colors duration-200"
      >
        {showPassword ? (
          <EyeOff className="h-5 w-5" />
        ) : (
          <Eye className="h-5 w-5" />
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
      <div className="h-1.5 w-full bg-slate-200 dark:bg-slate-700 rounded-full mt-1">
        <div
          className={`h-full rounded-full transition-all duration-300 ${color}`}
          style={{ width }}
        ></div>
      </div>
      <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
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
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState("");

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
    if (error) setError("");
  };

  const handleSubmit = async (e) => {
    e.preventDefault();

    if (formData.password !== formData.confirmPassword) {
      setError("Passwords do not match");
      return;
    }

    if (!formData.agreeTerms || !formData.agreeDataConsent) {
      setError("Please agree to terms and data consent");
      return;
    }

    setIsLoading(true);
    setError("");

    const payload = {
      email: formData.email,
      password: formData.password,
      name:
        formData.userType === "Patient" ? "" : formData.institutionName || "",
    };

    try {
      const { data, error } = await apiClient.post("/users/create", payload);
      if (error) {
        setError(error || "Registration failed");
        return;
      }

      showToast("Account created successfully! Please sign in.", "success");
      router.push("/login");
    } catch (err) {
      setError("Registration failed. Please try again.");
      console.error(err);
    } finally {
      setIsLoading(false);
    }
  };

  const handleGoogleSuccess = async (response) => {
    setIsLoading(true);
    setError("");
    try {
      // Handle Google registration
      // You'll need to implement this based on your backend
      console.log("Google registration response:", response);
      showToast("Google registration successful!", "success");
      router.push("/");
    } catch (err) {
      console.error("Google registration error:", err);
      setError("Google registration failed. Please try again.");
    } finally {
      setIsLoading(false);
    }
  };

  const handleGoogleError = () => {
    setError("Google sign-in failed. Please try again.");
  };

  const googleLogin = useGoogleLogin({
    onSuccess: handleGoogleSuccess,
    onError: handleGoogleError,
    flow: "implicit",
  });

  const userTypes = [
    {
      value: "Patient",
      label: "Patient",
      icon: <User className="w-5 h-5 text-slate-400" />,
    },
    {
      value: "Doctor",
      label: "Doctor",
      icon: <Stethoscope className="w-5 h-5 text-slate-400" />,
    },
    {
      value: "Researcher",
      label: "Researcher",
      icon: <Briefcase className="w-5 h-5 text-slate-400" />,
    },
    {
      value: "Medical Student",
      label: "Medical Student",
      icon: <GraduationCap className="w-5 h-5 text-slate-400" />,
    },
  ];

  return (
    <div className="relative min-h-screen overflow-hidden bg-slate-50 dark:bg-slate-950 flex items-center justify-center p-4 pt-16 mt-10">
      {/* Background decorative element matching Login page */}
      <Navbar />
      <div
        className="absolute inset-0 -z-10 bg-[radial-gradient(45rem_45rem_at_50%_50%,_theme(colors.emerald.100),_transparent_80%)] dark:bg-[radial-gradient(45rem_45rem_at_50%_50%,_theme(colors.emerald.950/40%),_transparent_80%)]"
        aria-hidden="true"
      />

      <motion.div
        initial="hidden"
        animate="show"
        variants={FADE_IN_STAGGER_VARIANTS}
        className="max-w-lg w-full"
      >
        {/* Register Form Card */}
        <motion.div
          variants={FADE_IN_UP_VARIANTS}
          className="bg-white/60 dark:bg-slate-900/60 backdrop-blur-lg ring-1 ring-slate-900/10 dark:ring-slate-100/10 rounded-2xl shadow-2xl p-8"
        >
          <div className="text-center mb-8">
            <div className="inline-flex items-center justify-center w-16 h-16 rounded-full bg-gradient-to-r from-emerald-500 to-emerald-600 mb-4 shadow-lg">
              <Sparkles className="w-8 h-8 text-white" />
            </div>
            <h1 className="text-3xl font-bold text-slate-900 dark:text-slate-50 mb-1">
              Create Secure Account
            </h1>
            <p className="text-slate-600 dark:text-slate-400">
              Join the future of ECG diagnostics.
            </p>
          </div>

          <form onSubmit={handleSubmit} className="space-y-6">
            {error && (
              <div className="mb-4 p-3 bg-red-500/10 border border-red-500/20 rounded-lg flex items-center space-x-3">
                <AlertCircle className="w-5 h-5 text-red-500 flex-shrink-0" />
                <p className="text-red-700 dark:text-red-400 text-sm">
                  {error}
                </p>
              </div>
            )}

            {/* Section: Account Details */}
            <div>
              <h2 className="text-lg font-semibold text-emerald-600 dark:text-emerald-400 mb-3">
                Account Details
              </h2>
              <div className="space-y-4">
                <div>
                  <label
                    htmlFor="email"
                    className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-2"
                  >
                    Email Address
                  </label>
                  <InputField
                    icon={<Mail className="h-5 w-5 text-slate-400" />}
                    id="email"
                    type="email"
                    placeholder="you@example.com"
                    value={formData.email}
                    onChange={handleChange}
                  />
                </div>

                <div>
                  <label
                    htmlFor="password"
                    className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-2"
                  >
                    Password
                  </label>
                  <PasswordField
                    id="password"
                    placeholder="••••••••"
                    value={formData.password}
                    onChange={handleChange}
                  />
                  <PasswordStrengthIndicator password={formData.password} />
                </div>

                <div>
                  <label
                    htmlFor="confirmPassword"
                    className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-2"
                  >
                    Confirm Password
                  </label>
                  <PasswordField
                    id="confirmPassword"
                    placeholder="••••••••"
                    value={formData.confirmPassword}
                    onChange={handleChange}
                  />
                </div>
              </div>
            </div>

            {/* Section: Professional Context */}
            <div>
              <h2 className="text-lg font-semibold text-emerald-600 dark:text-emerald-400 mb-3">
                Professional Context
              </h2>
              <div>
                <label
                  htmlFor="userType"
                  className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-2"
                >
                  User Type
                </label>
                <div className="relative">
                  <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                    <User className="h-5 w-5 text-slate-400" />
                  </div>
                  <select
                    id="userType"
                    name="userType"
                    value={formData.userType}
                    onChange={handleChange}
                    className="block w-full pl-10 pr-3 py-2.5 bg-slate-50/50 dark:bg-slate-800/40 text-slate-900 dark:text-slate-50 rounded-lg ring-1 ring-inset ring-slate-900/10 dark:ring-slate-100/10 focus:ring-2 focus:ring-inset focus:ring-emerald-500 transition-all duration-200 appearance-none"
                  >
                    {userTypes.map((type) => (
                      <option
                        key={type.value}
                        value={type.value}
                        className="bg-white dark:bg-slate-800"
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
                    <div>
                      <label
                        htmlFor="institutionName"
                        className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-2"
                      >
                        Hospital/Institution Name
                      </label>
                      <InputField
                        icon={<Building className="h-5 w-5 text-slate-400" />}
                        id="institutionName"
                        type="text"
                        placeholder="e.g., Mayo Clinic"
                        value={formData.institutionName}
                        onChange={handleChange}
                      />
                    </div>
                    <div>
                      <label
                        htmlFor="registrationId"
                        className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-2"
                      >
                        Registration Number/ID
                      </label>
                      <InputField
                        icon={<Briefcase className="h-5 w-5 text-slate-400" />}
                        id="registrationId"
                        type="text"
                        placeholder="e.g., MD-123456"
                        value={formData.registrationId}
                        onChange={handleChange}
                      />
                    </div>
                  </motion.div>
                )}
              </div>
            </div>

            {/* Section: Legal & Security */}
            <div>
              <h2 className="text-lg font-semibold text-emerald-600 dark:text-emerald-400 mb-3">
                Legal & Security
              </h2>
              <div className="space-y-4">
                <label
                  htmlFor="agreeTerms"
                  className="flex items-start cursor-pointer text-sm text-slate-600 dark:text-slate-400"
                >
                  <input
                    id="agreeTerms"
                    name="agreeTerms"
                    type="checkbox"
                    checked={formData.agreeTerms}
                    onChange={handleChange}
                    required
                    className="h-4 w-4 rounded border-slate-300 dark:border-slate-600 bg-white/50 dark:bg-slate-800/50 text-emerald-500 focus:ring-emerald-500 mr-3 mt-0.5"
                  />
                  <span>
                    I agree to the{" "}
                    <Link
                      href="/terms"
                      className="text-emerald-600 dark:text-emerald-400 hover:underline"
                    >
                      Terms of Service
                    </Link>{" "}
                    and{" "}
                    <Link
                      href="/privacy"
                      className="text-emerald-600 dark:text-emerald-400 hover:underline"
                    >
                      Privacy Policy
                    </Link>
                    .
                  </span>
                </label>
                <label
                  htmlFor="agreeDataConsent"
                  className="flex items-start cursor-pointer text-sm text-slate-600 dark:text-slate-400"
                >
                  <input
                    id="agreeDataConsent"
                    name="agreeDataConsent"
                    type="checkbox"
                    checked={formData.agreeDataConsent}
                    onChange={handleChange}
                    required
                    className="h-4 w-4 rounded border-slate-300 dark:border-slate-600 bg-white/50 dark:bg-slate-800/50 text-emerald-500 focus:ring-emerald-500 mr-3 mt-0.5"
                  />
                  <span>
                    I understand and consent to the use of my uploaded ECG data
                    for diagnostic classification by the AI model.
                  </span>
                </label>
              </div>
            </div>

            {/* Submit Button */}
            <button
              type="submit"
              disabled={
                isLoading || !formData.agreeTerms || !formData.agreeDataConsent
              }
              className="group relative w-full inline-flex items-center justify-center px-6 py-3 text-base font-semibold text-white bg-emerald-600 rounded-full hover:bg-emerald-700 dark:bg-emerald-500 dark:text-white dark:hover:bg-emerald-600 transition-all duration-300 shadow-lg disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {isLoading ? (
                <>
                  <div className="w-4 h-4 mr-2 border-2 border-current border-t-transparent rounded-full animate-spin"></div>
                  <span>Creating Account...</span>
                </>
              ) : (
                <>
                  <span>Create Secure Account</span>
                  <ShieldCheck className="w-4 h-4 ml-1.5 group-hover:scale-110 transition-transform duration-200" />
                </>
              )}
            </button>
          </form>

          {/* Divider */}
          <div className="mt-6">
            <div className="relative">
              <div className="absolute inset-0 flex items-center">
                <div className="w-full border-t border-slate-300 dark:border-slate-700"></div>
              </div>
              <div className="relative flex justify-center text-sm">
                <span className="px-2 bg-white/0 backdrop-blur-sm text-slate-500 dark:text-slate-400">
                  Or continue with
                </span>
              </div>
            </div>
          </div>

          {/* Social Login */}
          <div className="mt-6">
            <button
              onClick={() => googleLogin()}
              className="w-full inline-flex justify-center items-center py-2.5 px-4 rounded-lg shadow-sm bg-white dark:bg-slate-800 text-sm font-medium text-slate-600 dark:text-slate-300 ring-1 ring-inset ring-slate-900/10 dark:ring-slate-100/10 hover:bg-slate-50 dark:hover:bg-slate-700 transition-colors duration-200"
            >
              <svg className="w-5 h-5 mr-3" viewBox="0 0 24 24">
                <path
                  fill="currentColor"
                  d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z"
                />
                <path
                  fill="currentColor"
                  d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"
                />
                <path
                  fill="currentColor"
                  d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z"
                />
                <path
                  fill="currentColor"
                  d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z"
                />
              </svg>
              Sign up with Google
            </button>
          </div>

          <div className="mt-8 text-center">
            <p className="text-sm text-slate-600 dark:text-slate-400">
              Already have an account?{" "}
              <Link
                href="/login"
                className="font-semibold text-emerald-600 dark:text-emerald-400 hover:text-emerald-500 dark:hover:text-emerald-300 transition-colors duration-200"
              >
                Sign In
              </Link>
            </p>
          </div>
        </motion.div>

        {/* 2FA Setup Link */}
        <motion.div variants={FADE_IN_UP_VARIANTS} className="mt-4 text-center">
          <Link
            href="/setup-2fa"
            className="group inline-flex items-center text-sm text-emerald-600 dark:text-emerald-400 hover:text-emerald-500 dark:hover:text-emerald-300 transition-colors duration-200"
          >
            <ShieldCheck className="w-4 h-4 mr-2 group-hover:scale-110 transition-transform duration-200" />
            Set up Two-Factor Authentication (Recommended)
          </Link>
        </motion.div>
      </motion.div>
    </div>
  );
}
