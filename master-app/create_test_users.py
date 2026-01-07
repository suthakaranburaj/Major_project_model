import json
import hashlib

# Create test hospital users
users = {
    'admin': {
        'password': hashlib.sha256('admin123'.encode()).hexdigest(),
        'role': 'admin',
        'created_at': '2024-01-01T00:00:00'
    },
    'hospital1': {
        'password': hashlib.sha256('hospital123'.encode()).hexdigest(),
        'role': 'hospital',
        'hospital_name': 'City General Hospital',
        'created_at': '2024-01-01T00:00:00',
        'active': True
    },
    'hospital2': {
        'password': hashlib.sha256('hospital123'.encode()).hexdigest(),
        'role': 'hospital',
        'hospital_name': 'Regional Medical Center',
        'created_at': '2024-01-01T00:00:00',
        'active': True
    },
    'hospital3': {
        'password': hashlib.sha256('hospital123'.encode()).hexdigest(),
        'role': 'hospital',
        'hospital_name': 'University Hospital',
        'created_at': '2024-01-01T00:00:00',
        'active': True
    }
}

with open('global_server/logs/users.json', 'w') as f:
    json.dump(users, f, indent=2)

print("Test users created:")
print("Admin: admin / admin123")
print("Hospital 1: hospital1 / hospital123")
print("Hospital 2: hospital2 / hospital123")
print("Hospital 3: hospital3 / hospital123")