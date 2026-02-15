# global_server/app.py - MongoDB Integrated Version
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
from pymongo import MongoClient  # MONGO: import pymongo
from bson.objectid import ObjectId
import certifi  # optional, for TLS

def convert_document(doc):
    """Convert MongoDB document to JSON-serializable dict by stringifying ObjectId."""
    if doc is None:
        return None
    doc = dict(doc)  # make a mutable copy
    if '_id' in doc:
        doc['_id'] = str(doc['_id'])
    return doc

app = Flask(__name__)
app.secret_key = secrets.token_hex(32)
app.config['SESSION_COOKIE_NAME'] = 'global_server_session'  # UNIQUE name
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
app.config['SESSION_TYPE'] = 'filesystem'
app.config['MAX_CONTENT_LENGTH'] = 200 * 1024 * 1024  # 200MB max

# MONGO: MongoDB connection settings
MONGO_URI = os.environ.get('MONGO_URI', 'mongodb+srv://tanmayykishor456_db_user:tanmay123@cluster0.tshoke6.mongodb.net/')
MONGO_DB = os.environ.get('MONGO_DB', 'cluster0')

# Create directories (still needed for model files)
for folder in ['models', 'logs', 'hospital_weights', 'static/test_results', 'test_data']:
    os.makedirs(folder, exist_ok=True)

# MONGO: Connect to MongoDB
try:
    mongo_client = MongoClient(MONGO_URI, tlsCAFile=certifi.where())  # certifi for secure connections
    db = mongo_client[MONGO_DB]
    # Test connection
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
model_history = []          # will be loaded from aggregation_history
model_accuracy_history = [] # will be loaded from model_accuracy
true_test_accuracy_history = [] # will be loaded from true_test_accuracy

# NEW: Track hospitals that have submitted compatible weights for the current round (in-memory only)
submitted_hospitals = set()
submitted_lock = threading.Lock()

# Registered hospitals (loaded from MongoDB)
registered_hospitals = {}
hospital_weights = defaultdict(list)   # still in-memory for quick access, but updates are saved to DB
hospital_performance = defaultdict(dict)
aggregation_lock = threading.Lock()

# -------------------- LOAD DATA FROM MONGODB --------------------
def load_from_mongodb():
    global registered_hospitals, model_version, model_history, model_accuracy_history, true_test_accuracy_history

    # Load hospitals (no ObjectId issues because we construct a plain dict)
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

    # Load aggregation history – convert each doc
    model_history = [convert_document(doc) for doc in aggregation_history_col.find().sort('timestamp', -1)]

    # Load model accuracy history – convert each doc
    model_accuracy_history = [convert_document(doc) for doc in model_accuracy_col.find().sort('version', 1)]

    # Load true test accuracy history – convert each doc
    true_test_accuracy_history = [convert_document(doc) for doc in true_test_accuracy_col.find().sort('version', 1)]

    # Load latest model version from the most recent aggregation
    if model_history:
        latest_agg = model_history[0]
        model_version = latest_agg.get('model_version', 1)

    print(f"Loaded {len(registered_hospitals)} hospitals, {len(model_history)} aggregations from MongoDB.")

# -------------------- MODEL FUNCTIONS --------------------
def create_ecg_cnn():
    # ... (unchanged) ...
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
                    # Load history from MongoDB already done in load_from_mongodb()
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
    # ... (unchanged) ...
    test_dir = 'test_data'
    if not os.path.exists(test_dir) or not os.path.isdir(test_dir):
        print("⚠ No test dataset found. Using hospital-reported accuracy (less reliable)")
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
        for i in range(len(test_generator)):
            x_batch, y_batch = test_generator[i]
            preds = model.predict(x_batch, verbose=0)
            y_true.extend(np.argmax(y_batch, axis=1))
            y_pred.extend(np.argmax(preds, axis=1))
            if i >= 10:
                break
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
    # ... (unchanged) ...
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

def aggregate_weights():
    global global_model, model_version, model_accuracy_history, true_test_accuracy_history, submitted_hospitals

    with aggregation_lock:
        print(f"\n{'='*60}")
        print("Starting ACADEMICALLY CORRECT federated aggregation...")
        print(f"{'='*60}")

        weight_updates = []
        hospital_metrics = []

        # Collect updates from hospital_updates collection (only latest per hospital)
        # We'll fetch the most recent update for each hospital that is compatible.
        # Using aggregation pipeline to get latest per hospital.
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

            # Reconstruct weights (stored as list of lists)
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
        model_accuracy_col.insert_one(accuracy_record)
        model_accuracy_history.append(accuracy_record)  # also keep in-memory

        if test_results:
            true_test_record = {
                'version': model_version,
                'accuracy': true_accuracy,
                'test_details': test_results
            }
            true_test_accuracy_col.insert_one(true_test_record)
            true_test_accuracy_history.append(true_test_record)

        save_global_model()

        # Optionally clean up old updates? We'll keep them for history, but can delete older than certain threshold.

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
        aggregation_history_col.insert_one(aggregation_log)
        model_history.append(aggregation_log)

        # Clear submission tracker for next round
        with submitted_lock:
            submitted_hospitals.clear()

        print(f"\n✓ ACADEMIC AGGREGATION COMPLETED!")
        print(f"  New Model Version: v{model_version}")
        print(f"  {'TRUE Test Accuracy' if test_results else 'Weighted Accuracy'}: {true_accuracy:.2%}")
        print(f"  Compatible Hospitals: {len(weight_updates)}")
        print(f"{'='*60}\n")

        return True

def calculate_weighted_accuracy(hospital_metrics):
    # ... (unchanged) ...
    if not hospital_metrics:
        return 0.00
    total_samples = sum(metric['sample_count'] for metric in hospital_metrics)
    if total_samples == 0:
        return 0.00
    weighted_sum = sum(metric['validation_accuracy'] * metric['sample_count'] for metric in hospital_metrics)
    return weighted_sum / total_samples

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

    username = request.form.get('username') or request.json.get('username')
    password = request.form.get('password') or request.json.get('password')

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
    # ... (same as before, but now using global variables loaded from MongoDB) ...
    global model_version, registered_hospitals, model_accuracy_history, model_history

    current_accuracy = 0.0
    accuracy_source = "Weighted Hospital"

    if true_test_accuracy_history:
        latest = true_test_accuracy_history[-1]
        current_accuracy = latest['accuracy']
        accuracy_source = "True Test Set"
    elif model_accuracy_history:
        latest = model_accuracy_history[-1] if model_accuracy_history else {}
        current_accuracy = latest.get('true_accuracy') or latest.get('weighted_hospital_accuracy', 0)

    stats = {
        'model_version': model_version,
        'model_accuracy': current_accuracy,
        'accuracy_source': accuracy_source,
        'total_hospitals': len(registered_hospitals),
        'active_hospitals': len([h for h in registered_hospitals.values() if h.get('active', False)]),
        'total_updates': sum(len(weights) for weights in hospital_weights.values()),
        'last_aggregation': model_history[-1]['timestamp'] if model_history else 'Never'
    }

    prepared_history = []
    for entry in model_history[-10:]:
        entry_copy = entry.copy()
        if 'accuracy' not in entry_copy:
            entry_copy['accuracy'] = entry_copy.get('true_accuracy', 0.0)
        prepared_history.append(entry_copy)

    return render_template(
        'index.html',
        stats=stats,
        hospitals=registered_hospitals,
        hospital_weights=hospital_weights,
        classes=CLASS_NAMES,
        accuracy_history=model_accuracy_history[-10:],
        true_accuracy_history=true_test_accuracy_history[-10:],
        username=session.get('user_id'),
        model_history=prepared_history
    )

@app.route('/admin/list_clients', methods=['GET'])
@login_required(role='admin')
def list_clients():
    # MONGO: fetch from hospitals collection
    clients = []
    for hosp in hospitals_col.find():
        clients.append({
            'hospital_id': hosp['hospital_id'],
            'username': hosp.get('username'),
            'hospital_name': hosp.get('name'),
            'active': hosp.get('active', False),
            'total_updates': hosp.get('total_updates', 0)
        })
    return jsonify({'total': len(clients), 'clients': clients})

# -------------------- HOSPITAL API --------------------
@app.route('/api/hospital/login', methods=['POST'])
def hospital_login():
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')

    # MONGO: check user
    user = users_col.find_one({'username': username})
    if not user:
        return jsonify({'success': False, 'error': 'User not found'}), 401

    if user['password'] != hash_password(password):
        return jsonify({'success': False, 'error': 'Invalid credentials'}), 401

    if user.get('role') != 'hospital':
        return jsonify({'success': False, 'error': 'Not a hospital user'}), 403

    # Find hospital in hospitals collection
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

    # Check if already exists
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

    # Also update in-memory cache
    registered_hospitals[hospital_id] = hospital_doc

    return jsonify({'success': True, 'message': 'Hospital registered'})

@app.route('/api/hospital/register', methods=['POST'])
def api_hospital_register():
    # Duplicate? Keep one, but we'll use the one above. If this is duplicate, remove one.
    # For clarity, we'll keep the one above and remove this duplicate.
    pass

@app.route('/get_global_weights', methods=['GET'])
def get_global_weights():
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

        # Check hospital exists in registry (in-memory or DB)
        hospital = registered_hospitals.get(hospital_id)
        if not hospital:
            # Try to fetch from DB
            hosp_doc = hospitals_col.find_one({'hospital_id': hospital_id})
            if not hosp_doc:
                return jsonify({'success': False, 'error': 'Unknown hospital_id. Must be registered by admin.'}), 400
            # Add to in-memory cache
            registered_hospitals[hospital_id] = hosp_doc

        # Prepare update document
        update_doc = {
            'hospital_id': hospital_id,
            'timestamp': datetime.now().isoformat(),
            'weights': [w.tolist() for w in weights],   # store as list
            'sample_count': sample_count,
            'validation_accuracy': validation_accuracy,
            'model_version': hospital_model_version,
            'compatible': hospital_model_version >= model_version - 1
        }

        # MONGO: insert update
        hospital_updates_col.insert_one(update_doc)

        # Also keep in-memory cache for quick access (limit to last 5)
        hospital_weights[hospital_id].append(update_doc)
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
        # Also update in-memory cache
        registered_hospitals[hospital_id]['last_seen'] = datetime.now().isoformat()
        registered_hospitals[hospital_id]['total_updates'] = registered_hospitals[hospital_id].get('total_updates', 0) + 1
        registered_hospitals[hospital_id]['last_accuracy'] = validation_accuracy
        registered_hospitals[hospital_id]['last_model_version'] = hospital_model_version
        registered_hospitals[hospital_id]['active'] = True

        # Add to submitted set if compatible
        if hospital_model_version >= model_version - 1:
            with submitted_lock:
                submitted_hospitals.add(hospital_id)

        print(f"✓ Received weights from hospital {hospital_id} (v{hospital_model_version})")
        print(f"  Samples: {sample_count}, Val Acc: {validation_accuracy:.2%}")

        return jsonify({
            'success': True,
            'message': 'Weights received successfully',
            'global_model_version': model_version,
            'update_count': len(hospital_weights[hospital_id])
        })

    except Exception as e:
        traceback.print_exc()
        return jsonify({'error': f'Failed to process weights: {str(e)}'}), 500

# -------------------- ADMIN ROUTES --------------------
@app.route('/admin/add_client', methods=['POST'])
@login_required(role='admin')
def add_client():
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')
    hospital_name = data.get('hospital_name', username)

    if not username or not password:
        return jsonify({'error': 'Username and password are required'}), 400

    # Check if user already exists in MongoDB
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
    registered_hospitals[hospital_id] = hospital_doc

    print(f"✓ Added new client: {username} ({hospital_name})")

    return jsonify({
        'success': True,
        'message': f'Client {username} added successfully',
        'hospital_id': hospital_id,
        'username': username
    })

@app.route('/aggregate', methods=['POST'])
@login_required(role='admin')
def trigger_aggregation():
    try:
        success = aggregate_weights()
        if success:
            return jsonify({
                'success': True,
                'message': f'Federated aggregation completed. New model version: v{model_version}',
                'true_accuracy_used': len(true_test_accuracy_history) > 0
            })
        else:
            return jsonify({'success': False, 'message': 'No compatible weight updates to aggregate'}), 400
    except Exception as e:
        traceback.print_exc()
        return jsonify({'error': f'Aggregation failed: {str(e)}'}), 500

# -------------------- INFO ROUTES --------------------
@app.route('/model_performance', methods=['GET'])
@login_required()
def get_model_performance():
    return jsonify({
        'current_version': model_version,
        'accuracy_history': model_accuracy_history[-20:],
        'true_test_accuracy_history': true_test_accuracy_history[-20:],
        'performance_metrics': {
            'uses_true_test_set': len(true_test_accuracy_history) > 0,
            'latest_true_accuracy': true_test_accuracy_history[-1]['accuracy'] if true_test_accuracy_history else None,
            'aggregation_count': len(model_history)
        }
    })

@app.route('/hospital_stats', methods=['GET'])
@login_required()
def get_hospital_stats():
    stats = []
    for hospital_id, info in registered_hospitals.items():
        updates = hospital_weights.get(hospital_id, [])
        latest_version = info.get('last_model_version', 0)
        stats.append({
            'hospital_id': hospital_id,
            'name': info.get('name', 'Unknown'),
            'active': info.get('active', False),
            'total_updates': info.get('total_updates', 0),
            'last_accuracy': info.get('last_accuracy', 0),
            'last_model_version': latest_version,
            'version_compatible': latest_version >= model_version - 1,
            'last_seen': info.get('last_seen'),
            'pending_updates': len(updates)
        })
    return jsonify({
        'total_hospitals': len(stats),
        'compatible_hospitals': len([s for s in stats if s['version_compatible']]),
        'global_model_version': model_version,
        'hospitals': stats
    })

# -------------------- AUTO AGGREGATION --------------------
def auto_aggregation_worker():
    while True:
        time.sleep(60)
        try:
            with submitted_lock:
                total = len(registered_hospitals)
                if total > 0 and len(submitted_hospitals) >= total:
                    print("\n[Auto-Aggregation] All hospitals have submitted compatible weights. Triggering aggregation...")
                    threading.Thread(target=aggregate_weights).start()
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
    print(f"Admin Login: http://localhost:9000/login")
    print(f"Admin Username: admin, Password: admin123")
    print(f"{'='*60}\n")

    app.run(debug=True, port=8080, threaded=True)