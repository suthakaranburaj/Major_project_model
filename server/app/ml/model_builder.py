import tensorflow as tf
import numpy as np
from tensorflow.keras import layers, models, regularizers
from typing import Dict, Any, Tuple, Optional
import pickle
import json

class ECGFederatedModel:
    """ECG classification model for federated learning"""
    
    @staticmethod
    def build_base_model(input_shape: Tuple[int, int, int] = (128, 128, 3), 
                        num_classes: int = 5) -> tf.keras.Model:
        """Build the base CNN model for ECG classification"""
        
        inputs = tf.keras.Input(shape=input_shape)
        
        # Preprocessing
        x = layers.Rescaling(1./255)(inputs)
        
        # Conv Block 1
        x = layers.Conv2D(32, (3, 3), activation='relu', padding='same')(x)
        x = layers.BatchNormalization()(x)
        x = layers.MaxPooling2D((2, 2))(x)
        x = layers.Dropout(0.2)(x)
        
        # Conv Block 2
        x = layers.Conv2D(64, (3, 3), activation='relu', padding='same')(x)
        x = layers.BatchNormalization()(x)
        x = layers.MaxPooling2D((2, 2))(x)
        x = layers.Dropout(0.2)(x)
        
        # Conv Block 3
        x = layers.Conv2D(128, (3, 3), activation='relu', padding='same')(x)
        x = layers.BatchNormalization()(x)
        x = layers.MaxPooling2D((2, 2))(x)
        x = layers.Dropout(0.3)(x)
        
        # Global pooling
        x = layers.GlobalAveragePooling2D()(x)
        
        # Dense layers
        x = layers.Dense(256, activation='relu', 
                        kernel_regularizer=regularizers.l2(0.001))(x)
        x = layers.BatchNormalization()(x)
        x = layers.Dropout(0.5)(x)
        
        x = layers.Dense(128, activation='relu',
                        kernel_regularizer=regularizers.l2(0.001))(x)
        x = layers.BatchNormalization()(x)
        x = layers.Dropout(0.5)(x)
        
        # Output layer
        outputs = layers.Dense(num_classes, activation='softmax')(x)
        
        model = tf.keras.Model(inputs=inputs, outputs=outputs)
        
        model.compile(
            optimizer=tf.keras.optimizers.Adam(learning_rate=0.001),
            loss='categorical_crossentropy',
            metrics=['accuracy', 
                    tf.keras.metrics.Precision(name='precision'),
                    tf.keras.metrics.Recall(name='recall'),
                    tf.keras.metrics.AUC(name='auc')]
        )
        
        return model
    
    @staticmethod
    def get_class_names() -> Dict[int, str]:
        """Get ECG arrhythmia class names"""
        return {
            0: "Normal",
            1: "Atrial Fibrillation",
            2: "Ventricular Tachycardia",
            3: "Sinus Bradycardia",
            4: "Sinus Tachycardia"
        }
    
    @staticmethod
    def preprocess_image(image_path: str, target_size: Tuple[int, int] = (128, 128)) -> np.ndarray:
        """Preprocess ECG image for model input"""
        import cv2
        from PIL import Image
        
        # Read and preprocess image
        img = cv2.imread(image_path)
        if img is None:
            raise ValueError(f"Could not read image: {image_path}")
        
        # Convert to RGB if needed
        if len(img.shape) == 2:
            img = cv2.cvtColor(img, cv2.COLOR_GRAY2RGB)
        elif img.shape[2] == 4:
            img = cv2.cvtColor(img, cv2.COLOR_BGRA2RGB)
        else:
            img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        
        # Resize
        img = cv2.resize(img, target_size)
        
        # Normalize
        img = img.astype(np.float32) / 255.0
        
        # Add batch dimension
        img = np.expand_dims(img, axis=0)
        
        return img
    
    @staticmethod
    def weights_to_dict(weights: list) -> Dict[str, Any]:
        """Convert model weights to serializable dict"""
        weights_dict = {}
        for i, weight in enumerate(weights):
            weights_dict[f'layer_{i}'] = weight.tolist()
        return weights_dict
    
    @staticmethod
    def dict_to_weights(weights_dict: Dict[str, Any]) -> list:
        """Convert dict back to model weights"""
        weights = []
        for i in range(len(weights_dict)):
            layer_key = f'layer_{i}'
            if layer_key in weights_dict:
                weights.append(np.array(weights_dict[layer_key]))
        return weights
    
    @staticmethod
    def create_personalized_model(base_model: tf.keras.Model, 
                                 user_data: np.ndarray) -> tf.keras.Model:
        """Create personalized model with transfer learning"""
        # Freeze early layers
        for layer in base_model.layers[:-4]:  # Freeze all but last 4 layers
            layer.trainable = False
        
        # Compile with lower learning rate
        base_model.compile(
            optimizer=tf.keras.optimizers.Adam(learning_rate=0.0001),
            loss='categorical_crossentropy',
            metrics=['accuracy']
        )
        
        return base_model