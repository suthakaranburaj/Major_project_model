from fastapi import APIRouter, Request, HTTPException, status, Body
from typing import Optional
from app.api.controllers.sessions_controller import sessions_controller
from app.api.controllers.messages_controller import messages_controller
from app.db.mongodb import mongodb
from bson import ObjectId

router = APIRouter(prefix="/api/v1/sessions", tags=["Sessions"]) 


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
        out.append({
            "_id": sid,
            "metadata": s.get("metadata", {}),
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
async def send_query(request: Request, session_id: str, body: dict = Body(...)):
    text = body.get("text")
    if not text:
        raise HTTPException(status_code=400, detail="Missing 'text' in body")

    # verify session exists
    session = await mongodb.find_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    user_id = getattr(request.state, "user_id", None)
    sess_user = session.get("user_id")
    if sess_user and user_id and str(sess_user) != str(user_id):
        raise HTTPException(status_code=403, detail="Forbidden")

    result = await messages_controller.send_query(session_id, text)
    return result
