from typing import List, Dict, Any
from datetime import datetime
import pytz
import base64
import tempfile
import os
from fastapi import HTTPException
from app.db.mongodb import mongodb
from app.core import globals                       # <-- import the module, not the value
from app.ml.predict import load_model, predict_ecg_with_probs, preprocess_image, CLASS_NAMES
from app.ml.explainability import (
    generate_gradcam_heatmap,
    overlay_heatmap_on_image,
    save_heatmap_image,
    calculate_uncertainty,
    triage_decision,
    build_summaries,
)
from app.core.config import settings
import cv2
import uuid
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
                model = ML_MODEL or load_model()
                prediction, confidence, probs = predict_ecg_with_probs(
                    temp_image_path, model
                )
                probabilities = {
                    CLASS_NAMES[i]: float(probs[i]) for i in range(len(CLASS_NAMES))
                }

                uncertainty = calculate_uncertainty(probs)
                triage = triage_decision(prediction, confidence, 0.7)
                summaries = build_summaries(prediction, confidence, triage, lang="en")
                recommendations = []
                if confidence < 0.7:
                    recommendations.append(
                        "Low confidence - consider repeating ECG or expert review."
                    )
                if prediction.lower() != "normal":
                    recommendations.append(
                        "Consult a cardiologist for clinical confirmation."
                    )
                recommendations.append("Explainability report generated.")

                # Explainability: Grad-CAM heatmap
                img_array = preprocess_image(temp_image_path)
                heatmap = generate_gradcam_heatmap(model, img_array)
                image_bgr = cv2.imread(temp_image_path)
                if image_bgr is None:
                    raise ValueError("Failed to read image for heatmap.")
                image_bgr = cv2.resize(image_bgr, settings.IMG_SIZE)
                overlay = overlay_heatmap_on_image(heatmap, image_bgr)

                server_root = os.path.abspath(
                    os.path.join(os.path.dirname(__file__), "..", "..", "..", "..")
                )
                report_dir = os.path.join(server_root, "public", "reports")
                heatmap_path = save_heatmap_image(overlay, report_dir, prefix="ecg_xai")
                heatmap_url = f"/static/reports/{os.path.basename(heatmap_path)}"

                return {
                    "class": prediction,
                    "confidence": float(confidence),
                    "probabilities": probabilities,
                    "uncertainty": uncertainty,
                    "triage": triage,
                    "recommendations": recommendations,
                    "heatmap_url": heatmap_url,
                    "clinician_summary": summaries["clinician_summary"],
                    "patient_summary": summaries["patient_summary"],
                    "report_id": uuid.uuid4().hex,
                    "has_prediction": True,
                }
            finally:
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
