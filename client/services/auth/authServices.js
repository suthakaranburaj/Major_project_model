import { apiClient } from "@/helper/commonHelper";

export const registerUser = async (data) => {
  const response = await apiClient.post("/api/v1/auth/register", data);
  return response;
};

export const loginUser = async (data) => {
  // Check if it's Google login
  if (data.googleToken) {
    const response = await apiClient.post("/api/v1/auth/google", {
      token: data.googleToken,
    });
    return response;
  }

  // Regular email/password login
  const response = await apiClient.post("/api/v1/auth/login", data);
  return response;
};

export const logoutUser = async () => {
  const response = await apiClient.post("/api/v1/auth/logout");
  return response;
};

export const getCurrentUser = async () => {
  const response = await apiClient.get("/api/v1/auth/me");
  return response;
};

export const refreshTokens = async () => {
  const response = await apiClient.post("/api/v1/auth/refresh");
  return response;
};

export const logoutAllDevices = async () => {
  const response = await apiClient.post("/api/v1/auth/logout/all");
  return response;
};

export const getCsrfToken = async () => {
  const response = await apiClient.get("/api/v1/auth/csrf-token");
  return response;
};
