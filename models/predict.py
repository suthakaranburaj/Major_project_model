import numpy as np
import tensorflow as tf
import cv2

# Configuration
MODEL_PATH = 'ecg_model.keras'
IMG_SIZE = (128, 128)
CLASS_NAMES = ['Myocardial Infarction', 'Abnormal Heartbeat', 'History of MI', 'Normal']

def load_model():
    return tf.keras.models.load_model(MODEL_PATH)

def preprocess_image(image_path):
    img = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
    img = cv2.resize(img, IMG_SIZE)
    img = img.astype('float32') / 255.0
    img = np.expand_dims(img, axis=-1)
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
    image_path = "path_to_your_test_image.png"
    condition, confidence = predict_ecg(image_path, model)
    print(f"Predicted Condition: {condition} | Confidence: {confidence:.2%}")