# test_federated.py - Test script to verify federated learning works
import requests
import json
import time

def test_global_server():
    print("Testing Global Server...")
    print("="*50)
    
    # Test 1: Check if server is running
    try:
        response = requests.get("http://localhost:8080/get_global_weights")
        if response.status_code == 200:
            data = response.json()
            print(f"✓ Global server is running")
            print(f"  Model version: v{data.get('model_version', 'N/A')}")
            print(f"  Classes: {', '.join(data.get('classes', []))}")
        else:
            print(f"✗ Global server returned status: {response.status_code}")
    except Exception as e:
        print(f"✗ Cannot connect to global server: {e}")
    
    # Test 2: Test admin login
    print("\nTesting Admin Login...")
    try:
        response = requests.post("http://localhost:8080/login", 
                                data={'username': 'admin', 'password': 'admin123'})
        if response.status_code == 302:  # Redirect means success
            print("✓ Admin login successful")
        else:
            print(f"✗ Admin login failed: Status {response.status_code}")
    except Exception as e:
        print(f"✗ Admin login test failed: {e}")
    
    # Test 3: Test adding a hospital client
    print("\nTesting Hospital Client Creation...")
    try:
        # First login as admin (simulate session)
        session = requests.Session()
        session.post("http://localhost:8080/login", 
                    data={'username': 'admin', 'password': 'admin123'})
        
        # Add hospital client
        hospital_data = {
            'username': 'test_hospital',
            'password': 'test123',
            'hospital_name': 'Test Hospital'
        }
        response = session.post("http://localhost:8080/admin/add_client", 
                               json=hospital_data)
        if response.status_code == 200:
            data = response.json()
            if data.get('success'):
                print(f"✓ Hospital client created: {data.get('message')}")
                print(f"  Hospital ID: {data.get('hospital_id')}")
            else:
                print(f"✗ Failed: {data.get('error')}")
        else:
            print(f"✗ HTTP Error: {response.status_code}")
    except Exception as e:
        print(f"✗ Hospital creation test failed: {e}")

def test_hospital_client():
    print("\n" + "="*50)
    print("Testing Hospital Client...")
    print("="*50)
    
    # Test 1: Check if hospital client is running
    try:
        response = requests.get("http://localhost:5000/login")
        if response.status_code == 200:
            print("✓ Hospital client is running")
        else:
            print(f"✗ Hospital client returned status: {response.status_code}")
    except Exception as e:
        print(f"✗ Cannot connect to hospital client: {e}")
    
    # Test 2: Test login (use test credentials)
    print("\nTesting Hospital Login...")
    try:
        login_data = {
            'username': 'test_hospital',
            'password': 'test123'
        }
        response = requests.post("http://localhost:5000/login", data=login_data)
        if response.status_code == 200 or response.status_code == 302:
            print("✓ Hospital login successful (or redirected)")
        else:
            print(f"✗ Hospital login failed: Status {response.status_code}")
    except Exception as e:
        print(f"✗ Hospital login test failed: {e}")
    
    # Test 3: Test sync with global
    print("\nTesting Sync with Global Model...")
    try:
        # First login to get session
        session = requests.Session()
        session.post("http://localhost:5000/login", 
                    data={'username': 'test', 'password': 'test'})
        
        response = session.post("http://localhost:5000/sync_with_global")
        if response.status_code == 200:
            data = response.json()
            if data.get('success'):
                print(f"✓ Sync successful: {data.get('message')}")
            else:
                print(f"✗ Sync failed: {data.get('message')}")
        else:
            print(f"✗ HTTP Error: {response.status_code}")
    except Exception as e:
        print(f"✗ Sync test failed: {e}")

def test_federated_workflow():
    print("\n" + "="*50)
    print("Testing Federated Learning Workflow...")
    print("="*50)
    
    # Step 1: Hospital syncs with global model
    print("\n1. Hospital syncs with global model...")
    try:
        session = requests.Session()
        session.post("http://localhost:5000/login", 
                    data={'username': 'test', 'password': 'test'})
        
        response = session.post("http://localhost:5000/sync_with_global")
        if response.status_code == 200 and response.json().get('success'):
            print("✓ Hospital synced with global model")
        else:
            print("✗ Hospital sync failed")
            return
    except Exception as e:
        print(f"✗ Error: {e}")
        return
    
    # Step 2: Check if weights can be uploaded (simulated)
    print("\n2. Simulating weight upload...")
    try:
        # Create dummy weights
        dummy_weights = [[1.0, 2.0, 3.0]]  # Simplified for test
        
        payload = {
            'hospital_id': 'HOSP_TEST_001',
            'weights': dummy_weights,
            'sample_count': 100,
            'validation_accuracy': 0.85,
            'training_stats': {'test': 'data'},
            'model_version': 1
        }
        
        response = requests.post("http://localhost:8080/upload_weights", json=payload)
        if response.status_code == 200:
            data = response.json()
            if data.get('success'):
                print("✓ Weight upload test successful")
                print(f"  Server response: {data.get('message')}")
            else:
                print(f"✗ Upload failed: {data.get('error', 'Unknown error')}")
        else:
            print(f"✗ HTTP Error: {response.status_code}")
    except Exception as e:
        print(f"✗ Upload test failed: {e}")
    
    # Step 3: Test aggregation
    print("\n3. Testing model aggregation...")
    try:
        session = requests.Session()
        session.post("http://localhost:8080/login", 
                    data={'username': 'admin', 'password': 'admin123'})
        
        response = session.post("http://localhost:8080/aggregate")
        if response.status_code == 200:
            data = response.json()
            if data.get('success'):
                print(f"✓ Aggregation successful: {data.get('message')}")
            else:
                print(f"✗ Aggregation failed: {data.get('message')}")
        else:
            print(f"✗ HTTP Error: {response.status_code}")
    except Exception as e:
        print(f"✗ Aggregation test failed: {e}")

if __name__ == "__main__":
    print("Federated Learning System Test")
    print("="*60)
    
    # Wait a moment for servers to start
    print("Waiting 2 seconds for servers to initialize...")
    time.sleep(2)
    
    # Run tests
    test_global_server()
    test_hospital_client()
    test_federated_workflow()
    
    print("\n" + "="*60)
    print("Test Complete!")
    print("="*60)