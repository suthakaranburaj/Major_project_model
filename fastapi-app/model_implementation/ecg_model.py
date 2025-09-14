import os
import numpy as np
import tensorflow as tf
from tensorflow.keras import layers, models
from PIL import Image
from tensorflow.keras.preprocessing.image import ImageDataGenerator
import cv2
import shutil
import tempfile

# Configuration
IMG_SIZE = (128, 128)
BATCH_SIZE = 32
EPOCHS = 20
NUM_CLASSES = 4
CLASS_NAMES = ['Myocardial_Infarction', 'Abnormal_heartbeat', 'History_MI', 'Normal']

def create_data_generators():
    dataset_dir = "models"  # adjust if needed

    # Map descriptive folder names to class names
    class_folder_map = {
        'Myocardial_Infarction': 'ECG Images of Myocardial Infarction Patients (240x12=2880)',
        'Abnormal_heartbeat': 'ECG Images of Patient that have abnormal heartbeat (233x12=2796)',
        'History_MI': 'ECG Images of Patient that have History of MI (172x12=2064)',
        'Normal': 'Normal Person ECG Images (284x12=3408)'
    }

    # Create a temp folder with subfolders named after CLASS_NAMES
    tmp_dir = tempfile.mkdtemp()
    for cname, fname in class_folder_map.items():
        shutil.copytree(os.path.join(dataset_dir, fname),
                        os.path.join(tmp_dir, cname))

    train_datagen = ImageDataGenerator(
        rescale=1./255,
        rotation_range=10,
        width_shift_range=0.1,
        height_shift_range=0.1,
        zoom_range=0.1,
        validation_split=0.2
    )

    train_generator = train_datagen.flow_from_directory(
        tmp_dir,
        target_size=IMG_SIZE,
        batch_size=BATCH_SIZE,
        class_mode='categorical',
        subset='training'
    )

    val_generator = train_datagen.flow_from_directory(
        tmp_dir,
        target_size=IMG_SIZE,
        batch_size=BATCH_SIZE,
        class_mode='categorical',
        subset='validation'
    )

    return train_generator, val_generator

def create_model(input_shape, num_classes):
    """Create CNN model architecture"""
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
                  loss='categorical_crossentropy',
                  metrics=['accuracy'])
    return model

def train_model():
    """Main training function"""
    # Create data generators
    train_gen, val_gen = create_data_generators()
    
    # Create model
    input_shape = (IMG_SIZE[0], IMG_SIZE[1], 3)  # RGB images
    model = create_model(input_shape, NUM_CLASSES)
    
    # Train model
    history = model.fit(
        train_gen,
        epochs=EPOCHS,
        validation_data=val_gen,
        steps_per_epoch=train_gen.samples // BATCH_SIZE,
        validation_steps=val_gen.samples // BATCH_SIZE
    )
    
    # Save model
    model.save('ecg_model.keras')    
    print(f"Model saved as ecg_model.keras")
    
    # Evaluate
    val_loss, val_acc = model.evaluate(val_gen)
    print(f"\nValidation accuracy: {val_acc:.4f}")
    
    return model

if __name__ == "__main__":
    train_model()
