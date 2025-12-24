
markdown
Copy
Edit
# ECG Classification Model

This project trains a Convolutional Neural Network (CNN) to classify ECG images into four categories:
- **Myocardial Infarction**
- **Abnormal heartbeat**
- **History of MI**
- **Normal**

## 📂 Dataset Structure

The dataset should be placed in the `models/` folder with the following structure (note the exact folder names):

models/
│
├── ECG Images of Myocardial Infarction Patients (240x12=2880)/
├── ECG Images of Patient that have abnormal heartbeat (233x12=2796)/
├── ECG Images of Patient that have History of MI (172x12=2064)/
└── Normal Person ECG Images (284x12=3408)/

yaml

> **Note:** These long folder names are automatically mapped to shorter class labels inside the code.

---

## ⚙️ Installation

1. **Clone the repository**  
   ```bash
   git clone <your-repo-url>
   cd <your-repo-folder>
Create a virtual environment

bash
python -m venv venv
Activate the environment

Windows (PowerShell)

powershell
venv\Scripts\activate
Mac/Linux

bash
source venv/bin/activate
Install dependencies

bash
pip install tensorflow pillow numpy opencv-python

BACKEND RUN COMMAND: uvicorn app.main:app --reload --host 0.0.0.0 --port 8000                                                                             