from typing import List, Dict, Any
from datetime import datetime
import pytz
from app.db.mongodb import mongodb
from app.api.controllers import ollama_controller


class MessagesController:

    @staticmethod
    async def get_messages(session_id: str, limit: int = 50, skip: int = 0) -> List[Dict[str, Any]]:
        return await mongodb.find_messages_by_session(session_id, limit=limit, skip=skip)

    @staticmethod
    async def send_query(session_id: str, text: str) -> Dict[str, Any]:
        # persist user message
        now = datetime.now(pytz.UTC)
        try:
            from bson import ObjectId
            sess_obj = ObjectId(session_id)
        except Exception:
            sess_obj = session_id

        user_message = {
            "session_id": sess_obj,
            "role": "user",
            "content": text,
            "status": "pending",
            "created_at": now
        }

        user_msg_id = await mongodb.create_message(user_message)

        # Call LLM (sync) - use simple messages payload
        messages = [{"role": "user", "content": text}]
        assistant_text = await ollama_controller.handle_chat(messages)

        assistant_msg = {
            "session_id": sess_obj,
            "role": "assistant",
            "content": assistant_text,
            "status": "done",
            "created_at": datetime.now(pytz.UTC)
        }

        assistant_msg_id = await mongodb.create_message(assistant_msg)

        # Update user message status to done
        try:
            await mongodb.update_message(user_msg_id, {"status": "done"})
        except Exception:
            pass

        return {
            "user_message_id": user_msg_id,
            "assistant_message_id": assistant_msg_id,
            "reply": assistant_text
        }


messages_controller = MessagesController()
