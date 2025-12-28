"use client";

import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import { 
  Mail, 
  Shield, 
  Calendar, 
  CheckCircle, 
  XCircle,
  Edit3,
  Camera,
  User,
  Phone,
  MapPin,
  Clock
} from "lucide-react";

const FADE_IN_VARIANTS = {
  hidden: { opacity: 0, y: 20 },
  visible: { 
    opacity: 1, 
    y: 0,
    transition: { duration: 0.5, ease: "easeOut" }
  }
};

const STAGGER_VARIANTS = {
  hidden: { opacity: 0 },
  visible: {
    opacity: 1,
    transition: {
      staggerChildren: 0.1,
      delayChildren: 0.2
    }
  }
};

export default function ProfilePage() {
  const [user, setUser] = useState(null);
  const [isEditing, setIsEditing] = useState(false);
  const [editedUser, setEditedUser] = useState(null);

  useEffect(() => {
    const storedUser = localStorage.getItem("user");
    if (storedUser) {
      const parsedUser = JSON.parse(storedUser);
      setUser(parsedUser);
      setEditedUser(parsedUser);
    }
  }, []);

  const handleSave = () => {
    setUser(editedUser);
    localStorage.setItem("user", JSON.stringify(editedUser));
    setIsEditing(false);
  };

  const handleCancel = () => {
    setEditedUser(user);
    setIsEditing(false);
  };

  const handleInputChange = (field, value) => {
    setEditedUser(prev => ({ ...prev, [field]: value }));
  };

  if (!user || !editedUser) {
    return (
      <div className="min-h-screen bg-slate-50 dark:bg-slate-950 flex items-center justify-center">
        <motion.div
          animate={{ rotate: 360 }}
          transition={{ duration: 1, repeat: Infinity, ease: "linear" }}
          className="w-12 h-12 border-4 border-emerald-500 border-t-transparent rounded-full"
        />
      </div>
    );
  }

  const ProfileField = ({ icon: Icon, label, value, field, type = "text" }) => (
    <motion.div variants={FADE_IN_VARIANTS} className="flex items-start space-x-4 p-4 rounded-xl bg-white/50 dark:bg-slate-900/50 backdrop-blur-sm ring-1 ring-slate-900/5 dark:ring-slate-100/10">
      <div className="p-2 bg-emerald-100 dark:bg-emerald-900/30 rounded-lg">
        <Icon className="w-5 h-5 text-emerald-600 dark:text-emerald-400" />
      </div>
      <div className="flex-1">
        <label className="text-sm font-medium text-slate-600 dark:text-slate-400">
          {label}
        </label>
        {isEditing && field ? (
          <input
            type={type}
            value={value}
            onChange={(e) => handleInputChange(field, e.target.value)}
            className="mt-1 w-full px-3 py-2 bg-white dark:bg-slate-800 border border-slate-300 dark:border-slate-700 rounded-lg text-slate-900 dark:text-slate-100 focus:ring-2 focus:ring-emerald-500 focus:border-emerald-500"
          />
        ) : (
          <p className="text-slate-900 dark:text-slate-100 font-medium">{value}</p>
        )}
      </div>
    </motion.div>
  );

  const StatusBadge = ({ verified }) => (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${
      verified 
        ? "bg-green-100 text-green-800 dark:bg-green-900/30 dark:text-green-400" 
        : "bg-amber-100 text-amber-800 dark:bg-amber-900/30 dark:text-amber-400"
    }`}>
      {verified ? (
        <>
          <CheckCircle className="w-3 h-3 mr-1" />
          Verified
        </>
      ) : (
        <>
          <Clock className="w-3 h-3 mr-1" />
          Pending
        </>
      )}
    </span>
  );

  return (
    <div className="min-h-screen bg-slate-50 dark:bg-slate-950">
      <div className="max-w-4xl mx-auto px-6 py-12">
        {/* Header Section */}
        <motion.div
          variants={STAGGER_VARIANTS}
          initial="hidden"
          animate="visible"
          className="text-center mb-12"
        >
          <motion.h1 variants={FADE_IN_VARIANTS} className="text-4xl font-bold text-slate-900 dark:text-slate-50 mb-4">
            My Profile
          </motion.h1>
          <motion.p variants={FADE_IN_VARIANTS} className="text-lg text-slate-600 dark:text-slate-400">
            Manage your personal information and account settings
          </motion.p>
        </motion.div>

        {/* Profile Card */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6, delay: 0.2 }}
          className="bg-white/80 dark:bg-slate-900/80 backdrop-blur-lg rounded-2xl shadow-xl ring-1 ring-slate-900/5 dark:ring-slate-100/10 overflow-hidden"
        >
          {/* Profile Header */}
          <div className="relative bg-gradient-to-br from-emerald-500 to-green-600 p-8">
            <div className="flex flex-col items-center">
              <motion.div
                whileHover={{ scale: 1.05 }}
                className="relative mb-4"
              >
                <div className="w-24 h-24 rounded-full overflow-hidden ring-4 ring-white/30">
                  {user.avatar ? (
                    <img
                      src={user.avatar}
                      alt={user.name}
                      className="w-full h-full object-cover"
                    />
                  ) : (
                    <div className="w-full h-full bg-slate-200 dark:bg-slate-700 flex items-center justify-center">
                      <User className="w-12 h-12 text-slate-400 dark:text-slate-500" />
                    </div>
                  )}
                </div>
                {isEditing && (
                  <button className="absolute bottom-0 right-0 p-2 bg-white dark:bg-slate-800 rounded-full shadow-lg ring-1 ring-slate-900/10 hover:ring-slate-900/20">
                    <Camera className="w-4 h-4 text-slate-600 dark:text-slate-400" />
                  </button>
                )}
              </motion.div>
              
              <h2 className="text-2xl font-bold text-white mb-2">
                {isEditing ? (
                  <input
                    type="text"
                    value={editedUser.name}
                    onChange={(e) => handleInputChange("name", e.target.value)}
                    className="bg-white/20 text-white placeholder-white/70 border-none rounded-lg px-3 py-1 text-center"
                  />
                ) : (
                  user.name
                )}
              </h2>
              
              <div className="flex items-center space-x-2">
                <StatusBadge verified={user.email_verified} />
                {user.is_active && (
                  <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-green-100 text-green-800 dark:bg-green-900/30 dark:text-green-400">
                    <Shield className="w-3 h-3 mr-1" />
                    Active
                  </span>
                )}
              </div>
            </div>

            {/* Edit Button */}
            <motion.button
              whileHover={{ scale: 1.05 }}
              whileTap={{ scale: 0.95 }}
              onClick={() => setIsEditing(!isEditing)}
              className="absolute top-6 right-6 p-2 bg-white/20 hover:bg-white/30 rounded-lg backdrop-blur-sm transition-all duration-200"
            >
              <Edit3 className="w-5 h-5 text-white" />
            </motion.button>
          </div>

          {/* Profile Information */}
          <div className="p-8">
            <motion.div
              variants={STAGGER_VARIANTS}
              className="grid grid-cols-1 md:grid-cols-2 gap-4"
            >
              <ProfileField
                icon={Mail}
                label="Email Address"
                value={editedUser.email}
                field="email"
                type="email"
              />
              
              <ProfileField
                icon={User}
                label="User ID"
                value={user.id}
              />
              
              <ProfileField
                icon={Phone}
                label="Phone Number"
                value={editedUser.phone || "Not provided"}
                field="phone"
              />
              
              <ProfileField
                icon={Shield}
                label="Two-Factor Authentication"
                value={user.two_factor_enabled ? "Enabled" : "Disabled"}
              />
              
              <ProfileField
                icon={Calendar}
                label="Member Since"
                value={new Date(user.created_at).toLocaleDateString('en-US', { 
                  year: 'numeric', 
                  month: 'long', 
                  day: 'numeric' 
                })}
              />
              
              <ProfileField
                icon={Clock}
                label="Last Updated"
                value={new Date(user.updated_at || user.created_at).toLocaleDateString('en-US', { 
                  year: 'numeric', 
                  month: 'short', 
                  day: 'numeric',
                  hour: '2-digit',
                  minute: '2-digit'
                })}
              />
            </motion.div>

            {/* Action Buttons */}
            {isEditing && (
              <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                className="flex justify-end space-x-4 mt-8 pt-6 border-t border-slate-200 dark:border-slate-800"
              >
                <button
                  onClick={handleCancel}
                  className="px-6 py-2.5 text-slate-600 dark:text-slate-400 bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 rounded-lg font-medium transition-colors duration-200"
                >
                  Cancel
                </button>
                <button
                  onClick={handleSave}
                  className="px-6 py-2.5 bg-emerald-600 hover:bg-emerald-700 text-white rounded-lg font-medium transition-colors duration-200"
                >
                  Save Changes
                </button>
              </motion.div>
            )}
          </div>
        </motion.div>

        {/* Additional Info Card */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.4 }}
          className="mt-8 bg-emerald-50 dark:bg-emerald-900/20 rounded-xl p-6 ring-1 ring-emerald-200 dark:ring-emerald-800"
        >
          <div className="flex items-start space-x-3">
            <div className="p-2 bg-emerald-100 dark:bg-emerald-900/30 rounded-lg">
              <Shield className="w-5 h-5 text-emerald-600 dark:text-emerald-400" />
            </div>
            <div>
              <h3 className="font-semibold text-emerald-900 dark:text-emerald-100 mb-1">
                Account Security
              </h3>
              <p className="text-sm text-emerald-700 dark:text-emerald-300">
                Your account information is encrypted and securely stored. We recommend enabling two-factor authentication for added security.
              </p>
            </div>
          </div>
        </motion.div>
      </div>
    </div>
  );
}