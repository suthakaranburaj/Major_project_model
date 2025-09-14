import numpy as np
import tensorflow as tf
import cv2
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Configuration
MODEL_PATH = 'ecg_model.keras'
IMG_SIZE = (128, 128)
CLASS_NAMES = ['Myocardial Infarction', 'Abnormal Heartbeat', 'History of MI', 'Normal']

def load_model():
    return tf.keras.models.load_model(MODEL_PATH)

def preprocess_image(image_path):
    img = cv2.imread(image_path)  # Load as color (BGR)
    img = cv2.resize(img, IMG_SIZE)
    img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)  # Optional: Convert to RGB
    img = img.astype('float32') / 255.0
    img = np.expand_dims(img, axis=0)  # Add batch dimension
    return img


def predict_ecg(image_path, model):
    processed_img = preprocess_image(image_path)
    predictions = model.predict(processed_img)
    predicted_class = np.argmax(predictions[0])
    confidence = np.max(predictions[0])
    return CLASS_NAMES[predicted_class], float(confidence)

if __name__ == "__main__":
    # Example usage
    model = load_model()
    image_path = os.path.join(
        BASE_DIR,
        "ECG Images of Myocardial Infarction Patients (240x12=2880)",
        "MI(1).jpg"
    )
    
    print("image_path:", image_path)
    print("Exists?", os.path.exists(image_path))

    condition, confidence = predict_ecg(image_path, model)
    print(f"Predicted Condition: {condition} | Confidence: {confidence:.2%}")