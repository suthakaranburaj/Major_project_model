import { apiClient, apiClient2 } from "@/helper/commonHelper";

// Create a new session
export const createSection = async (payload = {}) => {
  const resp = await apiClient.post("/api/v1/sessions", payload);
  if (resp.data && resp.data.session_id) {
    const createdAt = resp.data.created_at || new Date().toISOString();
    const section = {
      _id: resp.data.session_id,
      title: payload.title || "New Chat",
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
    return { data: { data: resp.data.sessions } };
  }
  return resp;
};

// Get messages for a session - map to { data: { data: { chats: [...] } } }
export const getSection = async (sectionId, params = {}) => {
  const resp = await apiClient.get(`/api/v1/sessions/${sectionId}/messages`, { params });
  if (resp.data && Array.isArray(resp.data.messages)) {
    const chats = resp.data.messages.map((m) => ({
      _id: m._id || m.id || String(Date.now()),
      message: m.content,
      isUser: m.role === "user",
      createdAt: m.created_at || m.createdAt || new Date().toISOString(),
    }));
    return { data: { data: { chats } } };
  }
  return resp;
};

// Send message to session -> backend returns { reply }
export const sendMessage = async (sectionId, payload = {}) => {
  console.log(payload)
  const text = payload.message || payload.text || "";
  const image = payload.image || null;
  const resp = await apiClient.post(`/api/v1/sessions/${sectionId}/query`, {
    text,
    image,
  });
  if (resp.data && resp.data.reply) {
    return { data: { data: { aiMessage: { message: resp.data.reply } } } };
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

