from fastapi import APIRouter, Request, Body, HTTPException, UploadFile, File, Form
from typing import Dict, Any, Optional
from datetime import datetime
import uuid
import base64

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
async def post_section_message(
    request: Request,
    section_id: str,
    text: Optional[str] = Form(None),
    message: Optional[str] = Form(None),
    image: Optional[UploadFile] = File(None)
):
    """
    Handle messages with optional image upload.
    Can accept either JSON body or form data with image.
    """
    # Get the message text (either from 'text' or 'message' field)
    message_text = text or message or ""
    
    # Check if we have form data with image
    image_data = None
    if image:
        try:
            # Read and encode image as base64
            image_bytes = await image.read()
            if image_bytes:
                image_data = base64.b64encode(image_bytes).decode('utf-8')
                # Create data URL format
                image_data = f"data:{image.content_type};base64,{image_data}"
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Error processing image: {str(e)}")
    print("Image data received:", image_data)
    # If no image in form data, check for JSON body
    if not image_data:
        try:
            body = await request.json()
            message_text = body.get("message") or body.get("text") or ""
            image_data = body.get("image")  # Base64 image data from JSON
        except:
            pass  # Not JSON, use form data

    if not message_text and not image_data:
        raise HTTPException(status_code=400, detail="Either message text or image is required")

    try:
        # Use messages_controller to persist and fetch reply
        result = await messages_controller.send_query(
            session_id=section_id,
            text=message_text,
            image_data=image_data
        )
        reply = result.get("reply") if isinstance(result, dict) else None
        prediction = result.get("prediction") if isinstance(result, dict) else None
    except Exception as e:
        # On any error, return the static fallback reply
        reply = f"Hello, how can I help you? (Error: {str(e)})"
        prediction = None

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
    user_msg = {
        "_id": str(uuid.uuid4()),
        "message": message_text,
        "isUser": True,
        "createdAt": now_iso(),
        "hasImage": image_data is not None
    }
    
    ai_msg = {
        "_id": str(uuid.uuid4()),
        "message": reply,
        "isUser": False,
        "createdAt": now_iso()
    }
    
    section.setdefault("chats", []).append(user_msg)
    section.setdefault("chats", []).append(ai_msg)
    section["updatedAt"] = now_iso()

    # Return shape compatible with frontend `sendMessage` expectation
    response_data = {
        "data": {
            "aiMessage": {"message": reply},
        }
    }
    
    # Include prediction result if available
    if prediction:
        response_data["data"]["prediction"] = prediction
    
    return {"data": response_data, "error": None}