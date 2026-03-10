import os
import uuid
import numpy as np
import cv2
import tensorflow as tf
from datetime import datetime


def _get_last_conv_layer_name(model: tf.keras.Model) -> str:
    for layer in reversed(model.layers):
        if isinstance(layer, tf.keras.layers.Conv2D):
            return layer.name
    raise ValueError("No Conv2D layer found in model.")


def generate_gradcam_heatmap(model: tf.keras.Model, img_array: np.ndarray) -> np.ndarray:
    layer_name = _get_last_conv_layer_name(model)
    grad_model = tf.keras.models.Model(
        [model.inputs], [model.get_layer(layer_name).output, model.output]
    )

    with tf.GradientTape() as tape:
        conv_outputs, predictions = grad_model(img_array)
        pred_index = tf.argmax(predictions[0])
        class_channel = predictions[:, pred_index]

    grads = tape.gradient(class_channel, conv_outputs)
    pooled_grads = tf.reduce_mean(grads, axis=(0, 1, 2))
    conv_outputs = conv_outputs[0]

    heatmap = tf.reduce_sum(conv_outputs * pooled_grads, axis=-1)
    heatmap = tf.maximum(heatmap, 0) / (tf.reduce_max(heatmap) + 1e-8)
    return heatmap.numpy()


def overlay_heatmap_on_image(
    heatmap: np.ndarray, image_bgr: np.ndarray, alpha: float = 0.45
) -> np.ndarray:
    heatmap_resized = cv2.resize(heatmap, (image_bgr.shape[1], image_bgr.shape[0]))
    heatmap_uint8 = np.uint8(255 * heatmap_resized)
    heatmap_color = cv2.applyColorMap(heatmap_uint8, cv2.COLORMAP_JET)
    overlay = cv2.addWeighted(heatmap_color, alpha, image_bgr, 1 - alpha, 0)
    return overlay


def save_heatmap_image(
    overlay_bgr: np.ndarray, output_dir: str, prefix: str = "ecg_xai"
) -> str:
    os.makedirs(output_dir, exist_ok=True)
    filename = f"{prefix}_{uuid.uuid4().hex}.png"
    path = os.path.join(output_dir, filename)
    cv2.imwrite(path, overlay_bgr)
    return path


def calculate_uncertainty(probabilities: list[float]) -> float:
    probs = np.array(probabilities, dtype=np.float32)
    probs = probs / (np.sum(probs) + 1e-8)
    entropy = -np.sum(probs * np.log(probs + 1e-8))
    max_entropy = np.log(len(probs))
    return float(entropy / (max_entropy + 1e-8))


def triage_decision(prediction: str, confidence: float, threshold: float) -> dict:
    prediction_lower = prediction.lower()
    if confidence < threshold:
        return {
            "level": "AMBER",
            "severity": "Moderate",
            "message": "Uncertain prediction. Consider expert review or repeat ECG.",
        }
    if prediction_lower != "normal":
        return {
            "level": "RED",
            "severity": "High",
            "message": "Potential abnormality detected. Prioritize clinical review.",
        }
    return {
        "level": "GREEN",
        "severity": "Low",
        "message": "No abnormality detected with high confidence.",
    }


def _translate_label(label: str, lang: str) -> str:
    translations = {
        "hi": {
            "Normal": "सामान्य",
            "Myocardial Infarction": "हृदयाघात",
            "Abnormal Heartbeat": "असामान्य हृदयगति",
            "History of MI": "हृदयाघात का इतिहास",
            "High confidence": "उच्च भरोसा",
            "Moderate confidence": "मध्यम भरोसा",
            "Uncertain prediction. Consider expert review or repeat ECG.": "अनिश्चित परिणाम। कृपया विशेषज्ञ से सलाह लें या ECG दोहराएं।",
            "Potential abnormality detected. Prioritize clinical review.": "संभावित असामान्यता पाई गई। तुरंत चिकित्सकीय परामर्श लें।",
            "No abnormality detected with high confidence.": "उच्च भरोसे के साथ कोई असामान्यता नहीं मिली।",
        },
        "ta": {
            "Normal": "இயல்பு",
            "Myocardial Infarction": "இதய தசை சேதம்",
            "Abnormal Heartbeat": "அசாதாரண இதயத் துடிப்பு",
            "History of MI": "இதயஅடைத்த வரலாறு",
            "High confidence": "உயர் நம்பிக்கை",
            "Moderate confidence": "மிதமான நம்பிக்கை",
            "Uncertain prediction. Consider expert review or repeat ECG.": "முடிவு தெளிவற்றது. மருத்துவர் ஆலோசனை அல்லது ECG மீண்டும் செய்யவும்.",
            "Potential abnormality detected. Prioritize clinical review.": "சாதாரணமற்ற அறிகுறி உள்ளது. உடனடி மருத்துவ ஆலோசனை பெறவும்.",
            "No abnormality detected with high confidence.": "உயர் நம்பிக்கையுடன் எந்த அசாதாரணமும் இல்லை.",
        },
    }
    return translations.get(lang, {}).get(label, label)


def build_summaries(
    prediction: str, confidence: float, triage: dict, lang: str = "en"
) -> dict:
    confidence_text = "High confidence" if confidence >= 0.8 else "Moderate confidence"
    prediction_local = _translate_label(prediction, lang)
    confidence_local = _translate_label(confidence_text, lang)

    clinician_summary = (
        f"Model suggests {prediction} with {confidence:.2f} confidence. "
        f"Triage: {triage['level']} ({triage['severity']}). {triage['message']}"
    )

    if lang == "en":
        patient_summary = (
            f"Result: {prediction} ({confidence_text}). "
            f"Next step: {triage['message']}"
        )
    elif lang in ("hi", "ta"):
        triage_message_local = _translate_label(triage["message"], lang)
        patient_summary = (
            f"परिणाम: {prediction_local} ({confidence_local}). "
            f"अगला कदम: {triage_message_local}"
            if lang == "hi"
            else f"முடிவு: {prediction_local} ({confidence_local}). "
            f"அடுத்து: {triage_message_local}"
        )
    else:
        patient_summary = (
            f"Result: {prediction} ({confidence_text}). "
            f"Next step: {triage['message']}"
        )

    return {
        "clinician_summary": clinician_summary,
        "patient_summary": patient_summary,
        "lang": lang,
    }
