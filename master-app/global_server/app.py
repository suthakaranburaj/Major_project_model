# global_server/app.py - MongoDB Integrated Version (FIXED)
import os
import json
import numpy as np
import traceback
import hashlib
import secrets
from datetime import datetime
from flask import Flask, request, jsonify, render_template, session, redirect, url_for
import tensorflow as tf
from tensorflow.keras import layers, models
import threading
import time
from collections import defaultdict
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from pymongo import MongoClient
from bson.objectid import ObjectId
import certifi

# Custom JSON encoder to handle ObjectId and other MongoDB types
class MongoJSONEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, ObjectId):
            return str(obj)
        if isinstance(obj, datetime):
            return obj.isoformat()
        if isinstance(obj, np.ndarray):
            return obj.tolist()
        if isinstance(obj, np.float32) or isinstance(obj, np.float64):
            return float(obj)
        if isinstance(obj, np.int32) or isinstance(obj, np.int64):
            return int(obj)
        return super().default(obj)

def convert_document(doc):
    """Convert MongoDB document to JSON-serializable dict by stringifying ObjectId and handling nested data."""
    if doc is None:
        return None
    if isinstance(doc, list):
        return [convert_document(item) for item in doc]
    if not isinstance(doc, dict):
        # Handle primitive types
        if isinstance(doc, ObjectId):
            return str(doc)
        if isinstance(doc, datetime):
            return doc.isoformat()
        if isinstance(doc, np.ndarray):
            return doc.tolist()
        return doc
    
    # Convert dict
    result = {}
    for key, value in doc.items():
        if key == '_id':
            result['_id'] = str(value)
        elif isinstance(value, ObjectId):
            result[key] = str(value)
        elif isinstance(value, datetime):
            result[key] = value.isoformat()
        elif isinstance(value, dict):
            result[key] = convert_document(value)
        elif isinstance(value, list):
            result[key] = [convert_document(item) for item in value]
        elif isinstance(value, np.ndarray):
            result[key] = value.tolist()
        elif isinstance(value, (np.float32, np.float64)):
            result[key] = float(value)
        elif isinstance(value, (np.int32, np.int64)):
            result[key] = int(value)
        else:
            result[key] = value
    return result

app = Flask(__name__)
app.secret_key = secrets.token_hex(32)
app.config['SESSION_COOKIE_NAME'] = 'global_server_session'  # UNIQUE name
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
app.config['SESSION_TYPE'] = 'filesystem'
app.config['MAX_CONTENT_LENGTH'] = 200 * 1024 * 1024  # 200MB max

# Set custom JSON encoder for Flask
app.json_encoder = MongoJSONEncoder

# MONGO: MongoDB connection settings
# Set MONGO_URI in your environment (e.g. an uncommitted .env / shell variable).
# Never hard-code a connection string with credentials in source code.
MONGO_URI = os.environ.get('MONGO_URI')
MONGO_DB = os.environ.get('MONGO_DB', 'cluster0')

if not MONGO_URI:
    raise RuntimeError(
        "MONGO_URI environment variable is not set. "
        "Set it to your MongoDB connection string (see .env.example) before running this server."
    )

# Create directories
for folder in ['models', 'logs', 'hospital_weights', 'static/test_results', 'test_data']:
    os.makedirs(folder, exist_ok=True)

# MONGO: Connect to MongoDB
try:
    mongo_client = MongoClient(MONGO_URI, tlsCAFile=certifi.where())
    db = mongo_client[MONGO_DB]
    db.command('ping')
    print(f"✓ Connected to MongoDB: {MONGO_DB}")
except Exception as e:
    print(f"✗ MongoDB connection failed: {e}")
    exit(1)

# MONGO: Define collections
users_col = db['users']
hospitals_col = db['hospitals']
hospital_updates_col = db['hospital_updates']
model_accuracy_col = db['model_accuracy']
true_test_accuracy_col = db['true_test_accuracy']
aggregation_history_col = db['aggregation_history']

# MONGO: Create indexes for performance
hospital_updates_col.create_index('hospital_id')
hospital_updates_col.create_index('timestamp')
hospital_updates_col.create_index('model_version')
model_accuracy_col.create_index('version', unique=True)
true_test_accuracy_col.create_index('version', unique=True)
aggregation_history_col.create_index('timestamp')

# Global model configuration
CLASS_NAMES = ['NORM', 'CD', 'MORPH', 'HYP', 'MI', 'RHYTHM', 'STTC']
NUM_CLASSES = len(CLASS_NAMES)

# Global model instance
global_model = None
model_version = 1
model_history = []
model_accuracy_history = []
true_test_accuracy_history = []

# Track hospitals that have submitted compatible weights for the current round
submitted_hospitals = set()
submitted_lock = threading.Lock()

# Registered hospitals
registered_hospitals = {}
hospital_weights = defaultdict(list)
hospital_performance = defaultdict(dict)
aggregation_lock = threading.Lock()

# -------------------- LOAD DATA FROM MONGODB --------------------
def load_from_mongodb():
    global registered_hospitals, model_version, model_history, model_accuracy_history, true_test_accuracy_history

    # Load hospitals
    registered_hospitals.clear()
    for hosp in hospitals_col.find():
        registered_hospitals[hosp['hospital_id']] = {
            'name': hosp.get('name'),
            'username': hosp.get('username'),
            'registered_at': hosp.get('registered_at'),
            'active': hosp.get('active', True),
            'last_seen': hosp.get('last_seen'),
            'total_updates': hosp.get('total_updates', 0),
            'last_accuracy': hosp.get('last_accuracy'),
            'last_model_version': hosp.get('last_model_version')
        }

    # Load aggregation history - convert documents
    model_history = [convert_document(doc) for doc in aggregation_history_col.find().sort('timestamp', -1)]

    # Load model accuracy history - convert documents
    model_accuracy_history = [convert_document(doc) for doc in model_accuracy_col.find().sort('version', 1)]

    # Load true test accuracy history - convert documents
    true_test_accuracy_history = [convert_document(doc) for doc in true_test_accuracy_col.find().sort('version', 1)]

    # Load latest model version
    if model_history:
        latest_agg = model_history[0]
        model_version = latest_agg.get('model_version', 1)

    print(f"Loaded {len(registered_hospitals)} hospitals, {len(model_history)} aggregations from MongoDB.")

# -------------------- MODEL FUNCTIONS --------------------
def create_ecg_cnn():
    inputs = tf.keras.Input(shape=(224, 224, 1))
    x = layers.Conv2D(32, 3, padding='same', use_bias=False, name='conv1')(inputs)
    x = layers.BatchNormalization(name='bn1')(x)
    x = layers.ReLU(name='relu1')(x)
    x = layers.MaxPooling2D(2, name='pool1')(x)
    x = layers.Conv2D(64, 3, padding='same', use_bias=False, name='conv2')(x)
    x = layers.BatchNormalization(name='bn2')(x)
    x = layers.ReLU(name='relu2')(x)
    x = layers.MaxPooling2D(2, name='pool2')(x)
    x = layers.Conv2D(128, 5, padding='same', use_bias=False, name='conv3')(x)
    x = layers.BatchNormalization(name='bn3')(x)
    x = layers.ReLU(name='relu3')(x)
    x = layers.MaxPooling2D(2, name='pool3')(x)
    x = layers.Conv2D(256, 5, padding='same', use_bias=False, name='conv4')(x)
    x = layers.BatchNormalization(name='bn4')(x)
    x = layers.ReLU(name='relu4')(x)
    x = layers.GlobalAveragePooling2D(name='gap')(x)
    x = layers.Dense(256, activation='relu', name='dense1')(x)
    x = layers.Dropout(0.4, name='dropout1')(x)
    outputs = layers.Dense(NUM_CLASSES, activation='softmax', name='output')(x)
    model = tf.keras.Model(inputs, outputs, name='ECG_CNN')
    
    for layer in model.layers:
        if layer.name in ['conv1', 'bn1', 'conv2', 'bn2']:
            layer._should_freeze = True
        elif layer.name in ['conv3', 'bn3']:
            layer._should_freeze = False
        else:
            layer._should_freeze = False
    
    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=3e-4),
        loss='categorical_crossentropy',
        metrics=['accuracy']
    )
    return model

def get_layer_freeze_instructions():
    return {
        'frozen_layers': ['conv1', 'bn1', 'conv2', 'bn2', 'pool1', 'pool2'],
        'trainable_layers': ['conv3', 'bn3', 'conv4', 'bn4', 'gap', 'dense1', 'dropout1', 'output'],
        'learning_rate': 3e-4,
        'freeze_strategy': 'early_layers_frozen'
    }

def create_global_model():
    global global_model
    global_model = create_ecg_cnn()
    for layer in global_model.layers:
        if hasattr(layer, '_should_freeze'):
            layer.trainable = not layer._should_freeze
    return global_model

def load_latest_global_model():
    global global_model, model_version, model_accuracy_history, true_test_accuracy_history
    models_dir = 'models'
    if os.path.exists(models_dir):
        model_files = [f for f in os.listdir(models_dir) if f.endswith('.h5') and f.startswith('global_model_v')]
        if model_files:
            versions = []
            for f in model_files:
                try:
                    version = int(f.split('_v')[1].split('.')[0])
                    versions.append((version, f))
                except:
                    continue
            if versions:
                versions.sort(reverse=True)
                latest_version, latest_file = versions[0]
                latest_model = os.path.join(models_dir, latest_file)
                try:
                    global_model = tf.keras.models.load_model(latest_model)
                    model_version = latest_version
                    print(f"✓ Loaded global model v{model_version}")
                    return True
                except Exception as e:
                    print(f"✗ Error loading global model: {e}")
    
    print("Creating new global model...")
    global_model = create_global_model()
    save_global_model()
    return True

def save_global_model():
    global global_model, model_version
    model_path = os.path.join('models', f'global_model_v{model_version}.h5')
    global_model.save(model_path, save_format='h5')
    
    metadata = {
        'version': int(model_version),
        'timestamp': datetime.now().isoformat(),
        'total_params': int(global_model.count_params()),
        'trainable_params': int(sum([int(np.prod(v.shape)) for v in global_model.trainable_variables])),
        'layer_freeze_instructions': get_layer_freeze_instructions(),
        'num_classes': int(NUM_CLASSES),
        'class_names': CLASS_NAMES,
        'architecture': 'ECG_CNN_With_Freezing'
    }
    
    meta_path = os.path.join('models', f'model_metadata_v{model_version}.json')
    with open(meta_path, 'w') as f:
        json.dump(metadata, f, indent=2)
    
    print(f"✓ Saved global model v{model_version}")
    return model_path

def evaluate_on_test_set(model):
    test_dir = 'test_data'
    if not os.path.exists(test_dir) or not os.path.isdir(test_dir):
        print("⚠ No test dataset found. Using hospital-reported accuracy")
        return None
    
    try:
        has_classes = all(os.path.exists(os.path.join(test_dir, cls)) for cls in CLASS_NAMES)
        if not has_classes:
            print("⚠ Test data missing class folders. Using hospital-reported accuracy")
            return None
        
        test_datagen = tf.keras.preprocessing.image.ImageDataGenerator(rescale=1./255)
        test_generator = test_datagen.flow_from_directory(
            test_dir,
            target_size=(224, 224),
            color_mode='grayscale',
            batch_size=32,
            class_mode='categorical',
            shuffle=False,
            classes=CLASS_NAMES
        )
        
        if test_generator.samples == 0:
            return None
        
        results = model.evaluate(test_generator, verbose=0, return_dict=True)
        y_true = []
        y_pred = []
        
        for i in range(min(len(test_generator), 10)):
            x_batch, y_batch = test_generator[i]
            preds = model.predict(x_batch, verbose=0)
            y_true.extend(np.argmax(y_batch, axis=1))
            y_pred.extend(np.argmax(preds, axis=1))
        
        from sklearn.metrics import precision_recall_fscore_support
        precision, recall, f1, _ = precision_recall_fscore_support(
            y_true, y_pred, average='weighted', zero_division=0
        )
        
        return {
            'test_accuracy': float(results['accuracy']),
            'test_loss': float(results['loss']),
            'precision': float(precision),
            'recall': float(recall),
            'f1_score': float(f1),
            'num_test_samples': test_generator.samples,
            'is_true_accuracy': True
        }
    except Exception as e:
        print(f"Error evaluating on test set: {e}")
        return None

def federated_average(weight_updates):
    if not weight_updates:
        return None
    
    valid_updates = []
    for hospital_id, weights, sample_count, version in weight_updates:
        if weights and len(weights) > 0:
            valid_updates.append((hospital_id, weights, sample_count, version))
    
    if not valid_updates:
        return None
    
    total_samples = sum(sample_count for _, _, sample_count, _ in valid_updates)
    num_layers = len(valid_updates[0][1])
    averaged_weights = []
    
    for i in range(num_layers):
        layer_shape = valid_updates[0][1][i].shape
        weighted_sum = np.zeros(layer_shape, dtype=np.float32)
        
        for hospital_id, weights, sample_count, version in valid_updates:
            weight_factor = sample_count / total_samples
            weighted_sum += weights[i] * weight_factor
        
        averaged_weights.append(weighted_sum)
    
    return averaged_weights

def calculate_weighted_accuracy(hospital_metrics):
    if not hospital_metrics:
        return 0.00
    total_samples = sum(metric['sample_count'] for metric in hospital_metrics)
    if total_samples == 0:
        return 0.00
    weighted_sum = sum(metric['validation_accuracy'] * metric['sample_count'] for metric in hospital_metrics)
    return weighted_sum / total_samples

def aggregate_weights():
    """Aggregate weights from all hospitals using FedAvg - triggered when ALL hospitals submit"""
    global global_model, model_version, model_accuracy_history, true_test_accuracy_history, submitted_hospitals

    with aggregation_lock:
        print(f"\n{'='*60}")
        print("Starting ACADEMICALLY CORRECT federated aggregation...")
        print(f"{'='*60}")

        weight_updates = []
        hospital_metrics = []

        # Get latest update for each hospital from MongoDB
        pipeline = [
            {"$sort": {"timestamp": -1}},
            {"$group": {
                "_id": "$hospital_id",
                "doc": {"$first": "$$ROOT"}
            }},
            {"$replaceRoot": {"newRoot": "$doc"}}
        ]
        latest_updates = list(hospital_updates_col.aggregate(pipeline))

        for update in latest_updates:
            hospital_id = update['hospital_id']
            
            # Check version compatibility
            if update.get('model_version', 0) < model_version - 1:
                print(f"⚠ Skipping hospital {hospital_id}: outdated model version")
                continue

            # Reconstruct weights
            weights_data = update['weights']
            weights = [np.array(w, dtype=np.float32) for w in weights_data]

            weight_updates.append((
                hospital_id,
                weights,
                update['sample_count'],
                update.get('model_version', 0)
            ))

            hospital_metrics.append({
                'hospital_id': hospital_id,
                'sample_count': update['sample_count'],
                'validation_accuracy': update.get('validation_accuracy', 0),
                'model_version': update.get('model_version', 0),
                'compatible': update.get('model_version', 0) >= model_version - 1
            })

        # Check if we have at least 2 hospitals for aggregation
        if len(weight_updates) < 2:
            print(f"❌ Need at least 2 compatible updates. Currently have: {len(weight_updates)}")
            return False

        print(f"\nAggregating weights from {len(weight_updates)} compatible hospitals...")
        averaged_weights = federated_average(weight_updates)
        
        if averaged_weights is None:
            print("❌ Failed to aggregate weights")
            return False

        global_model.set_weights(averaged_weights)
        test_results = evaluate_on_test_set(global_model)

        if test_results:
            true_accuracy = test_results['test_accuracy']
            print(f"✓ TRUE Test Set Accuracy: {true_accuracy:.2%}")
        else:
            true_accuracy = calculate_weighted_accuracy(hospital_metrics)
            print(f"⚠ Using weighted hospital accuracy (no test set): {true_accuracy:.2%}")

        model_version += 1

        # Save accuracy records to MongoDB
        accuracy_record = {
            'version': model_version,
            'true_accuracy': true_accuracy if test_results else None,
            'weighted_hospital_accuracy': calculate_weighted_accuracy(hospital_metrics),
            'timestamp': datetime.now().isoformat(),
            'num_hospitals': len(weight_updates),
            'total_samples': sum(update[2] for update in weight_updates),
            'test_results': test_results
        }
        
        # Insert and convert for in-memory storage
        inserted = model_accuracy_col.insert_one(accuracy_record)
        # Reload from DB to get the _id
        saved_record = model_accuracy_col.find_one({'_id': inserted.inserted_id})
        model_accuracy_history.append(convert_document(saved_record))

        if test_results:
            true_test_record = {
                'version': model_version,
                'accuracy': true_accuracy,
                'test_details': test_results
            }
            inserted_true = true_test_accuracy_col.insert_one(true_test_record)
            saved_true = true_test_accuracy_col.find_one({'_id': inserted_true.inserted_id})
            true_test_accuracy_history.append(convert_document(saved_true))

        save_global_model()

        # Save aggregation log to MongoDB
        aggregation_log = {
            'timestamp': datetime.now().isoformat(),
            'model_version': model_version,
            'true_accuracy': true_accuracy,
            'accuracy': true_accuracy,
            'num_hospitals': len(weight_updates),
            'total_samples': sum(update[2] for update in weight_updates),
            'compatible_hospitals': [h[0] for h in weight_updates],
            'test_set_used': test_results is not None
        }
        
        inserted_log = aggregation_history_col.insert_one(aggregation_log)
        saved_log = aggregation_history_col.find_one({'_id': inserted_log.inserted_id})
        model_history.insert(0, convert_document(saved_log))  # Add to beginning

        # Clear submission tracker for next round
        with submitted_lock:
            submitted_hospitals.clear()

        print(f"\n✓ ACADEMIC AGGREGATION COMPLETED!")
        print(f"  New Model Version: v{model_version}")
        print(f"  {'TRUE Test Accuracy' if test_results else 'Weighted Accuracy'}: {true_accuracy:.2%}")
        print(f"  Compatible Hospitals: {len(weight_updates)}")
        print(f"{'='*60}\n")

        return True

# -------------------- AUTHENTICATION --------------------
def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def login_required(role='user'):
    def decorator(f):
        def wrapper(*args, **kwargs):
            if 'user_id' not in session:
                return redirect(url_for('login'))
            if role == 'admin' and session.get('role') != 'admin':
                return jsonify({'error': 'Admin access required'}), 403
            return f(*args, **kwargs)
        wrapper.__name__ = f.__name__
        return wrapper
    return decorator

# -------------------- ROUTES --------------------
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'GET':
        return render_template('login.html')

    # Support both form and JSON login
    if request.is_json:
        data = request.get_json()
        username = data.get('username')
        password = data.get('password')
    else:
        username = request.form.get('username')
        password = request.form.get('password')

    if not username or not password:
        if request.is_json:
            return jsonify({'success': False, 'error': 'Username and password required'}), 400
        return render_template('login.html', error='Username and password required')

    # MONGO: find user in users collection
    user = users_col.find_one({'username': username})
    if user and user['password'] == hash_password(password):
        session['user_id'] = username
        session['role'] = user['role']

        if request.is_json:
            return jsonify({
                'success': True,
                'message': 'Login successful',
                'username': username,
                'role': user['role']
            })
        return redirect(url_for('index'))

    if request.is_json:
        return jsonify({'success': False, 'error': 'Invalid credentials'}), 401
    return render_template('login.html', error='Invalid credentials')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/')
@login_required()
def index():
    """Global server dashboard - FIXED to properly serialize MongoDB data"""
    global model_version, registered_hospitals, model_accuracy_history, model_history, true_test_accuracy_history

    current_accuracy = 0.0
    accuracy_source = "Weighted Hospital"

    if true_test_accuracy_history:
        latest = true_test_accuracy_history[-1]
        current_accuracy = latest.get('accuracy', 0)
        accuracy_source = "True Test Set"
    elif model_accuracy_history:
        latest = model_accuracy_history[-1] if model_accuracy_history else {}
        current_accuracy = latest.get('true_accuracy') or latest.get('weighted_hospital_accuracy', 0)

    # Count pending updates from hospital_weights in-memory cache
    total_pending = sum(len(weights) for weights in hospital_weights.values())

    stats = {
        'model_version': model_version,
        'model_accuracy': current_accuracy,
        'accuracy_source': accuracy_source,
        'total_hospitals': len(registered_hospitals),
        'active_hospitals': len([h for h in registered_hospitals.values() if h.get('active', False)]),
        'total_updates': total_pending,
        'last_aggregation': model_history[0].get('timestamp') if model_history else 'Never'
    }

    # Prepare history for template - already converted in load_from_mongodb
    # But ensure no ObjectId remains
    prepared_history = []
    for entry in model_history[:10]:  # Last 10
        entry_copy = convert_document(entry)  # Double-check conversion
        if 'accuracy' not in entry_copy:
            entry_copy['accuracy'] = entry_copy.get('true_accuracy', 0.0)
        prepared_history.append(entry_copy)

    # Prepare accuracy history for chart - ensure no ObjectId
    chart_accuracy_history = [convert_document(doc) for doc in model_accuracy_history[-10:]]

    return render_template(
        'index.html',
        stats=stats,
        hospitals=registered_hospitals,
        hospital_weights=dict(hospital_weights),  # Convert defaultdict to dict
        classes=CLASS_NAMES,
        accuracy_history=chart_accuracy_history,  # FIXED: Fully converted
        true_accuracy_history=[convert_document(doc) for doc in true_test_accuracy_history[-10:]],
        username=session.get('user_id'),
        model_history=prepared_history,
        submitted_count=len(submitted_hospitals),
        total_registered=len(registered_hospitals)
    )

@app.route('/admin/list_clients', methods=['GET'])
@login_required(role='admin')
def list_clients():
    # MONGO: fetch from hospitals collection - convert documents
    clients = []
    for hosp in hospitals_col.find():
        clients.append(convert_document({
            'hospital_id': hosp['hospital_id'],
            'username': hosp.get('username'),
            'hospital_name': hosp.get('name'),
            'active': hosp.get('active', False),
            'total_updates': hosp.get('total_updates', 0),
            'last_seen': hosp.get('last_seen'),
            'last_accuracy': hosp.get('last_accuracy')
        }))
    return jsonify({'total': len(clients), 'clients': clients})

# -------------------- HOSPITAL API --------------------
@app.route('/api/hospital/login', methods=['POST'])
def hospital_login():
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')

    user = users_col.find_one({'username': username})
    if not user:
        return jsonify({'success': False, 'error': 'User not found'}), 401

    if user['password'] != hash_password(password):
        return jsonify({'success': False, 'error': 'Invalid credentials'}), 401

    if user.get('role') != 'hospital':
        return jsonify({'success': False, 'error': 'Not a hospital user'}), 403

    hospital = hospitals_col.find_one({'username': username})
    if hospital:
        return jsonify({
            'success': True,
            'hospital_id': hospital['hospital_id'],
            'name': hospital.get('name'),
            'username': username
        })

    return jsonify({'success': False, 'error': 'Hospital registered in users but missing in registry'}), 500

@app.route('/api/hospital/register', methods=['POST'])
def hospital_register():
    data = request.get_json()
    hospital_id = data.get('hospital_id')
    hospital_name = data.get('hospital_name')
    username = data.get('username')

    if hospitals_col.find_one({'hospital_id': hospital_id}):
        return jsonify({'success': True, 'message': 'Already registered'})

    hospital_doc = {
        'hospital_id': hospital_id,
        'name': hospital_name,
        'username': username,
        'registered_at': datetime.now().isoformat(),
        'active': True,
        'last_seen': datetime.now().isoformat(),
        'total_updates': 0
    }
    hospitals_col.insert_one(hospital_doc)
    registered_hospitals[hospital_id] = hospital_doc

    return jsonify({'success': True, 'message': 'Hospital registered'})

@app.route('/get_global_weights', methods=['GET'])
def get_global_weights():
    """Send global model weights to hospitals"""
    global global_model, model_version
    if global_model is None:
        load_latest_global_model()
    
    weights = global_model.get_weights()
    weights_list = [w.tolist() for w in weights]
    
    return jsonify({
        'success': True,
        'model_version': model_version,
        'weights': weights_list,
        'classes': CLASS_NAMES,
        'timestamp': datetime.now().isoformat(),
        'freeze_instructions': get_layer_freeze_instructions(),
        'requires_reset': True
    })

@app.route('/upload_weights', methods=['POST'])
def upload_weights():
    """Receive updated weights from hospitals - FIXED with proper ObjectId handling"""
    global hospital_weights, registered_hospitals, model_version, submitted_hospitals

    try:
        data = request.get_json()
        if not data or 'hospital_id' not in data or 'weights' not in data:
            return jsonify({'error': 'Hospital ID and weights are required'}), 400

        hospital_id = data['hospital_id']
        weights_data = data['weights']
        sample_count = int(data.get('sample_count', 0))
        validation_accuracy = float(data.get('validation_accuracy', 0.0))
        hospital_model_version = int(data.get('model_version', 0))

        # Version compatibility check
        if hospital_model_version < model_version - 1:
            return jsonify({
                'success': False,
                'error': f'Model version incompatible. Your version: {hospital_model_version}, Global version: {model_version}',
                'action_required': 'sync_with_global'
            }), 400

        # Convert weights
        weights = []
        for w in weights_data:
            try:
                if isinstance(w, list):
                    weights.append(np.array(w, dtype=np.float32))
                else:
                    weights.append(np.array(w))
            except Exception as e:
                return jsonify({'success': False, 'error': f'Invalid weight format: {str(e)}'}), 400

        # Check hospital exists
        hospital = registered_hospitals.get(hospital_id)
        if not hospital:
            hosp_doc = hospitals_col.find_one({'hospital_id': hospital_id})
            if not hosp_doc:
                return jsonify({'success': False, 'error': 'Unknown hospital_id. Must be registered by admin.'}), 400
            registered_hospitals[hospital_id] = convert_document(hosp_doc)

        # Prepare update document - store weights as lists for MongoDB
        update_doc = {
            'hospital_id': hospital_id,
            'timestamp': datetime.now().isoformat(),
            'weights': [w.tolist() for w in weights],  # Convert numpy to list
            'sample_count': sample_count,
            'validation_accuracy': validation_accuracy,
            'model_version': hospital_model_version,
            'compatible': hospital_model_version >= model_version - 1
        }

        # MONGO: insert update
        result = hospital_updates_col.insert_one(update_doc)
        
        # Convert to JSON-serializable for in-memory cache
        update_doc_serializable = convert_document(update_doc)
        update_doc_serializable['_id'] = str(result.inserted_id)

        # Update in-memory cache
        hospital_weights[hospital_id].append(update_doc_serializable)
        if len(hospital_weights[hospital_id]) > 5:
            hospital_weights[hospital_id] = hospital_weights[hospital_id][-5:]

        # Update hospital metadata in MongoDB
        hospitals_col.update_one(
            {'hospital_id': hospital_id},
            {'$set': {
                'last_seen': datetime.now().isoformat(),
                'last_accuracy': validation_accuracy,
                'last_model_version': hospital_model_version,
                'active': True
            },
            '$inc': {'total_updates': 1}
            }
        )
        
        # Update in-memory cache
        if hospital_id in registered_hospitals:
            registered_hospitals[hospital_id]['last_seen'] = datetime.now().isoformat()
            registered_hospitals[hospital_id]['total_updates'] = registered_hospitals[hospital_id].get('total_updates', 0) + 1
            registered_hospitals[hospital_id]['last_accuracy'] = validation_accuracy
            registered_hospitals[hospital_id]['last_model_version'] = hospital_model_version
            registered_hospitals[hospital_id]['active'] = True

        # Add to submitted set if compatible
        if hospital_model_version >= model_version - 1:
            with submitted_lock:
                submitted_hospitals.add(hospital_id)
                current_submitted = len(submitted_hospitals)
                total_hospitals = len(registered_hospitals)
                print(f"[Submission] Hospital {hospital_id} submitted. Progress: {current_submitted}/{total_hospitals}")

        print(f"✓ Received weights from hospital {hospital_id} (v{hospital_model_version})")
        print(f"  Samples: {sample_count}, Val Acc: {validation_accuracy:.2%}")

        return jsonify({
            'success': True,
            'message': 'Weights received successfully',
            'global_model_version': model_version,
            'update_count': len(hospital_weights[hospital_id]),
            'submitted_hospitals': len(submitted_hospitals),
            'total_hospitals': len(registered_hospitals),
            'aggregation_ready': len(submitted_hospitals) >= len(registered_hospitals) and len(registered_hospitals) >= 2
        })

    except Exception as e:
        traceback.print_exc()
        return jsonify({'error': f'Failed to process weights: {str(e)}'}), 500

@app.route('/admin/add_client', methods=['POST'])
@login_required(role='admin')
def add_client():
    """Add new hospital client"""
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')
    hospital_name = data.get('hospital_name', username)

    if not username or not password:
        return jsonify({'error': 'Username and password are required'}), 400

    # Check if user already exists
    if users_col.find_one({'username': username}):
        return jsonify({'error': 'Username already exists'}), 400

    # Add to users collection
    user_doc = {
        'username': username,
        'password': hash_password(password),
        'role': 'hospital',
        'hospital_name': hospital_name,
        'created_at': datetime.now().isoformat(),
        'active': True
    }
    users_col.insert_one(user_doc)

    # Generate hospital ID
    hospital_id = f"HOSP_{len(registered_hospitals)+1:03d}"
    hospital_doc = {
        'hospital_id': hospital_id,
        'name': hospital_name,
        'username': username,
        'registered_at': datetime.now().isoformat(),
        'active': True,
        'last_seen': datetime.now().isoformat(),
        'total_updates': 0
    }
    hospitals_col.insert_one(hospital_doc)

    # Update in-memory caches
    registered_hospitals[hospital_id] = convert_document(hospital_doc)

    print(f"✓ Added new client: {username} ({hospital_name})")

    return jsonify({
        'success': True,
        'message': f'Client {username} added successfully',
        'hospital_id': hospital_id,
        'username': username
    })

@app.route('/admin/delete_client', methods=['POST'])
@login_required(role='admin')
def delete_client():
    """Delete hospital client"""
    data = request.get_json()
    username = data.get('username')

    user = users_col.find_one({'username': username})
    if not user:
        return jsonify({'error': 'User not found'}), 404

    # Remove from users
    users_col.delete_one({'username': username})

    # Remove from hospitals
    hospital = hospitals_col.find_one({'username': username})
    if hospital:
        hospital_id = hospital['hospital_id']
        hospitals_col.delete_one({'username': username})
        if hospital_id in registered_hospitals:
            del registered_hospitals[hospital_id]
        if hospital_id in hospital_weights:
            del hospital_weights[hospital_id]

    return jsonify({
        'success': True,
        'message': f'Client {username} deleted successfully'
    })

@app.route('/aggregate', methods=['POST'])
@login_required(role='admin')
def trigger_aggregation():
    """Manually trigger federated aggregation"""
    try:
        success = aggregate_weights()
        
        if success:
            return jsonify({
                'success': True,
                'message': f'Federated aggregation completed. New model version: v{model_version}',
                'true_accuracy_used': len(true_test_accuracy_history) > 0
            })
        else:
            return jsonify({
                'success': False,
                'message': 'No compatible weight updates to aggregate'
            }), 400
            
    except Exception as e:
        traceback.print_exc()
        return jsonify({'error': f'Aggregation failed: {str(e)}'}), 500

# -------------------- INFO ROUTES --------------------
@app.route('/model_performance', methods=['GET'])
@login_required()
def get_model_performance():
    """Get model performance metrics and history - FIXED"""
    return jsonify({
        'current_version': model_version,
        'accuracy_history': [convert_document(doc) for doc in model_accuracy_history[-20:]],
        'true_test_accuracy_history': [convert_document(doc) for doc in true_test_accuracy_history[-20:]],
        'performance_metrics': {
            'uses_true_test_set': len(true_test_accuracy_history) > 0,
            'latest_true_accuracy': true_test_accuracy_history[-1].get('accuracy') if true_test_accuracy_history else None,
            'aggregation_count': len(model_history)
        }
    })

@app.route('/hospital_stats', methods=['GET'])
@login_required()
def get_hospital_stats():
    """Get statistics for all hospitals - FIXED"""
    stats = []
    for hospital_id, info in registered_hospitals.items():
        updates = hospital_weights.get(hospital_id, [])
        latest_version = info.get('last_model_version', 0)
        stats.append(convert_document({
            'hospital_id': hospital_id,
            'name': info.get('name', 'Unknown'),
            'active': info.get('active', False),
            'total_updates': info.get('total_updates', 0),
            'last_accuracy': info.get('last_accuracy', 0),
            'last_model_version': latest_version,
            'version_compatible': latest_version >= model_version - 1,
            'last_seen': info.get('last_seen'),
            'pending_updates': len(updates)
        }))
    
    return jsonify({
        'total_hospitals': len(stats),
        'compatible_hospitals': len([s for s in stats if s.get('version_compatible')]),
        'global_model_version': model_version,
        'hospitals': stats
    })

@app.route('/aggregation_status', methods=['GET'])
@login_required()
def get_aggregation_status():
    """Get current aggregation status"""
    with submitted_lock:
        total = len(registered_hospitals)
        submitted = len(submitted_hospitals)
        ready = submitted >= total and total >= 2 if total > 0 else False
        
        return jsonify({
            'total_hospitals': total,
            'submitted_hospitals': submitted,
            'remaining': max(0, total - submitted),
            'ready_for_aggregation': ready,
            'submitted_hospital_ids': list(submitted_hospitals),
            'current_model_version': model_version
        })

# -------------------- AUTO AGGREGATION --------------------
def auto_aggregation_worker():
    """Background worker for automatic aggregation when ALL hospitals submit"""
    while True:
        time.sleep(30)  # Check every 30 seconds
        
        try:
            with submitted_lock:
                total_hospitals = len(registered_hospitals)
                submitted_count = len(submitted_hospitals)
                
                # Only aggregate when ALL registered hospitals have submitted and we have at least 2
                if total_hospitals >= 2 and submitted_count >= total_hospitals:
                    print(f"\n[Auto-Aggregation] All {total_hospitals} hospitals have submitted! Triggering aggregation...")
                    # Release lock before calling aggregate_weights to avoid deadlock
                    should_aggregate = True
                else:
                    should_aggregate = False
                    if submitted_count > 0:
                        print(f"[Auto-Aggregation] Waiting... {submitted_count}/{total_hospitals} hospitals submitted")
            
            if should_aggregate:
                aggregate_weights()
                
        except Exception as e:
            print(f"[Auto-Aggregation Error]: {e}")

# -------------------- STARTUP --------------------
if __name__ == '__main__':
    # Seed default admin user if not exists
    if users_col.count_documents({}) == 0:
        default_admin = {
            'username': 'admin',
            'password': hash_password('admin123'),
            'role': 'admin',
            'created_at': datetime.now().isoformat()
        }
        users_col.insert_one(default_admin)
        print("✓ Created default admin user (username: admin, password: admin123)")

    # Load data from MongoDB
    load_from_mongodb()

    # Load latest global model file
    load_latest_global_model()

    # Start auto-aggregation thread
    aggregation_thread = threading.Thread(target=auto_aggregation_worker, daemon=True)
    aggregation_thread.start()

    print(f"\n{'='*60}")
    print("ACADEMICALLY CORRECT Federated ECG Global Server (MongoDB)")
    print(f"Model Version: v{model_version}")
    print(f"True Test Set Evaluation: {'YES' if os.path.exists('test_data') else 'NO (using weighted accuracy)'}")
    print(f"Aggregation Strategy: ALL hospitals must submit before aggregation")
    print(f"Admin Login: http://localhost:8080/login")
    print(f"Admin Username: admin, Password: admin123")
    print(f"{'='*60}\n")

    app.run(debug=True, port=8080, threaded=True)