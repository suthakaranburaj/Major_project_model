import env from "../config/env.js";
import Feedback from "../models/Feedback.js";

const allowedStatuses = new Set(["new", "in_progress", "resolved", "dismissed"]);

function toArrayOfStrings(value) {
    if (!Array.isArray(value)) {
        return null;
    }
    return value.map((item) => String(item).trim()).filter((item) => item.length > 0) || null;
}

function ensureObject(value) {
    if (value && typeof value === "object" && !Array.isArray(value)) {
        return value;
    }
    return {};
}

function validationError(message) {
    const error = new Error(message);
    error.statusCode = 400;
    return error;
}

function normalizeUuidOrNull(value) {
    if (!value) return null;
    const str = String(value).trim();
    const uuidRegex = /^[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;
    return uuidRegex.test(str) ? str : null;
}

export async function createFeedbackEntry(input) {
    const {
        title,
        message,
        url,
        sourceUrl,
        userId,
        conversationId,
        email,
        image
    } = input ?? {};

    if (!title?.trim()) {
        throw validationError("Title is required");
    }

    const cleanedMessage = typeof message === "string" && message.trim().length > 0 ? message.trim() : null;
    const rawUrl = typeof sourceUrl === "string" && sourceUrl.trim().length > 0
        ? sourceUrl
        : typeof url === "string" && url.trim().length > 0
            ? url
            : null;

    const userUuid = normalizeUuidOrNull(userId);
    const conversationUuid = normalizeUuidOrNull(conversationId);

    const payload = {
        title: title.trim(),
        message: cleanedMessage,
        source_url: rawUrl,
        email: email ?? null,
        image_url: image ?? null,
        ...(userUuid ? { user_id: userUuid } : {}),
        ...(conversationUuid ? { conversation_id: conversationUuid } : {}),
    };

    if (!env.MONGODB_URI) {
        const dbError = new Error("MONGODB_URI is missing; cannot store feedback");
        dbError.statusCode = 500;
        throw dbError;
    }

    const created = await Feedback.create(payload);
    return created.toObject();
}

export async function listFeedbackEntries(filters = {}) {
    const {
        userId,
        sessionId,
        conversationId,
        limit
    } = filters ?? {};

    let query = Feedback.find({});

    if (userId) {
        query = query.where("user_id").equals(userId);
    }
    if (sessionId) {
        query = query.where("session_id").equals(sessionId);
    }
    if (conversationId) {
        query = query.where("conversation_id").equals(conversationId);
    }
    if (Number.isInteger(limit) && limit > 0) {
        query = query.limit(limit);
    }

    const data = await query.sort({ created_at: -1 }).lean();
    return data ?? [];
}

export { allowedStatuses };
