"use client";

import { createContext, useContext, useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import {
  registerUser,
  loginUser,
  logoutUser,
  getCurrentUser,
  refreshTokens,
} from "@/services/auth/authServices";

const AuthContext = createContext();

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    if (typeof window === "undefined") return null;
    try {
      const cached = localStorage.getItem("user");
      return cached ? JSON.parse(cached) : null;
    } catch {
      return null;
    }
  });
  const [loading, setLoading] = useState(false);
  const router = useRouter();
  const authRequestId = useRef(0);

  // Initialize auth state on mount
  useEffect(() => {
    checkAuth();
  }, []);

  // Check authentication status
  const checkAuth = async () => {
    const requestId = (authRequestId.current += 1);
    try {
      if (!user) {
        setLoading(true);
      }
      const response = await getCurrentUser();

      if (response.data) {
        setUser(response.data);
        localStorage.setItem("user", JSON.stringify(response.data));
      } else {
        // If no user data, try to refresh token
        try {
          const refreshResponse = await refreshTokens();
          if (refreshResponse.data) {
            // Token refreshed, try to get user again
            const userResponse = await getCurrentUser();
            if (userResponse.data) {
              setUser(userResponse.data);
              localStorage.setItem("user", JSON.stringify(userResponse.data));
            } else {
              if (requestId === authRequestId.current) {
                clearAuthData();
              }
            }
          } else {
            if (requestId === authRequestId.current) {
              clearAuthData();
            }
          }
        } catch (refreshError) {
          console.error("Token refresh failed:", refreshError);
          if (requestId === authRequestId.current) {
            clearAuthData();
          }
        }
      }
    } catch (error) {
      console.error("Auth check failed:", error);
      if (requestId === authRequestId.current) {
        clearAuthData();
      }
    } finally {
      if (requestId === authRequestId.current) {
        setLoading(false);
      }
    }
  };

  // Clear auth data
  const clearAuthData = () => {
    setUser(null);
    localStorage.removeItem("user");
    localStorage.removeItem("access_token");
    localStorage.removeItem("refresh_token");
    localStorage.removeItem("token");
  };

  // Login function
  const login = async (email, password) => {
    try {
      authRequestId.current += 1;
      setLoading(true);
      const response = await loginUser({ email, password });

      if (response.data) {
        const userData = response.data.user;
        setUser(userData);
        localStorage.setItem("user", JSON.stringify(userData));
        return { success: true };
      } else {
        return {
          success: false,
          error: response.error || "Login failed",
        };
      }
    } catch (error) {
      console.error("Login error:", error);
      return {
        success: false,
        error: error.message || "Login failed",
      };
    } finally {
      setLoading(false);
    }
  };

  // Google login function
  const googleLogin = async (googleToken) => {
    try {
      authRequestId.current += 1;
      setLoading(true);
      const response = await loginUser({ googleToken });

      if (response.data) {
        const userData = response.data.user;
        setUser(userData);
        localStorage.setItem("user", JSON.stringify(userData));
        return { success: true };
      } else {
        return {
          success: false,
          error: response.error || "Google login failed",
        };
      }
    } catch (error) {
      console.error("Google login error:", error);
      return {
        success: false,
        error: error.message || "Google login failed",
      };
    } finally {
      setLoading(false);
    }
  };

  // Register function
  const register = async (userData) => {
    try {
      authRequestId.current += 1;
      setLoading(true);
      const response = await registerUser(userData);

      if (response.data) {
        const userData = response.data.user;
        setUser(userData);
        localStorage.setItem("user", JSON.stringify(userData));
        return { success: true, data: response.data };
      } else {
        return {
          success: false,
          error: response.error || "Registration failed",
        };
      }
    } catch (error) {
      console.error("Registration error:", error);
      return {
        success: false,
        error: error.message || "Registration failed",
      };
    } finally {
      setLoading(false);
    }
  };

  // Logout function
  const logout = async () => {
    try {
      setLoading(true);
      await logoutUser();
    } catch (error) {
      console.error("Logout error:", error);
    } finally {
      clearAuthData();
      setLoading(false);
      router.push("/login");
    }
  };

  const value = {
    user,
    loading,
    login,
    googleLogin,
    register,
    logout,
    checkAuth,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return context;
}
