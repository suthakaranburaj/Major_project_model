from fastapi import APIRouter, Request, Body, HTTPException
from typing import Dict, Any
from datetime import datetime
import uuid

from app.api.controllers.messages_controller import messages_controller

router = APIRouter(prefix="/sections", tags=["Sections"])

# Minimal in-memory store for sections to allow frontend testing.
# In production this would be persisted in a database.
SECTIONS: Dict[str, Dict[str, Any]] = {}


def now_iso():
    return datetime.utcnow().isoformat() + "Z"


@router.post("/")
async def create_section(body: Dict[str, Any] = Body(None)):
    title = (body or {}).get("title") or "New Chat"
    section_id = str(uuid.uuid4())
    section = {
        "_id": section_id,
        "title": title,
        "user": "local",
        "createdAt": now_iso(),
        "updatedAt": now_iso(),
        "chats": [],
    }
    SECTIONS[section_id] = section
    # Return shape expected by client services
    return {"data": section, "error": None}


@router.get("/")
async def list_sections():
    # Return list of sections (most recent first)
    sections_list = sorted(SECTIONS.values(), key=lambda s: s.get("createdAt"), reverse=True)
    return {"data": {"data": sections_list}, "error": None}


@router.get("/{section_id}")
async def get_section(section_id: str):
    section = SECTIONS.get(section_id)
    if not section:
        raise HTTPException(status_code=404, detail="Section not found")
    return {"data": {"data": section}, "error": None}


@router.put("/{section_id}/title")
async def update_section_title(section_id: str, body: Dict[str, Any] = Body(...)):
    section = SECTIONS.get(section_id)
    if not section:
        raise HTTPException(status_code=404, detail="Section not found")
    title = body.get("title")
    if title:
        section["title"] = title
        section["updatedAt"] = now_iso()
    return {"data": section, "error": None}


@router.delete("/{section_id}")
async def delete_section(section_id: str):
    if section_id in SECTIONS:
        del SECTIONS[section_id]
        return {"data": True, "error": None}
    raise HTTPException(status_code=404, detail="Section not found")


@router.post("/{section_id}/message")
async def post_section_message(request: Request, section_id: str, body: dict = Body(...)):
    # Accept either 'message' or 'text' in body
    text = body.get("message") or body.get("text") or ""

    if not text:
        raise HTTPException(status_code=400, detail="Missing 'message' in body")

    try:
        # Try to use existing messages_controller to persist and fetch reply
        result = await messages_controller.send_query(section_id, text)
        reply = result.get("reply") if isinstance(result, dict) else None
    except Exception:
        # On any error, return the static fallback reply
        reply = "Hello, how can I help you"

    # Persist messages into our in-memory store (user message + ai reply)
    section = SECTIONS.get(section_id)
    if section is None:
        # Create section automatically if missing
        section = {
            "_id": section_id,
            "title": "New Chat",
            "user": "local",
            "createdAt": now_iso(),
            "updatedAt": now_iso(),
            "chats": [],
        }
        SECTIONS[section_id] = section

    # Append user message and AI reply
    user_msg = {"_id": str(uuid.uuid4()), "message": text, "isUser": True, "createdAt": now_iso()}
    ai_msg = {"_id": str(uuid.uuid4()), "message": reply, "isUser": False, "createdAt": now_iso()}
    section.setdefault("chats", []).append(user_msg)
    section.setdefault("chats", []).append(ai_msg)
    section["updatedAt"] = now_iso()

    # Return shape compatible with frontend `sendMessage` expectation
    return {"data": {"data": {"aiMessage": {"message": reply}}}, "error": None}
