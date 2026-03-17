import axios from "axios";

// Base URL from environment
const base_url = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
const base_url2 = process.env.NEXT_PUBLIC_PYTHON_PUBLIC_API_URL;
const base_url3 = process.env.NEXT_PUBLIC_PYTHON2_PUBLIC_API_URL;

// Helper to get cookie by name
export const getCookie = (name) => {
  if (typeof document === "undefined") {
    return "";
  }
  const value = `; ${document.cookie}`;
  const parts = value.split(`; ${name}=`);
  if (parts.length === 2) return parts.pop().split(";").shift();
  return "";
};

// Flag to prevent multiple refresh attempts
let isRefreshing = false;
let refreshSubscribers = [];

// Function to subscribe to token refresh
const subscribeTokenRefresh = (callback) => {
  refreshSubscribers.push(callback);
};

// Function to execute all refresh subscribers
const onRefreshed = (token) => {
  refreshSubscribers.forEach((callback) => callback(token));
  refreshSubscribers = [];
};

// Create axios instance with interceptors
const createApiClient = (baseURL) => {
  const instance = axios.create({
    baseURL,
    withCredentials: true, // Important for cookies
  });

  // Request interceptor
  instance.interceptors.request.use(
    (config) => {
      // Get CSRF token from cookie
      const csrfToken = getCookie("csrf_token");
      if (
        csrfToken &&
        ["post", "put", "patch", "delete"].includes(
          config.method?.toLowerCase()
        )
      ) {
        config.headers["X-CSRF-Token"] = csrfToken;
      }

      // Get access token from cookie for Authorization header
      const accessToken = getCookie("access_token");
      if (accessToken) {
        config.headers["Authorization"] = `Bearer ${accessToken}`;
      }

      return config;
    },
    (error) => {
      return Promise.reject(error);
    }
  );

  // Response interceptor for handling 401 errors and token refresh
  instance.interceptors.response.use(
    (response) => response,
    async (error) => {
      const originalRequest = error.config;

      // If error is 401 and we haven't tried to refresh yet
      if (error.response?.status === 401 && !originalRequest._retry) {
        if (isRefreshing) {
          // If already refreshing, wait for the new token
          return new Promise((resolve) => {
            subscribeTokenRefresh((token) => {
              originalRequest.headers["Authorization"] = `Bearer ${token}`;
              resolve(instance(originalRequest));
            });
          });
        }

        originalRequest._retry = true;
        isRefreshing = true;

        try {
          // Try to refresh the token
          const refreshResponse = await instance.post("/api/v1/auth/refresh");

          if (refreshResponse.data) {
            // Update the original request with new token
            const newAccessToken = getCookie("access_token");
            if (newAccessToken) {
              originalRequest.headers[
                "Authorization"
              ] = `Bearer ${newAccessToken}`;
            }

            // Execute all waiting requests
            onRefreshed(newAccessToken);

            // Retry the original request
            return instance(originalRequest);
          }
        } catch (refreshError) {
          console.error("Token refresh failed:", refreshError);
          // Clear auth data and redirect to login
          if (typeof window !== "undefined") {
            localStorage.removeItem("user");
            localStorage.removeItem("access_token");
            localStorage.removeItem("refresh_token");
            localStorage.removeItem("token");
            window.location.href = "/login";
          }
          return Promise.reject(refreshError);
        } finally {
          isRefreshing = false;
        }
      }

      return Promise.reject(error);
    }
  );

  return {
    get: async (url, config = {}) => {
      try {
        const response = await instance.get(url, config);
        return { data: response.data, error: null };
      } catch (error) {
        return {
          data: null,
          error:
            error.response?.data?.detail || error.message || "Request failed",
        };
      }
    },

    post: async (url, data, config = {}) => {
      try {
        const response = await instance.post(url, data, config);
        return { data: response.data, error: null };
      } catch (error) {
        return {
          data: null,
          error:
            error.response?.data?.detail || error.message || "Request failed",
        };
      }
    },

    put: async (url, data, config = {}) => {
      try {
        const response = await instance.put(url, data, config);
        return { data: response.data, error: null };
      } catch (error) {
        return {
          data: null,
          error:
            error.response?.data?.detail || error.message || "Request failed",
        };
      }
    },

    patch: async (url, data, config = {}) => {
      try {
        const response = await instance.patch(url, data, config);
        return { data: response.data, error: null };
      } catch (error) {
        return {
          data: null,
          error:
            error.response?.data?.detail || error.message || "Request failed",
        };
      }
    },

    delete: async (url, config = {}) => {
      try {
        const response = await instance.delete(url, config);
        return { data: response.data, error: null };
      } catch (error) {
        return {
          data: null,
          error:
            error.response?.data?.detail || error.message || "Request failed",
        };
      }
    },
  };
};

// Create API clients for different base URLs
export const apiClient = createApiClient(base_url);
export const apiClient2 = base_url2 ? createApiClient(base_url2) : apiClient;
export const apiClient3 = base_url3 ? createApiClient(base_url3) : apiClient;

// Async handler utility
export const asyncHandler = (fn) => {
  return async (...args) => {
    try {
      return await fn(...args);
    } catch (error) {
      console.error("Error:", error);
      throw error;
    }
  };
};
