#app/ml/predict.py
import numpy as np
import tensorflow as tf
import cv2
import os
import logging
from app.core.config import settings

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

CLASS_NAMES = ['Myocardial Infarction', 'Abnormal Heartbeat', 'History of MI', 'Normal']

def create_model():
    """Recreate the model architecture"""
    model = tf.keras.Sequential([
        tf.keras.layers.Conv2D(32, (3, 3), activation='relu', input_shape=(128, 128, 3)),
        tf.keras.layers.MaxPooling2D((2, 2)),
        tf.keras.layers.Conv2D(64, (3, 3), activation='relu'),
        tf.keras.layers.MaxPooling2D((2, 2)),
        tf.keras.layers.Conv2D(128, (3, 3), activation='relu'),
        tf.keras.layers.MaxPooling2D((2, 2)),
        tf.keras.layers.Flatten(),
        tf.keras.layers.Dense(256, activation='relu'),
        tf.keras.layers.Dropout(0.5),
        tf.keras.layers.Dense(4, activation='softmax')
    ])
    
    model.compile(optimizer='adam',
                  loss='categorical_crossentropy',
                  metrics=['accuracy'])
    return model

def load_model():
    model_path = os.path.join(os.path.dirname(__file__), 'ecg_model.keras')
    weights_path = os.path.join(os.path.dirname(__file__), 'ecg_model_weights.weights.h5')
    
    logger.info(f"Looking for model at: {model_path}")
    logger.info(f"Looking for weights at: {weights_path}")
    
    # First try to load the .keras model
    if os.path.exists(model_path):
        try:
            model = tf.keras.models.load_model(model_path)
            logger.info("Loaded .keras model successfully")
            return model
        except Exception as e:
            logger.error(f"Error loading .keras model: {e}")
    
    # Then try to load weights with model architecture
    if os.path.exists(weights_path):
        try:
            model = create_model()
            model.load_weights(weights_path)
            logger.info("Loaded model weights successfully")
            return model
        except Exception as e:
            logger.error(f"Error loading weights: {e}")
    
    # If both fail, try to load from the configured path
    try:
        if os.path.exists(settings.MODEL_PATH):
            model = tf.keras.models.load_model(settings.MODEL_PATH)
            logger.info("Loaded model from configured path successfully")
            return model
    except Exception as e:
        logger.error(f"Error loading model from configured path: {e}")
    
    raise Exception("Failed to load model from any available source")

def preprocess_image(image_path):
    logger.info(f"Preprocessing image: {image_path}")
    img = cv2.imread(image_path)
    if img is None:
        logger.error(f"Could not read image from {image_path}")
        raise ValueError(f"Could not read image from {image_path}")
        
    logger.info(f"Original image shape: {img.shape}")
    img = cv2.resize(img, settings.IMG_SIZE)
    img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    img = img.astype('float32') / 255.0
    img = np.expand_dims(img, axis=0)
    logger.info(f"Processed image shape: {img.shape}")
    return img

def predict_ecg(image_path, model):
    processed_img = preprocess_image(image_path)
    logger.info("Making prediction...")
    predictions = model.predict(processed_img)
    predicted_class = np.argmax(predictions[0])
    confidence = np.max(predictions[0])
    logger.info(f"Prediction results: {predictions[0]}")
    logger.info(f"Predicted class: {predicted_class}, confidence: {confidence}")
    return CLASS_NAMES[predicted_class], float(confidence)

def predict_ecg_with_probs(image_path, model):
    """Return prediction, confidence, and full probability distribution."""
    processed_img = preprocess_image(image_path)
    logger.info("Making prediction with probabilities...")
    predictions = model.predict(processed_img)
    probs = predictions[0].astype(float)
    predicted_class = int(np.argmax(probs))
    confidence = float(np.max(probs))
    logger.info(f"Prediction results: {probs}")
    logger.info(f"Predicted class: {predicted_class}, confidence: {confidence}")
    return CLASS_NAMES[predicted_class], confidence, probs.tolist()
