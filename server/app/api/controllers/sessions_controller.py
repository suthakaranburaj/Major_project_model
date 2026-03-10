from typing import Optional, Dict, Any, List
from datetime import datetime
import pytz
from app.db.mongodb import mongodb
from app.core.config import settings


class SessionsController:

    @staticmethod
    async def create_session(user_id: Optional[str], metadata: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        now = datetime.now(pytz.UTC)
        metadata = metadata or {}
        if not metadata.get("title"):
            metadata["title"] = "New Chat"
        session_doc = {
            "user_id": mongodb.get_database().client.codec_options.document_class.get('ObjectId') if False else (None),
            "metadata": metadata,
            "created_at": now,
            "last_active": now
        }
        # store user_id as ObjectId if provided
        if user_id:
            try:
                from bson import ObjectId
                session_doc["user_id"] = ObjectId(user_id)
            except Exception:
                session_doc["user_id"] = user_id

        session_id = await mongodb.create_session(session_doc)
        return {
            "session_id": session_id,
            "created_at": now.isoformat(),
            "metadata": session_doc["metadata"],
            "title": session_doc["metadata"].get("title", "New Chat"),
        }

    @staticmethod
    async def list_sessions_for_user(user_id: str, limit: int = 50, skip: int = 0) -> List[Dict[str, Any]]:
        return await mongodb.find_sessions_by_user(user_id, limit=limit, skip=skip)


sessions_controller = SessionsController()
