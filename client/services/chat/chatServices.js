import { apiClient, apiClient2 } from "@/helper/commonHelper";

// Create a new session
export const createSection = async (payload = {}) => {
  const title = payload.title || "New Chat";
  const resp = await apiClient.post("/api/v1/sessions", {
    metadata: { title },
  });
  if (resp.data && resp.data.session_id) {
    const createdAt = resp.data.created_at || new Date().toISOString();
    const section = {
      _id: resp.data.session_id,
      title,
      user: null,
      createdAt,
      updatedAt: createdAt,
    };
    return { data: section };
  }
  return resp;
};

// List sessions - frontend expects response.data.data to be an array
export const getSections = async (params = {}) => {
  const resp = await apiClient.get("/api/v1/sessions", { params });
  if (resp.data && resp.data.sessions) {
    const mapped = resp.data.sessions.map((s) => ({
      _id: s._id,
      title: s.title || s.metadata?.title || "New Chat",
      createdAt: s.created_at,
      updatedAt: s.last_active || s.created_at,
    }));
    return { data: { data: mapped } };
  }
  return resp;
};

// Get messages for a session - map to { data: { data: { chats: [...] } } }
export const getSection = async (sectionId, params = {}) => {
  const resp = await apiClient.get(`/api/v1/sessions/${sectionId}/messages`, {
    params,
  });
  if (resp.data && Array.isArray(resp.data.messages)) {
    const chats = resp.data.messages.map((m) => ({
      _id: m._id || m.id || String(Date.now()),
      message: m.content,
      isUser: m.role === "user",
      createdAt: m.created_at || m.createdAt || new Date().toISOString(),
      prediction: m.prediction || null,
    }));
    return { data: { data: { chats } } };
  }
  return resp;
};

// Send message to session -> backend returns { reply }
export const sendMessage = async (sectionId, payload = {}) => {
  console.log(payload);
  const text = payload.message || payload.text || "";
  const image = payload.image || null;
  const language = payload.language || null;
  const resp = await apiClient.post(`/api/v1/sessions/${sectionId}/query`, {
    text,
    image,
    language,
  });
  if (resp.data) {
    return resp.data;
  }
  return resp;
};

export const sendMessageOffline = async (sectionId, payload = {}) => {
  console.log(payload);
  const text = payload.message || payload.text || "";
  const image = payload.image || null;
  const language = payload.language || null;
  const resp = await apiClient.post(`/api/v1/sessions/${sectionId}/query-offline`, {
    text,
    image,
    language,
  });
  if (resp.data) {
    return resp.data;
  }
  return resp;
};

export const updateSectionTitle = (sectionId, payload) => {
  return apiClient.patch(`/api/v1/sessions/${sectionId}`, payload);
};

export const deleteSection = (sectionId) => {
  return apiClient.delete(`/api/v1/sessions/${sectionId}`);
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
