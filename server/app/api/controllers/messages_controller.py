from typing import List, Dict, Any, Optional
from datetime import datetime
import pytz
import base64
import tempfile
import os
from fastapi import HTTPException
from app.db.mongodb import mongodb
from app.core import globals                       # <-- import the module, not the value
from app.ml.predict import load_model, predict_ecg_with_probs, preprocess_image, CLASS_NAMES, is_probably_ecg_image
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
import httpx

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
                is_ecg, meta = is_probably_ecg_image(temp_image_path)
                if not is_ecg:
                    logger.info(f"Rejected non-ECG image upload: {meta}")
                    return {
                        "error": "Image does not appear to be a valid ECG. Please upload a clear ECG image.",
                        "has_prediction": False,
                        "validation": meta,
                    }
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
    async def send_query(session_id: str, text: str = "", image_data: str = None, language: Optional[str] = None, offline_only: bool = False) -> Dict[str, Any]:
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

        user_msg_id = None
        if not offline_only:
            try:
                user_msg_id = await mongodb.create_message(user_message)
            except Exception as e:
                logger.warning(f"Failed to persist user message (DB unavailable): {e}")

        # ---------- Generate assistant reply using local Mistral LLM ----------
        assistant_text = ""
        assistant_source = "local"
        gemini_sources = []
        language_code = (language or "en").lower()
        language_names = {
            "en": "English",
            "hi": "Hindi",
            "mr": "Marathi",
            "ta": "Tamil",
            "bn": "Bengali",
            "ur": "Urdu",
            "gu": "Gujarati",
            "te": "Telugu",
        }
        language_name = language_names.get(language_code, "English")
        offline_fallback = {
            "en": "Detailed web explanation is unavailable offline. Please connect to the internet.",
            "hi": "विस्तृत वेब विवरण ऑफ़लाइन उपलब्ध नहीं है। कृपया इंटरनेट से कनेक्ट करें।",
            "mr": "सविस्तर वेब स्पष्टीकरण ऑफलाइन उपलब्ध नाही. कृपया इंटरनेटला कनेक्ट करा.",
            "ta": "விரிவான இணைய விளக்கம் ஆஃப்லைனில் கிடைக்காது. தயவுசெய்து இணையத்தை இணைக்கவும்.",
            "bn": "বিস্তারিত ওয়েব ব্যাখ্যা অফলাইনে পাওয়া যায় না। অনুগ্রহ করে ইন্টারনেটে সংযুক্ত করুন।",
            "ur": "تفصیلی ویب وضاحت آف لائن دستیاب نہیں ہے۔ براہ کرم انٹرنیٹ سے جڑیں۔",
            "gu": "વિસ્તૃત વેબ વ્યાખ્યા ઓફલાઇન ઉપલબ્ધ નથી. કૃપા કરીને ઇન્ટરનેટ સાથે જોડાઓ.",
            "te": "వివరణాత్మక వెబ్ వివరణ ఆఫ్‌లైన్‌లో అందుబాటులో లేదు. దయచేసి ఇంటర్నెట్‌కు కనెక్ట్ చేయండి.",
        }
        if content.strip():   # only call LLM if there is content
            # Access the current llm_model from the global module
            llm = globals.llm_model
            if llm is not None:
                try:
                    # Format prompt for Mistral Instruct
                    prompt = (
                        "<s>[INST] You are a helpful medical assistant. "
                        "Answer the following question accurately and concisely. "
                        f"Respond in {language_name} ({language_code}). "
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

        # ---------- Enrich with Gemini + web search ----------
        if content.strip() and not offline_only:
            try:
                system_prompt = (
                    "You are a medical assistant. The draft answer below was generated "
                    "by a local offline model. Provide a more detailed explanation with web search. "
                    f"Respond in {language_name} ({language_code})."
                )
                gemini_payload = {
                    "prompt": (
                        f"User question:\n{content}\n\n"
                        f"Local model draft:\n{assistant_text}\n\n"
                        "Please provide a detailed, accurate explanation with web search."
                    ),
                    "options": {
                        "includeSearch": True,
                        "systemPrompt": system_prompt
                    }
                }
                async with httpx.AsyncClient(timeout=60) as client:
                    resp = await client.post(settings.GEMINI_SERVICE_URL, json=gemini_payload)
                    resp.raise_for_status()
                    data = resp.json()
                    gemini_text = data.get("content") or data.get("text") or ""
                    if gemini_text:
                        assistant_text = gemini_text
                        assistant_source = "gemini"
                        gemini_sources = data.get("sources") or []
            except Exception as e:
                logger.error(f"Gemini enrichment failed: {e}")
                if language_code != "en":
                    assistant_text = offline_fallback.get(language_code, offline_fallback["en"])
                    assistant_source = "offline_fallback"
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

        assistant_msg_id = None
        if not offline_only:
            try:
                assistant_msg_id = await mongodb.create_message(assistant_msg)
            except Exception as e:
                logger.warning(f"Failed to persist assistant message (DB unavailable): {e}")

        # Update user message status to done
        if user_msg_id and not offline_only:
            try:
                await mongodb.update_message(user_msg_id, {"status": "done"})
            except Exception:
                pass

        return {
            "user_message_id": user_msg_id,
            "assistant_message_id": assistant_msg_id,
            "reply": assistant_text,
            "prediction": prediction_result,
            "assistant_source": assistant_source,
            "gemini_sources": gemini_sources
        }


messages_controller = MessagesController()
