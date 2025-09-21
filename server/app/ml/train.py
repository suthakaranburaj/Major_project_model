import os
import numpy as np
import tensorflow as tf
from tensorflow.keras import layers, models
from tensorflow.keras.preprocessing.image import ImageDataGenerator
from sklearn.model_selection import train_test_split
import cv2 

# Configuration
IMG_SIZE = (128, 128)
BATCH_SIZE = 124
EPOCHS = 300
NUM_CLASSES = 4
CLASS_NAMES = ['Myocardial_Infarction', 'Abnormal_heartbeat', 'History_MI', 'Normal']

# Update this path to point to your actual data directory
DATA_PATH = os.path.join(os.path.dirname(__file__), 'models')

def load_and_preprocess_data():
    images = []
    labels = []
    
    class_folder_map = {
        'Myocardial_Infarction': 'ECG Images of Myocardial Infarction Patients (240x12=2880)',
        'Abnormal_heartbeat': 'ECG Images of Patient that have abnormal heartbeat (233x12=2796)',
        'History_MI': 'ECG Images of Patient that have History of MI (172x12=2064)',
        'Normal': 'Normal Person ECG Images (284x12=3408)'
    }
    
    for class_idx, (class_name, folder_name) in enumerate(class_folder_map.items()):
        class_path = os.path.join(DATA_PATH, folder_name)
        if not os.path.exists(class_path):
            print(f"Warning: Directory not found: {class_path}")
            continue
            
        for img_name in os.listdir(class_path):
            img_path = os.path.join(class_path, img_name)
            
            # Load and preprocess image
            img = cv2.imread(img_path)
            if img is None:
                continue
                
            img = cv2.resize(img, IMG_SIZE)
            img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            img = img.astype('float32') / 255.0
            
            images.append(img)
            labels.append(class_idx)
    
    return np.array(images), np.array(labels)

def create_model(input_shape, num_classes):
    model = models.Sequential([
        layers.Conv2D(32, (3, 3), activation='relu', input_shape=input_shape),
        layers.MaxPooling2D((2, 2)),
        layers.Conv2D(64, (3, 3), activation='relu'),
        layers.MaxPooling2D((2, 2)),
        layers.Conv2D(128, (3, 3), activation='relu'),
        layers.MaxPooling2D((2, 2)),
        layers.Flatten(),
        layers.Dense(256, activation='relu'),
        layers.Dropout(0.5),
        layers.Dense(num_classes, activation='softmax')
    ])
    
    model.compile(optimizer='adam',
                  loss='sparse_categorical_crossentropy',
                  metrics=['accuracy'])
    return model

def main():
    # Load dataset
    print("Loading and preprocessing images...")
    images, labels = load_and_preprocess_data()
    
    if len(images) == 0:
        print("No images found. Please check your data paths.")
        return
    
    # Split dataset
    X_train, X_test, y_train, y_test = train_test_split(
        images, labels, test_size=0.2, random_state=42
    )
    
    # Create model
    input_shape = (IMG_SIZE[0], IMG_SIZE[1], 3)
    model = create_model(input_shape, NUM_CLASSES)
    model.summary()
    
    # Data augmentation
    datagen = ImageDataGenerator(
        rotation_range=10,
        width_shift_range=0.1,
        height_shift_range=0.1,
        zoom_range=0.1
    )
    
    # Train model
    print("Training model...")
    history = model.fit(
        datagen.flow(X_train, y_train, batch_size=BATCH_SIZE),
        epochs=EPOCHS,
        validation_data=(X_test, y_test)
    )
    
    # Save model
    model_path = os.path.join(os.path.dirname(__file__), 'ecg_model.keras')
    model.save(model_path)
    print(f"Model saved as {model_path}")
    
    # Save weights
    weights_path = os.path.join(os.path.dirname(__file__), 'ecg_model_weights.weights.h5')
    model.save_weights(weights_path)
    print(f"Model weights saved as {weights_path}")
    
    # Evaluate
    test_loss, test_acc = model.evaluate(X_test, y_test, verbose=2)
    print(f"\nTest accuracy: {test_acc:.4f}")

if __name__ == "__main__":
    main()