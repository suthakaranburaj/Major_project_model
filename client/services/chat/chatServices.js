import { apiClient, apiClient2 } from "@/helper/commonHelper";

export const createSection = async (payload) => {
  const response = await apiClient.post("/sections",payload);
  return response.data;
};

export const getSections = () => {
  return apiClient.get("/sections");
};

export const getSection = (sectionId) => {
  return apiClient.get(`/sections/${sectionId}`);
};

export const sendMessage = async (sectionId, payload) => {
  // Try existing sections API first (keeps existing behavior).
  try {
    const res = await apiClient.post(`/sections/${sectionId}/message`, payload);
    if (!res.error && res.data) return res;
  } catch (e) {
    // swallow and fall through to fallback endpoint
  }

  // Fallback: call new local/remote LLM proxy
  // Build messages in simple format expected by the server
  const messages = [{ role: "user", content: payload.message }];
  const prefer_local = typeof navigator !== "undefined" ? !navigator.onLine : false;
  const body = { messages, prefer_local };

  const fallback = await apiClient.post("/api/v1/llm/chat", body);
  if (fallback.error || !fallback.data) {
    return { data: null, error: fallback.error || "LLM fallback failed" };
  }

  const text = fallback.data.text || (fallback.data.data && fallback.data.data.text) || "";

  // Return shape compatible with existing UI: { data: { data: { aiMessage: { message }}}}
  return { data: { data: { aiMessage: { message: text } } }, error: null };
};

export const updateSectionTitle = (sectionId, payload) => {
  return apiClient.put(`/sections/${sectionId}/title`, payload);
};

export const deleteSection = (sectionId) => {
  return apiClient.delete(`/sections/${sectionId}`);
};

export const python_pdf_to_text = (file) => {
  const formData = new FormData();
  formData.append("file", file); // name must match FastAPI param

  return apiClient2.post("/process-file", formData, {
    headers: {
      "Content-Type": "multipart/form-data",
    },
  });
};
export const message_python = (file) => {
  const formData = new FormData();
  formData.append("file", file); // name must match FastAPI param

  return apiClient2.post("/process-and-summarize-with-urls", formData, {
    headers: {
      "Content-Type": "multipart/form-data",
    },
  });
};

