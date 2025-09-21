# ecg_model.py
import os
import numpy as np
import tensorflow as tf
from tensorflow.keras import layers, models
from tensorflow.keras.preprocessing.image import ImageDataGenerator
import cv2
import shutil
import tempfile
import math

# Configuration
IMG_SIZE = (128, 128)
BATCH_SIZE = 32
EPOCHS = 20
NUM_CLASSES = 4
CLASS_NAMES = ['Myocardial_Infarction', 'Abnormal_heartbeat', 'History_MI', 'Normal']

def create_data_generators():
    dataset_dir = os.path.join(os.path.dirname(__file__), '..', 'model_implementation', 'models')
    
    class_folder_map = {
        'Myocardial_Infarction': 'ECG Images of Myocardial Infarction Patients (240x12=2880)',
        'Abnormal_heartbeat': 'ECG Images of Patient that have abnormal heartbeat (233x12=2796)',
        'History_MI': 'ECG Images of Patient that have History of MI (172x12=2064)',
        'Normal': 'Normal Person ECG Images (284x12=3408)'
    }

    tmp_dir = tempfile.mkdtemp()
    print(f"Creating temporary directory at: {tmp_dir}")
    
    for cname, fname in class_folder_map.items():
        source_dir = os.path.join(dataset_dir, fname)
        target_dir = os.path.join(tmp_dir, cname)
        
        if os.path.exists(source_dir):
            print(f"Copying {source_dir} to {target_dir}")
            shutil.copytree(source_dir, target_dir)
        else:
            print(f"Warning: Directory not found: {source_dir}")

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
        subset='training',
        shuffle=True
    )

    val_generator = train_datagen.flow_from_directory(
        tmp_dir,
        target_size=IMG_SIZE,
        batch_size=BATCH_SIZE,
        class_mode='categorical',
        subset='validation',
        shuffle=False
    )

    return train_generator, val_generator, tmp_dir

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
                  loss='categorical_crossentropy',
                  metrics=['accuracy'])
    return model

def train_model():
    train_gen, val_gen, tmp_dir = create_data_generators()
    
    input_shape = (IMG_SIZE[0], IMG_SIZE[1], 3)
    model = create_model(input_shape, NUM_CLASSES)
    
    model.summary()
    
    print("Starting training...")
    
    # Calculate steps per epoch and validation steps
    steps_per_epoch = math.ceil(train_gen.samples / BATCH_SIZE)
    validation_steps = math.ceil(val_gen.samples / BATCH_SIZE)
    
    # Create a callback to save the best model
    checkpoint_callback = tf.keras.callbacks.ModelCheckpoint(
        'best_model.keras',
        monitor='val_accuracy',
        save_best_only=True,
        mode='max'
    )
    
    history = model.fit(
        train_gen,
        epochs=EPOCHS,
        validation_data=val_gen,
        steps_per_epoch=steps_per_epoch,
        validation_steps=validation_steps,
        callbacks=[checkpoint_callback]
    )
    
    # Evaluate before cleaning up
    val_loss, val_acc = model.evaluate(val_gen, steps=validation_steps)
    print(f"\nValidation accuracy: {val_acc:.4f}")
    
    # Save model with proper extension
    model.save('ecg_model.keras')
    print("Model saved as ecg_model.keras")
    
    # Also save weights separately for compatibility
    model.save_weights('ecg_model_weights.weights.h5')
    print("Model weights saved as ecg_model_weights.weights.h5")
    
    try:
        shutil.rmtree(tmp_dir)
        print(f"Cleaned up temporary directory: {tmp_dir}")
    except Exception as e:
        print(f"Error cleaning up temporary directory: {e}")
    
    return model

if __name__ == "__main__":
    train_model()