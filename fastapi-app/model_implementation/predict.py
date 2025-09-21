# predict.py
import numpy as np
import tensorflow as tf
import cv2
import os

# Configuration
MODEL_PATH = 'ecg_model'
IMG_SIZE = (128, 128)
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
    try:
        # First try to load the SavedModel using TFSMLayer
        model = tf.keras.Sequential([
            tf.keras.layers.TFSMLayer(MODEL_PATH, call_endpoint='serving_default')
        ])
        return model
    except Exception as e:
        print(f"Error loading SavedModel with TFSMLayer: {e}")
        print("Trying to load weights with model architecture...")
        
        # If that fails, create model architecture and load weights
        model = create_model()
        try:
            model.load_weights('ecg_model_weights.weights.h5')
            return model
        except Exception as e2:
            print(f"Error loading weights: {e2}")
            raise Exception("Failed to load both SavedModel and weights")

def preprocess_image(image_path):
    img = cv2.imread(image_path)
    if img is None:
        raise ValueError(f"Could not read image from {image_path}")
        
    img = cv2.resize(img, IMG_SIZE)
    img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    img = img.astype('float32') / 255.0
    img = np.expand_dims(img, axis=0)
    return img

def predict_ecg(image_path, model):
    processed_img = preprocess_image(image_path)
    predictions = model.predict(processed_img)
    predicted_class = np.argmax(predictions[0])
    confidence = np.max(predictions[0])
    return CLASS_NAMES[predicted_class], float(confidence)

if __name__ == "__main__":
    model = load_model()
    
    # Use a more robust approach to find the image
    image_name = "20250812_562.jpg"
    image_path = os.path.join(os.path.dirname(__file__), image_name)
    
    # Alternative: search for the image in the current directory and subdirectories
    if not os.path.exists(image_path):
        # Search for the image file
        for root, dirs, files in os.walk('.'):
            if image_name in files:
                image_path = os.path.join(root, image_name)
                break
    
    if os.path.exists(image_path):
        condition, confidence = predict_ecg(image_path, model)
        print(f"Predicted Condition: {condition} | Confidence: {confidence:.2%}")
    else:
        print(f"Image not found: {image_name}")
        print("Please make sure the image file is in the same directory as this script or in a subdirectory.")