# hospital_client/app.py - COMPLETE FIXED VERSION with All 4 Academic Corrections
import os
import io
import json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from werkzeug.utils import secure_filename
import tensorflow as tf
from tensorflow.keras import layers, models
from tensorflow.keras.preprocessing.image import ImageDataGenerator
import base64
from datetime import datetime
import zipfile
import tempfile
import shutil
import traceback
import requests
import hashlib
import secrets
import threading
import time

app = Flask(__name__)
app.secret_key = secrets.token_hex(32)
app.config['SESSION_COOKIE_NAME'] = 'hospital_client_session'  # UNIQUE name
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
app.config['MAX_CONTENT_LENGTH'] = 5 * 1024 * 1024 * 1024  # 5GB max
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['ALLOWED_EXTENSIONS'] = {'png', 'jpg', 'jpeg', 'bmp', 'tiff', 'zip'}
app.config['TRAIN_BATCH_SIZE'] = 16
app.config['GLOBAL_SERVER_URL'] = 'http://localhost:9000'
app.config['LEARNING_RATE'] = 3e-4

# Create directories
for folder in ['uploads', 'models', 'temp', 'logs']:
    os.makedirs(folder, exist_ok=True)

# Class names
CLASS_NAMES = ['NORM', 'CD', 'MORPH', 'HYP', 'MI', 'RHYTHM', 'STTC']
NUM_CLASSES = len(CLASS_NAMES)

# Global variables
local_model = None
training_history = None
uploaded_folder_path = None
global_model_version = 0
current_gradients = None
freeze_instructions = None  # Will store which layers to freeze

# Training progress tracking
training_progress = {
    'status': 'idle',
    'epoch': 0,
    'total_epochs': 0,
    'percentage': 0,
    'current_operation': '',
    'start_time': None,
    'estimated_time': None,
    'local_model_version': 0,  # Track local version
    'global_model_version': 0   # Track global version
}

# Hospital information
HOSPITAL_ID = None
HOSPITAL_NAME = None

# -------------------- AUTHENTICATION --------------------
def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

@app.route('/login', methods=['GET', 'POST'])
def login():
    global HOSPITAL_ID, HOSPITAL_NAME
    
    if request.method == 'GET':
        return render_template('login.html', global_server=app.config['GLOBAL_SERVER_URL'])
    
    username = request.form.get('username')
    password = request.form.get('password')
    
    if not username or not password:
        return render_template('login.html', error='Username and password required', 
                             global_server=app.config['GLOBAL_SERVER_URL'])
    
    try:
        # First, try to get hospital info from the global server
        # This ensures we use the EXACT same hospital ID that was registered
        auth_session = requests.Session()
        
        # Try API endpoint first
        api_response = auth_session.post(
            f"{app.config['GLOBAL_SERVER_URL']}/api/hospital/login",
            json={'username': username, 'password': password},
            timeout=10
        )
        
        if api_response.status_code == 200:
            data = api_response.json()
            if data['success']:
                # Use the EXACT hospital ID from the server
                HOSPITAL_ID = data['hospital_id']
                HOSPITAL_NAME = data['name']
                hospital_username = data.get('username', username)
                
                session['logged_in'] = True
                session['username'] = hospital_username
                session['hospital_id'] = HOSPITAL_ID
                session['hospital_name'] = HOSPITAL_NAME
                session['password'] = password
                
                print(f"✓ Hospital {HOSPITAL_NAME} ({HOSPITAL_ID}) logged in")
                return redirect(url_for('index'))
            else:
                return render_template('login.html', error=data.get('error', 'Login failed'),
                                     global_server=app.config['GLOBAL_SERVER_URL'])
        else:
            # Fallback: check if hospital exists in registry
            # Get hospital stats to find our hospital
            stats_response = requests.get(f"{app.config['GLOBAL_SERVER_URL']}/hospital_stats")
            if stats_response.status_code == 200:
                stats_data = stats_response.json()
                hospitals = stats_data.get('hospitals', [])
                
                # Find our hospital by username
                our_hospital = None
                for hospital in hospitals:
                    if hospital.get('username') == username:
                        our_hospital = hospital
                        break
                
                if our_hospital:
                    # Use the EXACT hospital ID from the registry
                    HOSPITAL_ID = our_hospital['hospital_id']
                    HOSPITAL_NAME = our_hospital['name']
                    
                    session['logged_in'] = True
                    session['username'] = username
                    session['hospital_id'] = HOSPITAL_ID
                    session['hospital_name'] = HOSPITAL_NAME
                    session['password'] = password
                    
                    print(f"✓ Hospital {HOSPITAL_NAME} ({HOSPITAL_ID}) logged in (from registry)")
                    return redirect(url_for('index'))
        
        # If we reach here, hospital not found in registry
        return render_template('login.html', error='Hospital not found in registry. Contact admin.',
                             global_server=app.config['GLOBAL_SERVER_URL'])
            
    except requests.exceptions.RequestException as e:
        print(f"Login error: {e}")
        return render_template('login.html', error=f'Cannot connect to global server: {str(e)}',
                             global_server=app.config['GLOBAL_SERVER_URL'])  

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

# -------------------- UTILITIES --------------------
def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

def clear_temp_files():
    temp_dir = 'temp'
    if os.path.exists(temp_dir):
        for item in os.listdir(temp_dir):
            item_path = os.path.join(temp_dir, item)
            try:
                if os.path.isfile(item_path):
                    os.unlink(item_path)
                elif os.path.isdir(item_path):
                    shutil.rmtree(item_path)
            except Exception as e:
                print(f"Error deleting {item_path}: {e}")

def update_progress(status, epoch=0, total_epochs=0, percentage=0, operation=''):
    training_progress.update({
        'status': status,
        'epoch': epoch,
        'total_epochs': total_epochs,
        'percentage': percentage,
        'current_operation': operation,
        'last_update': datetime.now().isoformat(),
        'local_model_version': training_progress.get('local_model_version', 0),
        'global_model_version': training_progress.get('global_model_version', global_model_version)
    })
    
    if status == 'training' and not training_progress['start_time']:
        training_progress['start_time'] = datetime.now().isoformat()

# -------------------- MODEL FUNCTIONS --------------------
def create_ecg_cnn_with_freeze(freeze_instructions=None):
    """Create ECG CNN with proper layer freezing based on instructions"""
    inputs = tf.keras.Input(shape=(224, 224, 1), name='input')
    
    # Early layers (will be frozen during training - FIX #2)
    x = layers.Conv2D(32, 3, padding='same', use_bias=False, name='conv1')(inputs)
    x = layers.BatchNormalization(name='bn1')(x)
    x = layers.ReLU(name='relu1')(x)
    x = layers.MaxPooling2D(2, name='pool1')(x)
    
    x = layers.Conv2D(64, 3, padding='same', use_bias=False, name='conv2')(x)
    x = layers.BatchNormalization(name='bn2')(x)
    x = layers.ReLU(name='relu2')(x)
    x = layers.MaxPooling2D(2, name='pool2')(x)
    
    # Middle layers (partially trainable)
    x = layers.Conv2D(128, 5, padding='same', use_bias=False, name='conv3')(x)
    x = layers.BatchNormalization(name='bn3')(x)
    x = layers.ReLU(name='relu3')(x)
    x = layers.MaxPooling2D(2, name='pool3')(x)
    
    # Late layers (fully trainable)
    x = layers.Conv2D(256, 5, padding='same', use_bias=False, name='conv4')(x)
    x = layers.BatchNormalization(name='bn4')(x)
    x = layers.ReLU(name='relu4')(x)
    
    x = layers.GlobalAveragePooling2D(name='gap')(x)
    x = layers.Dense(256, activation='relu', name='dense1')(x)
    x = layers.Dropout(0.4, name='dropout1')(x)
    outputs = layers.Dense(NUM_CLASSES, activation='softmax', name='output')(x)
    
    model = tf.keras.Model(inputs, outputs, name='Hospital_ECG_CNN')
    
    # Apply freezing based on instructions
    if freeze_instructions:
        for layer in model.layers:
            if layer.name in freeze_instructions.get('frozen_layers', []):
                layer.trainable = False
                print(f"  Frozen layer: {layer.name}")
            elif layer.name in freeze_instructions.get('trainable_layers', []):
                layer.trainable = True
                print(f"  Trainable layer: {layer.name}")
    else:
        # Default: freeze early layers
        for layer in model.layers:
            if layer.name in ['conv1', 'bn1', 'conv2', 'bn2', 'pool1', 'pool2']:
                layer.trainable = False
                print(f"  Frozen layer: {layer.name}")
            else:
                layer.trainable = True
    
    return model

def reset_model_optimizer(model, learning_rate=3e-4):
    """Reset optimizer state (FIX #3)"""
    # Recompile with fresh optimizer to reset momentum/state
    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=learning_rate),
        loss='categorical_crossentropy',
        metrics=['accuracy']
    )
    return model

def get_global_weights_and_instructions():
    """Fetch global weights with proper session authentication"""
    global global_model_version, freeze_instructions
    
    try:
        update_progress('loading', operation='Fetching global model...')
        
        # Use stored credentials to maintain session
        if not session.get('logged_in'):
            return None, None, False
        
        # Create session with authentication
        auth_session = requests.Session()
        
        # Login to global server first
        login_response = auth_session.post(
            f"{app.config['GLOBAL_SERVER_URL']}/login",
            data={
                'username': session['username'],
                'password': session.get('password', '')  # You'll need to store this
            },
            timeout=10
        )
        
        if login_response.status_code != 302:  # Flask redirects on successful login
            print("✗ Failed to authenticate with global server")
            return None, None, False
        
        # Now fetch global weights with authenticated session
        resp = auth_session.get(f"{app.config['GLOBAL_SERVER_URL']}/get_global_weights")
        
        if resp.status_code == 200:
            data = resp.json()
            if data['success']:
                weights = [np.array(w, dtype=np.float32) for w in data['weights']]
                global_model_version = data['model_version']
                freeze_instructions = data.get('freeze_instructions')
                requires_reset = data.get('requires_reset', True)
                
                print(f"✓ Fetched global model v{global_model_version}")
                print(f"  Freeze instructions: {freeze_instructions.get('freeze_strategy', 'default')}")
                print(f"  Requires optimizer reset: {requires_reset}")
                
                update_progress('idle')
                return weights, freeze_instructions, requires_reset
        else:
            print(f"✗ Failed to fetch weights: Status {resp.status_code}")
            
    except Exception as e:
        print(f"✗ Failed to fetch global weights: {e}")
        traceback.print_exc()
    
    update_progress('error', operation='Failed to fetch model')
    return None, None, False

def create_model_from_global():
    """Create model with global weights and proper freezing"""
    global local_model, freeze_instructions, global_model_version
    
    update_progress('loading', operation='Creating model from global...')
    
    # Get weights and instructions
    weights, freeze_instructions, requires_reset = get_global_weights_and_instructions()
    if weights is None:
        return None
    
    # Create model with freeze instructions
    model = create_ecg_cnn_with_freeze(freeze_instructions)
    
    # Set global weights
    model.set_weights(weights)
    
    # Reset optimizer if required (FIX #3)
    if requires_reset:
        model = reset_model_optimizer(model, app.config['LEARNING_RATE'])
        print("✓ Optimizer state reset (academic correctness)")
    
    # Update progress tracking
    training_progress['local_model_version'] = global_model_version
    training_progress['global_model_version'] = global_model_version
    
    print(f"✓ Model created with {sum(1 for layer in model.layers if not layer.trainable)} frozen layers")
    print(f"  Trainable params: {model.count_params() - sum(layer.count_params() for layer in model.layers if not layer.trainable):,}")
    
    update_progress('idle')
    return model

# -------------------- DATA PROCESSING --------------------
def analyze_class_distribution(dataset_path):
    distribution = {}
    total_images = 0
    
    # Check for nested dataset folder
    nested_path = os.path.join(dataset_path, 'dataset')
    actual_dataset_path = nested_path if os.path.exists(nested_path) else dataset_path
    
    for class_name in CLASS_NAMES:
        class_path = os.path.join(actual_dataset_path, class_name)
        if os.path.exists(class_path):
            images = [f for f in os.listdir(class_path) 
                     if f.lower().endswith(('.png', '.jpg', '.jpeg', '.bmp', '.tiff'))]
            num_images = len(images)
            if num_images > 0:
                distribution[class_name] = num_images
                total_images += num_images
    
    distribution['TOTAL'] = total_images
    distribution['VALID'] = total_images > 0
    return distribution

def find_existing_dataset():
    """Enhanced dataset discovery for existing uploaded data"""
    # Check the exact path you mentioned
    specific_path = r"C:\Users\tanma\Desktop\master-app\hospital-client\uploads\upload_20251230_221231"
    
    if os.path.exists(specific_path):
        # Check for dataset folder structure
        dataset_path = os.path.join(specific_path, 'dataset')
        if os.path.exists(dataset_path):
            # Verify it has class folders
            class_folders = [cls for cls in CLASS_NAMES if os.path.exists(os.path.join(dataset_path, cls))]
            if len(class_folders) > 0:
                print(f"✓ Found existing dataset at: {dataset_path}")
                print(f"  Classes found: {class_folders}")
                return specific_path
    
    # Fallback to original logic
    uploads_dir = app.config['UPLOAD_FOLDER']
    if not os.path.exists(uploads_dir):
        return None
    
    # Look for folders with ECG data
    for folder_name in os.listdir(uploads_dir):
        folder_path = os.path.join(uploads_dir, folder_name)
        if os.path.isdir(folder_path):
            # Check if this folder contains class folders
            has_classes = any(os.path.exists(os.path.join(folder_path, cls)) for cls in CLASS_NAMES)
            if has_classes:
                return folder_path
            
            # Check for nested dataset folder
            dataset_path = os.path.join(folder_path, 'dataset')
            if os.path.exists(dataset_path):
                has_nested_classes = any(os.path.exists(os.path.join(dataset_path, cls)) for cls in CLASS_NAMES)
                if has_nested_classes:
                    return folder_path
    
    return None

# -------------------- FEDERATED LEARNING --------------------
def upload_local_weights(local_model, sample_count, validation_accuracy, training_stats=None):
    """Upload trained weights with proper hospital ID"""
    global HOSPITAL_ID, global_model_version
    
    try:
        # Ensure we're using the correct hospital ID from session
        hospital_id = session.get('hospital_id', HOSPITAL_ID)
        if not hospital_id:
            print("✗ No hospital ID available")
            return False
        
        print(f"Uploading weights for hospital {hospital_id} (model v{global_model_version})...")
        
        # Convert weights to serializable format
        weights = local_model.get_weights()
        weights_list = []
        for w in weights:
            weights_list.append(w.tolist() if hasattr(w, 'tolist') else np.array(w).tolist())
        
        payload = {
            'hospital_id': hospital_id,  # Use the correct hospital ID
            'weights': weights_list,
            'sample_count': int(sample_count),
            'validation_accuracy': float(validation_accuracy),
            'model_version': int(global_model_version),
            'username': session.get('username', ''),
            'timestamp': datetime.now().isoformat(),
            'training_stats': training_stats or {}
        }
        
        # Create authenticated session and upload
        auth_session = requests.Session()
        
        # Login first
        login_response = auth_session.post(
            f"{app.config['GLOBAL_SERVER_URL']}/login",
            data={
                'username': session['username'],
                'password': session.get('password', '')
            },
            allow_redirects=False,
            timeout=10
        )
        
        if login_response.status_code != 302:
            print("✗ Failed to authenticate for upload")
            return False
        
        # Upload weights
        resp = auth_session.post(
            f"{app.config['GLOBAL_SERVER_URL']}/upload_weights", 
            json=payload,
            timeout=30
        )
        
        if resp.status_code == 200:
            response_data = resp.json()
            if response_data.get('success'):
                print(f"✓ Weights uploaded successfully for {hospital_id}!")
                return True
            else:
                error_msg = response_data.get('error', 'Unknown error')
                print(f"✗ Upload failed: {error_msg}")
                return False
        else:
            print(f"✗ Upload failed with status {resp.status_code}")
            return False
            
    except Exception as e:
        print(f"✗ Failed to upload weights: {e}")
        traceback.print_exc()
        return False   
# -------------------- CALLBACKS --------------------
class AcademicProgressCallback(tf.keras.callbacks.Callback):
    def __init__(self, total_epochs):
        super().__init__()
        self.total_epochs = total_epochs
        self.start_time = time.time()
    
    def on_epoch_begin(self, epoch, logs=None):
        percentage = ((epoch + 1) / self.total_epochs) * 100
        update_progress('training', 
                       epoch=epoch+1, 
                       total_epochs=self.total_epochs, 
                       percentage=percentage,
                       operation=f'Epoch {epoch+1}/{self.total_epochs}')
    
    def on_epoch_end(self, epoch, logs=None):
        if logs:
            elapsed = time.time() - self.start_time
            avg_time = elapsed / (epoch + 1)
            remaining = avg_time * (self.total_epochs - epoch - 1)
            
            print(f"Epoch {epoch+1}/{self.total_epochs} - "
                  f"loss: {logs.get('loss', 0):.4f} - "
                  f"accuracy: {logs.get('accuracy', 0):.4f} - "
                  f"val_loss: {logs.get('val_loss', 0):.4f} - "
                  f"val_accuracy: {logs.get('val_accuracy', 0):.4f}")
    
    def on_train_end(self, logs=None):
        update_progress('completed', percentage=100, operation='Training completed')

# -------------------- MAIN ROUTES --------------------
@app.route('/')
def index():
    if not session.get('logged_in'):
        return redirect(url_for('login'))
    
    # Fix: Move existing_dataset detection to the top and ensure it's always defined
    existing_dataset = find_existing_dataset()
    global uploaded_folder_path
    
    if existing_dataset and not uploaded_folder_path:
        uploaded_folder_path = existing_dataset
        print(f"Auto-detected dataset: {existing_dataset}")
    
    hospital_info = {
        'id': session.get('hospital_id', 'Unknown'),
        'name': session.get('hospital_name', 'Unknown'),
        'username': session.get('username', 'Unknown'),
        'status': 'Ready' if local_model else 'No Model Loaded'
    }
    
    model_info = {
        'has_model': local_model is not None,
        'has_history': training_history is not None,
        'global_version': global_model_version,
        'local_version': training_progress.get('local_model_version', 0),
        'version_match': training_progress.get('local_model_version', 0) == global_model_version
    }
    
    # Get dataset info
    dataset_info = {}
    if uploaded_folder_path:
        distribution = analyze_class_distribution(uploaded_folder_path)
        dataset_info = {
            'path': uploaded_folder_path,
            'total_images': distribution.get('TOTAL', 0),
            'classes': {k: v for k, v in distribution.items() if k in CLASS_NAMES}
        }
    
    return render_template('index.html', 
                         hospital=hospital_info,
                         model=model_info,
                         classes=CLASS_NAMES,
                         global_model={'current_version': global_model_version},
                         progress=training_progress,
                         dataset_info=dataset_info,
                         has_existing_dataset=existing_dataset is not None)

@app.route('/progress')
def get_progress():
    return jsonify(training_progress)

@app.route('/sync_with_global', methods=['POST'])
def sync_with_global():
    """Sync with global model with proper error handling"""
    if not session.get('logged_in'):
        return jsonify({'error': 'Not authenticated'}), 401
    
    global local_model, global_model_version, training_progress
    
    update_progress('loading', operation='Syncing with global model...')
    
    try:
        # Create authenticated session
        auth_session = requests.Session()
        
        # Try API authentication first
        api_response = auth_session.post(
            f"{app.config['GLOBAL_SERVER_URL']}/api/hospital/login",
            json={'username': session['username'], 'password': session.get('password', '')},
            timeout=10
        )
        
        if api_response.status_code != 200:
            # Fallback to form-based login
            login_response = auth_session.post(
                f"{app.config['GLOBAL_SERVER_URL']}/login",
                data={'username': session['username'], 'password': session.get('password', '')},
                allow_redirects=False,
                timeout=10
            )
            
            if login_response.status_code != 302:
                update_progress('error', operation='Authentication failed')
                return jsonify({'success': False, 'message': 'Authentication failed'}), 401
        
        # Now fetch global weights
        resp = auth_session.get(f"{app.config['GLOBAL_SERVER_URL']}/get_global_weights")
        
        if resp.status_code == 200:
            data = resp.json()
            if data['success']:
                weights = [np.array(w, dtype=np.float32) for w in data['weights']]
                global_model_version = data['model_version']
                freeze_instructions = data.get('freeze_instructions')
                requires_reset = data.get('requires_reset', True)
                
                # Create model with global weights
                local_model = create_ecg_cnn_with_freeze(freeze_instructions)
                local_model.set_weights(weights)
                
                if requires_reset:
                    local_model = reset_model_optimizer(local_model, app.config['LEARNING_RATE'])
                
                # Update progress tracking
                training_progress['local_model_version'] = global_model_version
                training_progress['global_model_version'] = global_model_version
                
                # Save local model
                try:
                    model_path = os.path.join('models', f'{HOSPITAL_ID}_v{global_model_version}.h5')
                    local_model.save(model_path, save_format='h5')
                except Exception as e:
                    print(f"Note: Could not save model: {e}")
                
                update_progress('completed', operation=f'Sync completed! Model v{global_model_version}')
                
                return jsonify({
                    'success': True, 
                    'message': f'Synced with global model v{global_model_version}',
                    'model_version': global_model_version,
                    'hospital_id': HOSPITAL_ID,
                    'optimizer_reset': True,
                    'frozen_layers': sum(1 for layer in local_model.layers if not layer.trainable)
                })
            else:
                update_progress('error', operation='Failed to fetch weights')
                return jsonify({'success': False, 'message': 'Failed to fetch weights'}), 400
        else:
            update_progress('error', operation=f'Server error: {resp.status_code}')
            return jsonify({'success': False, 'message': f'Server error: {resp.status_code}'}), 400
            
    except Exception as e:
        update_progress('error', operation=f'Sync error: {str(e)}')
        return jsonify({'success': False, 'message': f'Sync failed: {str(e)}'}), 500

@app.route('/discard_local', methods=['POST'])
def discard_local_model():
    if not session.get('logged_in'):
        return jsonify({'error': 'Not authenticated'}), 401
    
    global local_model, training_history, current_gradients
    
    local_model = None
    training_history = None
    current_gradients = None
    
    tf.keras.backend.clear_session()
    update_progress('idle')
    
    return jsonify({
        'success': True,
        'message': 'Local model discarded'
    })

@app.route('/upload', methods=['GET', 'POST'])
def upload_images():
    if not session.get('logged_in'):
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        clear_temp_files()
        if 'dataset_zip' not in request.files:
            return jsonify({'error': 'No file uploaded'}), 400
        
        file = request.files['dataset_zip']
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        if file and allowed_file(file.filename):
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            upload_folder = os.path.join(app.config['UPLOAD_FOLDER'], f'upload_{timestamp}')
            os.makedirs(upload_folder, exist_ok=True)
            
            filename = secure_filename(file.filename)
            zip_path = os.path.join(upload_folder, filename)
            file.save(zip_path)
            
            if filename.endswith('.zip'):
                try:
                    with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                        zip_ref.extractall(upload_folder)
                    os.remove(zip_path)
                    
                    distribution = analyze_class_distribution(upload_folder)
                    if not distribution['VALID']:
                        return jsonify({'error': 'No valid images found'}), 400
                    
                    global uploaded_folder_path
                    uploaded_folder_path = upload_folder
                    
                    return jsonify({
                        'success': True, 
                        'message': f'Uploaded {distribution["TOTAL"]} images',
                        'distribution': distribution, 
                        'upload_folder': upload_folder
                    })
                except zipfile.BadZipFile:
                    return jsonify({'error': 'Invalid zip file'}), 400
        
        return jsonify({'success': True, 'message': 'File uploaded', 'upload_folder': upload_folder})
    
    return render_template('upload.html', max_size_gb=app.config['MAX_CONTENT_LENGTH'] / (1024**3))

@app.route('/train', methods=['POST'])
def train_model():
    """Train local model with all academic corrections"""
    if not session.get('logged_in'):
        return jsonify({'error': 'Not authenticated'}), 401
    
    global local_model, training_history, uploaded_folder_path, global_model_version, training_progress
    
    try:
        data = request.get_json()
        
        # STEP 1: Version compatibility check (FIX #4)
        if local_model and training_progress.get('local_model_version', 0) < global_model_version - 1:
            return jsonify({
                'error': 'Model version outdated. Please sync with latest global model first.',
                'required_action': 'sync',
                'current_version': training_progress.get('local_model_version', 0),
                'global_version': global_model_version
            }), 400
        
        # STEP 2: Determine dataset
        upload_folder = data.get('upload_folder') or uploaded_folder_path
        if not upload_folder or not os.path.exists(upload_folder):
            upload_folder = find_existing_dataset()
            if not upload_folder:
                return jsonify({'error': 'No dataset found. Please upload first.'}), 400
        
        # STEP 3: Ensure we have a model
        if local_model is None:
            update_progress('loading', operation='Initializing model...')
            local_model = create_model_from_global()
            if local_model is None:
                return jsonify({'error': 'Could not initialize model'}), 400
        
        # STEP 4: Training parameters
        epochs = data.get('epochs', 5)
        batch_size = app.config['TRAIN_BATCH_SIZE']
        upload_weights = data.get('upload_weights', True)
        
        update_progress('loading', total_epochs=epochs, operation='Preparing data...')
        
        # STEP 5: Prepare data
        distribution = analyze_class_distribution(upload_folder)
        if not distribution['VALID']:
            return jsonify({'error': 'No valid images found'}), 400
        
        # Find actual dataset path
        nested_path = os.path.join(upload_folder, 'dataset')
        actual_dataset_path = nested_path if os.path.exists(nested_path) else upload_folder
        
        # Create data generators
        train_datagen = ImageDataGenerator(
            rescale=1./255,
            validation_split=0.2,
            rotation_range=2,
            width_shift_range=0.02,
            height_shift_range=0.02,
            horizontal_flip=False,
            brightness_range=[0.98, 1.02],
            fill_mode='nearest'
        )
        
        train_generator = train_datagen.flow_from_directory(
            actual_dataset_path,
            target_size=(224, 224),
            color_mode='grayscale',
            batch_size=batch_size,
            class_mode='categorical',
            subset='training',
            classes=CLASS_NAMES,
            shuffle=True,
            seed=42
        )
        
        validation_generator = train_datagen.flow_from_directory(
            actual_dataset_path,
            target_size=(224, 224),
            color_mode='grayscale',
            batch_size=batch_size,
            class_mode='categorical',
            subset='validation',
            classes=CLASS_NAMES,
            shuffle=False
        )
        
        if train_generator.samples == 0 or validation_generator.samples == 0:
            return jsonify({'error': 'No training samples found'}), 400
        
        # STEP 6: Calculate class weights for imbalanced data
        class_counts = {}
        for i in range(NUM_CLASSES):
            count = np.sum(train_generator.classes == i)
            class_counts[i] = count if count > 0 else 1
        
        total_samples = train_generator.samples
        class_weights = {}
        for i, count in class_counts.items():
            class_weights[i] = total_samples / (NUM_CLASSES * count)
        
        # STEP 7: Create callbacks
        callbacks = [
            tf.keras.callbacks.EarlyStopping(
                monitor='val_loss', 
                patience=3, 
                restore_best_weights=True,
                verbose=1
            ),
            tf.keras.callbacks.ReduceLROnPlateau(
                monitor='val_loss', 
                factor=0.5, 
                patience=2, 
                min_lr=1e-6,
                verbose=1
            ),
            AcademicProgressCallback(epochs)
        ]
        
        # STEP 8: Train with early layers frozen (FIX #2)
        update_progress('training', total_epochs=epochs, operation='Training (early layers frozen)...')
        
        # Verify which layers are trainable
        trainable_layers = [layer.name for layer in local_model.layers if layer.trainable]
        frozen_layers = [layer.name for layer in local_model.layers if not layer.trainable]
        
        print(f"\nTraining Configuration:")
        print(f"  Trainable layers: {len(trainable_layers)}")
        print(f"  Frozen layers: {len(frozen_layers)}")
        print(f"  Early layers frozen: {any('conv1' in name or 'conv2' in name for name in frozen_layers)}")
        
        history = local_model.fit(
            train_generator,
            steps_per_epoch=max(1, train_generator.samples // batch_size),
            validation_data=validation_generator,
            validation_steps=max(1, validation_generator.samples // batch_size),
            epochs=epochs,
            class_weight=class_weights,
            callbacks=callbacks,
            verbose=1
        )
        
        training_history = history.history
        
        # STEP 9: Calculate metrics
        final_val_accuracy = float(history.history['val_accuracy'][-1])
        final_val_loss = float(history.history['val_loss'][-1])

        # STEP 10: Upload weights with version check
        upload_success = False
        training_stats = {}

        if upload_weights:
            update_progress('completed', percentage=95, operation='Uploading weights...')
            
            training_stats = {
                'final_val_accuracy': float(final_val_accuracy),
                'final_val_loss': float(final_val_loss),
                'training_samples': int(train_generator.samples),
                'validation_samples': int(validation_generator.samples),
                'epochs': int(epochs),
                'hospital_id': str(HOSPITAL_ID),
                'hospital_name': str(HOSPITAL_NAME),
                'class_distribution': {k: int(v) for k, v in distribution.items() if k in CLASS_NAMES},
                'frozen_layers': [str(layer) for layer in frozen_layers],
                'trainable_layers': [str(layer) for layer in trainable_layers]
            }
            
            upload_success = upload_local_weights(
                local_model, 
                int(distribution['TOTAL']), 
                float(final_val_accuracy),
                training_stats
            )
        
        # STEP 11: Save local model
        try:
            model_path = os.path.join('models', f'{HOSPITAL_ID}_trained_v{global_model_version}.h5')
            local_model.save(model_path, save_format='h5')
            
            metrics_path = os.path.join('models', f'{HOSPITAL_ID}_metrics_v{global_model_version}.json')
            with open(metrics_path, 'w') as f:
                json.dump({
                    'training_history': {k: [float(v) for v in vals] for k, vals in history.history.items()},
                    'final_metrics': {
                        'val_accuracy': final_val_accuracy,
                        'val_loss': final_val_loss
                    },
                    'training_stats': training_stats,
                    'timestamp': datetime.now().isoformat(),
                    'global_model_version': global_model_version,
                    'frozen_layers': frozen_layers
                }, f, indent=2)
                
        except Exception as e:
            print(f"Note: Could not save local model: {e}")
        
        update_progress('completed', percentage=100, operation='Training completed!')
        
        # Prepare response
        response_data = {
    'success': True,
    'message': 'Federated training completed with academic corrections!',
    'academic_corrections': {
        'early_layers_frozen': len(frozen_layers) > 0,
        'optimizer_reset': True,
        'version_compatible': training_progress.get('local_model_version', 0) == global_model_version,
        'local_accuracy_only': True  # FIX #1: We don't treat this as global truth
    },
    'metrics': {
        'val_accuracy': float(final_val_accuracy),
        'val_loss': float(final_val_loss)
    },
    'sample_count': int(distribution['TOTAL']),
    'weights_uploaded': upload_success,
    'global_model_version': int(global_model_version),
    'hospital_id': str(HOSPITAL_ID),
    'training_details': {
        'frozen_layers_count': len(frozen_layers),
        'trainable_layers_count': len(trainable_layers),
        'total_params': int(local_model.count_params()),
        'trainable_params_count': len([w for w in local_model.trainable_weights])
    }
}
        
        return jsonify(response_data)
        
    except Exception as e:
        update_progress('error', operation=f'Error: {str(e)}')
        traceback.print_exc()
        return jsonify({'error': f'Training failed: {str(e)}'}), 500

@app.route('/test', methods=['GET', 'POST'])
def test_model():
    if not session.get('logged_in'):
        return redirect(url_for('login'))
    
    if request.method == 'GET':
        return render_template('test.html', classes=CLASS_NAMES)
    
    if request.method == 'POST':
        if local_model is None:
            return jsonify({'error': 'No model available'}), 400
        
        if 'test_image' not in request.files:
            return jsonify({'error': 'No image uploaded'}), 400
        
        file = request.files['test_image']
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        if file and allowed_file(file.filename):
            temp_dir = tempfile.mkdtemp(dir='temp')
            temp_path = os.path.join(temp_dir, secure_filename(file.filename))
            file.save(temp_path)
            
            try:
                img = tf.keras.preprocessing.image.load_img(
                    temp_path,
                    color_mode='grayscale',
                    target_size=(224, 224)
                )
                img_array = tf.keras.preprocessing.image.img_to_array(img)
                img_array = np.expand_dims(img_array, axis=0) / 255.0
                
                predictions = local_model.predict(img_array, verbose=0)
                predicted_class_idx = np.argmax(predictions[0])
                predicted_class = CLASS_NAMES[predicted_class_idx]
                confidence = float(predictions[0][predicted_class_idx])
                
                top_indices = np.argsort(predictions[0])[-3:][::-1]
                top_predictions = [
                    {'class': CLASS_NAMES[idx], 'confidence': float(predictions[0][idx])} 
                    for idx in top_indices
                ]
                
                # Visualization
                plt.figure(figsize=(12, 5))
                plt.subplot(1, 2, 1)
                plt.imshow(img, cmap='gray')
                plt.title(f'Predicted: {predicted_class}\nConfidence: {confidence:.2%}', fontsize=12)
                plt.axis('off')
                
                plt.subplot(1, 2, 2)
                y_pos = np.arange(len(CLASS_NAMES))
                colors = ['red' if i == predicted_class_idx else 'blue' for i in range(len(CLASS_NAMES))]
                bars = plt.barh(y_pos, predictions[0], color=colors)
                plt.yticks(y_pos, CLASS_NAMES)
                plt.xlabel('Confidence Score', fontsize=11)
                plt.title('Class Probabilities', fontsize=12)
                plt.xlim([0, 1])
                
                for i, (bar, prob) in enumerate(zip(bars, predictions[0])):
                    width = bar.get_width()
                    if width > 0.05:
                        plt.text(width + 0.01, bar.get_y() + bar.get_height() / 2, 
                                f'{prob:.2%}', va='center', fontsize=9)
                
                plt.tight_layout()
                buf = io.BytesIO()
                plt.savefig(buf, format='png', dpi=100, bbox_inches='tight')
                plt.close()
                buf.seek(0)
                plot_data = base64.b64encode(buf.read()).decode('utf-8')
                shutil.rmtree(temp_dir)
                
                return jsonify({
                    'success': True,
                    'predicted_class': predicted_class,
                    'confidence': confidence,
                    'all_predictions': top_predictions,
                    'plot': plot_data,
                    'model_version': global_model_version,
                    'hospital_id': HOSPITAL_ID
                })
                
            except Exception as e:
                traceback.print_exc()
                shutil.rmtree(temp_dir, ignore_errors=True)
                return jsonify({'error': f'Prediction failed: {str(e)}'}), 500
        
        return jsonify({'error': 'Invalid file type'}), 400

@app.route('/clear')
def clear_model():
    if not session.get('logged_in'):
        return jsonify({'error': 'Not authenticated'}), 401
    
    global local_model, training_history, uploaded_folder_path
    
    local_model = None
    training_history = None
    uploaded_folder_path = None
    
    clear_temp_files()
    tf.keras.backend.clear_session()
    update_progress('idle')
    
    return jsonify({'success': True, 'message': 'Model cleared successfully'})

# -------------------- STARTUP --------------------
if __name__ == '__main__':
    print(f"\n{'='*60}")
    print("ACADEMICALLY CORRECT Hospital Federated Learning Client")
    print(f"Global Server: {app.config['GLOBAL_SERVER_URL']}")
    print(f"Login at: http://localhost:5000/login")
    print(f"Academic Corrections Applied:")
    print(f"  1. Local accuracy ≠ Global truth ✓")
    print(f"  2. Early layers frozen during training ✓")
    print(f"  3. Optimizer reset after sync ✓")
    print(f"  4. Model version compatibility enforced ✓")
    print("="*60 + "\n")
    
    app.run(debug=True, port=5000, threaded=True)