from typing import List, Dict, Any
from datetime import datetime
import pytz
import base64
import tempfile
import os
from fastapi import HTTPException
from app.db.mongodb import mongodb
from app.core import globals                       # <-- import the module, not the value
from app.api.controllers.predict_controller import predict
from app.ml.predict import load_model
import logging

logger = logging.getLogger(__name__)

# Load the ECG ML model once when the module is imported
try:
    ML_MODEL = load_model()
    logger.info("ML model loaded successfully")
except Exception as e:
    logger.error(f"Failed to load ML model: {e}")
    ML_MODEL = None


class MessagesController:

    @staticmethod
    async def get_messages(session_id: str, limit: int = 50, skip: int = 0) -> List[Dict[str, Any]]:
        return await mongodb.find_messages_by_session(session_id, limit=limit, skip=skip)

    @staticmethod
    async def process_image_prediction(image_data: str) -> Dict[str, Any]:
        """Process image data and get prediction using predict_controller"""
        try:
            # Decode base64 image data
            if ',' in image_data:
                # Handle data URL format (data:image/png;base64,...)
                image_data = image_data.split(',')[1]
            
            image_bytes = base64.b64decode(image_data)
            
            # Create a temporary file
            with tempfile.NamedTemporaryFile(delete=False, suffix='.png') as tmp_file:
                tmp_file.write(image_bytes)
                temp_image_path = tmp_file.name
            
            try:
                # Use the predict_controller's logic
                if ML_MODEL:
                    from app.ml.predict import predict_ecg
                    predicted_class, confidence = predict_ecg(temp_image_path, ML_MODEL)
                    return {
                        "class": predicted_class,
                        "confidence": float(confidence),
                        "has_prediction": True
                    }
                else:
                    # Fallback to predict controller
                    from app.ml.predict import load_model, predict_ecg
                    model = load_model()
                    predicted_class, confidence = predict_ecg(temp_image_path, model)
                    return {
                        "class": predicted_class,
                        "confidence": float(confidence),
                        "has_prediction": True
                    }
            finally:
                # Clean up temp file
                os.unlink(temp_image_path)
                
        except Exception as e:
            logger.error(f"Error processing image prediction: {e}")
            return {
                "error": str(e),
                "has_prediction": False
            }

    @staticmethod
    async def send_query(session_id: str, text: str = "", image_data: str = None) -> Dict[str, Any]:
        """Send a query with optional image data for prediction"""
        # persist user message
        now = datetime.now(pytz.UTC)
        try:
            from bson import ObjectId
            sess_obj = ObjectId(session_id)
        except Exception:
            sess_obj = session_id

        # Initialize content
        content = text if text else ""
        
        # If image is provided, process it for prediction
        prediction_result = None
        if image_data:
            try:
                prediction_result = await MessagesController.process_image_prediction(image_data)
                
                if prediction_result.get("has_prediction"):
                    predicted_class = prediction_result["class"]
                    confidence = prediction_result["confidence"]
                    
                    # Format prediction info for the message
                    if text:
                        content = f"[ECG Analysis: {predicted_class} ({confidence:.2%} confidence)]\n\n{text}"
                    else:
                        content = f"[ECG Image Analysis: {predicted_class} ({confidence:.2%} confidence)]"
                else:
                    error_msg = prediction_result.get("error", "Unknown error")
                    content = f"[ECG Image Analysis Failed: {error_msg}]\n\n{text}" if text else f"[ECG Image Analysis Failed: {error_msg}]"
                    
            except Exception as e:
                logger.error(f"Error in image processing: {e}")
                prediction_result = {
                    "error": str(e),
                    "has_prediction": False
                }
                content = f"[ECG Image Analysis Error: {str(e)}]\n\n{text}" if text else f"[ECG Image Analysis Error: {str(e)}]"

        # Create user message
        user_message = {
            "session_id": sess_obj,
            "role": "user",
            "content": content,
            "status": "pending",
            "created_at": now,
            "has_image": image_data is not None,
            "prediction": prediction_result
        }

        user_msg_id = await mongodb.create_message(user_message)

        # ---------- Generate assistant reply using local Mistral LLM ----------
        assistant_text = ""
        if content.strip():   # only call LLM if there is content
            # Access the current llm_model from the global module
            llm = globals.llm_model
            if llm is not None:
                try:
                    # Format prompt for Mistral Instruct
                    prompt = (
                        "<s>[INST] You are a helpful medical assistant. "
                        "Answer the following question accurately and concisely. "
                        "If you are unsure, say you don't know.\n\n"
                        f"Question: {content} [/INST]"
                    )

                    response = llm(
                        prompt,
                        max_tokens=512,
                        temperature=0.3,
                        stop=["</s>", "[INST]"],
                        echo=False,
                    )
                    assistant_text = response["choices"][0]["text"].strip()
                    logger.debug(f"LLM reply: {assistant_text[:100]}...")
                except Exception as e:
                    logger.error(f"Error generating LLM response: {e}", exc_info=True)
                    assistant_text = "I'm sorry, I encountered an error while processing your request."
            else:
                assistant_text = "The medical assistant model is currently unavailable."
        # ----------------------------------------------------------------------

        # Create assistant message
        assistant_msg = {
            "session_id": sess_obj,
            "role": "assistant",
            "content": assistant_text,
            "status": "done",
            "created_at": datetime.now(pytz.UTC),
            "prediction": prediction_result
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
            "reply": assistant_text,
            "prediction": prediction_result
        }


messages_controller = MessagesController()