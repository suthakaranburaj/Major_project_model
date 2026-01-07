import os
from hospital_client.app import CLASS_NAMES, analyze_class_distribution

# Test your specific dataset path
dataset_path = r"C:\Users\tanma\Desktop\master-app\hospital-client\uploads\upload_20251230_221231"

print("Testing dataset path:", dataset_path)
print("Path exists:", os.path.exists(dataset_path))

if os.path.exists(dataset_path):
    distribution = analyze_class_distribution(dataset_path)
    print("Dataset analysis:")
    print(f"  Total images: {distribution.get('TOTAL', 0)}")
    print(f"  Valid: {distribution.get('VALID', False)}")
    print(f"  Classes found:")
    for class_name in CLASS_NAMES:
        if class_name in distribution:
            print(f"    {class_name}: {distribution[class_name]} images")