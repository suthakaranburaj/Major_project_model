from fastapi import APIRouter, Request, HTTPException, status, Body, UploadFile, File, Form
from typing import Optional, Dict, Any
import base64
import logging
from app.api.controllers.sessions_controller import sessions_controller
from app.api.controllers.messages_controller import messages_controller
from app.db.mongodb import mongodb
from bson import ObjectId
import logging

router = APIRouter(prefix="/api/v1/sessions", tags=["Sessions"])
logger = logging.getLogger(__name__)


@router.post("/")
async def create_session(request: Request, body: Optional[dict] = Body(None)):
    user_id = getattr(request.state, "user_id", None)
    metadata = (body or {}).get("metadata") if body else None
    session = await sessions_controller.create_session(user_id, metadata)
    return session


@router.get("/")
async def list_sessions(request: Request, limit: int = 50, skip: int = 0):
    user_id = getattr(request.state, "user_id", None)
    if not user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    sessions = await sessions_controller.list_sessions_for_user(user_id, limit=limit, skip=skip)
    # Serialize ObjectId and datetimes
    out = []
    for s in sessions:
        sid = s.get("_id") or s.get("id")
        try:
            sid = str(sid)
        except Exception:
            sid = sid
        metadata = s.get("metadata", {}) or {}
        title = metadata.get("title") or "New Chat"
        out.append({
            "_id": sid,
            "title": title,
            "metadata": metadata,
            "created_at": s.get("created_at"),
            "last_active": s.get("last_active"),
        })
    return {"sessions": out}


@router.get("/{session_id}/messages")
async def get_messages(request: Request, session_id: str, limit: int = 50, skip: int = 0):
    # verify access
    session = await mongodb.find_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    user_id = getattr(request.state, "user_id", None)
    # allow if session.user_id is None (anonymous) or matches requester
    sess_user = session.get("user_id")
    if sess_user and user_id and str(sess_user) != str(user_id):
        raise HTTPException(status_code=403, detail="Forbidden")

    messages = await messages_controller.get_messages(session_id, limit=limit, skip=skip)
    # serialize messages
    serialized = []
    for m in messages:
        mid = m.get("_id") or m.get("id")
        try:
            mid = str(mid)
        except Exception:
            mid = mid

        sess_id = m.get("session_id")
        try:
            sess_id = str(sess_id)
        except Exception:
            sess_id = sess_id

        created = m.get("created_at") or m.get("createdAt")
        if hasattr(created, "isoformat"):
            created = created.isoformat()

        updated = m.get("updated_at") or m.get("updatedAt")
        if hasattr(updated, "isoformat"):
            updated = updated.isoformat()

        serialized.append({
            "_id": mid,
            "session_id": sess_id,
            "role": m.get("role"),
            "content": m.get("content"),
            "status": m.get("status"),
            "meta": m.get("meta", {}),
            "created_at": created,
            "updated_at": updated,
        })

    return {"session_id": session_id, "messages": serialized}


@router.post("/{session_id}/query")
async def send_query(
    request: Request,
    session_id: str,
    text: Optional[str] = Form(None),
    image: Optional[UploadFile] = File(None),
    language: Optional[str] = Form(None),
    body: Optional[Dict[str, Any]] = Body(None, embed=False)
):
    """
    Send a query with optional text and/or image.
    Supports both form-data (for file upload) and JSON body.
    """
    logger.debug(f"Received query for session {session_id}")
    
    return await _handle_query(request, session_id, text, image, language, body, offline_only=False)


@router.post("/{session_id}/query-offline")
async def send_query_offline(
    request: Request,
    session_id: str,
    text: Optional[str] = Form(None),
    image: Optional[UploadFile] = File(None),
    language: Optional[str] = Form(None),
    body: Optional[Dict[str, Any]] = Body(None, embed=False)
):
    """
    Offline-only query. Returns ECG analysis + local model response only.
    """
    return await _handle_query(request, session_id, text, image, language, body, offline_only=True)


# Optional: Add a separate endpoint for direct image prediction if needed
@router.post("/{session_id}/predict")
async def predict_ecg_image(
    request: Request,
    session_id: str,
    image: UploadFile = File(...)
):
    """
    Direct endpoint for ECG image prediction without chat interaction.
    """
    # Verify session exists
    session = await mongodb.find_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    # Check authorization
    user_id = getattr(request.state, "user_id", None)
    sess_user = session.get("user_id")
    if sess_user and user_id and str(sess_user) != str(user_id):
        raise HTTPException(status_code=403, detail="Forbidden")
    
    # Process image
    if not image.content_type.startswith('image/'):
        raise HTTPException(status_code=400, detail="Invalid file type. Please upload an image.")
    
    try:
        image_bytes = await image.read()
        if not image_bytes:
            raise HTTPException(status_code=400, detail="Empty file provided")
        
        image_data = base64.b64encode(image_bytes).decode('utf-8')
        image_data = f"data:{image.content_type};base64,{image_data}"
        
        # Use messages controller to process prediction
        result = await messages_controller.send_query(
            session_id=session_id,
            text="",  # Empty text for pure prediction
            image_data=image_data
        )
        
        prediction = result.get("prediction", {})
        
        if prediction.get("has_prediction"):
            return {
                "session_id": session_id,
                "condition": prediction.get("class"),
                "confidence": prediction.get("confidence"),
                "message": "Prediction successful"
            }
        else:
            raise HTTPException(
                status_code=500, 
                detail=f"Prediction failed: {prediction.get('error', 'Unknown error')}"
            )
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in direct prediction: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error processing image: {str(e)}")


async def _handle_query(
    request: Request,
    session_id: str,
    text: Optional[str],
    image: Optional[UploadFile],
    language: Optional[str],
    body: Optional[Dict[str, Any]],
    offline_only: bool
):
    effective_offline = offline_only or bool(getattr(request.state, "offline", False))
    # Check if request is multipart/form-data or JSON
    content_type = request.headers.get("content-type", "")

    # Initialize variables
    query_text = ""
    image_data = None
    language_code = language

    # Handle multipart/form-data (file upload)
    if "multipart/form-data" in content_type:
        logger.debug("Processing form-data request")
        query_text = text or ""
        language_code = language_code or language

        if image:
            logger.debug(f"Image file received: {image.filename}, type: {image.content_type}")
            try:
                image_bytes = await image.read()
                if image_bytes:
                    image_data = base64.b64encode(image_bytes).decode('utf-8')
                    # Create data URL format
                    image_data = f"data:{image.content_type};base64,{image_data}"
                    logger.debug(f"Image data processed, length: {len(image_data)}")
                else:
                    logger.warning("Image file is empty")
            except Exception as e:
                logger.error(f"Error processing image: {e}", exc_info=True)
                raise HTTPException(status_code=400, detail=f"Error processing image: {str(e)}")

    # Handle JSON body
    else:
        logger.debug("Processing JSON request")
        if body is None:
            try:
                body = await request.json()
            except Exception:
                body = {}

        query_text = body.get("text") or body.get("message") or ""
        language_code = body.get("language") or language_code
        image_data = body.get("image")  # Base64 image data from JSON

        if image_data:
            logger.debug(f"Image data from JSON, length: {len(image_data)}")

    # Validate that we have at least text or image
    if not query_text and not image_data:
        logger.warning("No text or image provided")
        raise HTTPException(
            status_code=400,
            detail="Either 'text' or 'image' must be provided in the request"
        )

    logger.debug(f"Query text: {query_text[:100] if query_text else 'None'}")
    logger.debug(f"Image data present: {image_data is not None}")

    # Verify session exists (skip hard-fail for offline)
    session = None
    if effective_offline:
        session = {"_id": session_id, "user_id": None}
    else:
        try:
            session = await mongodb.find_session(session_id)
        except Exception as e:
            logger.warning(f"Mongo unavailable while validating session {session_id}: {e}")
            effective_offline = True
            session = {"_id": session_id, "user_id": None}
        if not session and not effective_offline:
            raise HTTPException(status_code=404, detail="Session not found")

    # Check authorization (skip when offline)
    if not effective_offline:
        user_id = getattr(request.state, "user_id", None)
        sess_user = session.get("user_id")
        if sess_user and user_id and str(sess_user) != str(user_id):
            raise HTTPException(status_code=403, detail="Forbidden")

    # Call the messages controller with both text and image data
    try:
        result = await messages_controller.send_query(
            session_id=session_id,
            text=query_text,
            image_data=image_data,
            language=language_code,
            offline_only=effective_offline
        )

        logger.debug(f"Message controller result received, prediction: {result.get('prediction')}")

        # Format the response
        response_data = {
            "session_id": session_id,
            "query": query_text,
            "reply": result.get("reply", ""),
            "has_image": image_data is not None,
        }

        # Include prediction results if available
        prediction = result.get("prediction")
        if prediction:
            response_data["prediction"] = prediction
            analysis = {
                "condition": prediction.get("class"),
                "confidence": prediction.get("confidence"),
                "confidence_label": "High"
                if (prediction.get("confidence") or 0) >= 0.8
                else "Moderate",
                "triage": prediction.get("triage"),
                "uncertainty": prediction.get("uncertainty"),
                "heatmap_url": prediction.get("heatmap_url"),
                "clinician_summary": prediction.get("clinician_summary"),
                "patient_summary": prediction.get("patient_summary"),
                "recommendations": prediction.get("recommendations") or [],
                "report_id": prediction.get("report_id"),
            }
            response_data["analysis"] = analysis

            # For backward compatibility, also include condition and confidence
            if prediction.get("has_prediction"):
                response_data["condition"] = prediction.get("class")
                response_data["confidence"] = prediction.get("confidence")
            else:
                response_data["condition"] = "Unknown"
                response_data["confidence"] = 0.0
                if prediction.get("error"):
                    response_data["error"] = prediction.get("error")

        # Include message IDs if available
        if result.get("user_message_id"):
            response_data["user_message_id"] = result.get("user_message_id")
        if result.get("assistant_message_id"):
            response_data["assistant_message_id"] = result.get("assistant_message_id")

        return response_data

    except Exception as e:
        logger.error(f"Error processing query: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Error processing query: {str(e)}"
        )
