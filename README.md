# ECG Classification Model

A major-project prototype that classifies **ECG images** into four categories
using a Convolutional Neural Network (CNN), served through a FastAPI backend
with a Next.js web frontend.

## ⚠️ Not for medical use

> **This project is for research and education only. It is NOT a medical
> device and must NOT be used to diagnose, treat, or make any medical
> decision.**
>
> Predictions can be wrong. They have not been clinically validated.
> Always consult a qualified medical professional for anything health-related.

## What it does

Upload an ECG image and the model predicts one of:

- **Myocardial Infarction**
- **Abnormal Heartbeat**
- **History of MI**
- **Normal**

along with a confidence score (`POST /predict` → `{condition, confidence}`).

Beyond the core classifier, the repo also contains the surrounding major-project
work: a full web app (upload/predict pages, registration forms, chat, multilingual
UI), auth + sessions backed by MongoDB, explainability (XAI) report images in
`public/reports/`, and a federated-learning experiment (`master-app/` and the
federated routes in `server/`) where training can be split across hospital clients.

## Repository layout

| Path | What it is |
| --- | --- |
| `client/` | Main Next.js 14 frontend (predict/upload/train/chat pages, i18n) |
| `server/` | Full FastAPI backend: auth, MongoDB, ECG prediction, federated learning, sessions |
| `fastapi-app/` | Standalone, lightweight ECG classification API + training code (start here to run just the model) |
| `master-app/` | Federated-learning experiment (Flask global server + hospital client) |
| `luna-chatbot-backend/` | Express chatbot backend used by the chat UI |
| `major-web/` | Earlier/alternate Next.js frontend scaffold |
| `public/reports/` | Generated XAI explanation report images |

Model notes: input images are resized to 128×128, and the CNN is
Conv2D(32) → Conv2D(64) → Dense(256, dropout 0.5) → softmax over 4 classes
(`fastapi-app/model_implementation/ecg_model.py`, `server/app/ml/predict.py`).

## Setup

Requirements: **Python 3.10 or 3.11** (the pinned TensorFlow versions in the
`requirements.txt` files do not support newer Pythons) and **Node.js 18+**.
The full stack also needs a running **MongoDB**.

### Option A — just the ECG model API (simplest)

```bash
git clone https://github.com/suthakaranburaj/Major_project_model.git
cd Major_project_model/fastapi-app

python -m venv venv
# Windows PowerShell:  venv\Scripts\activate
# macOS/Linux:         source venv/bin/activate

pip install -r requirements.txt

cd model_implementation
uvicorn main:app --reload --port 8000
```

Then test it:

```bash
curl http://localhost:8000/health
curl -F file=@your-ecg-image.jpg http://localhost:8000/predict
# -> {"condition": "...", "confidence": 0.0, "message": "Prediction successful"}
```

### Option B — full stack (backend + web frontend)

Backend (`server/`):

```bash
cd server
python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

Frontend (`client/`):

```bash
cd client
npm install
npm run dev        # http://localhost:3000
```

### Environment variables

No `.env` files are committed — create your own. At minimum:

`server/` (see `server/app/core/config.py`): `MONGODB_URL`
(default `mongodb://localhost:27017`), `MONGODB_DATABASE`, `SECRET_KEY`,
plus optional Google OAuth / Cloudinary / Razorpay keys.

`client/` (see `client/helper/commonHelper.js`): `NEXT_PUBLIC_API_URL`
(default `http://localhost:8000`), `MONGODB_URI`, `JWT_SECRET`, and optional
keys for Gemini, Google OAuth/Maps, Razorpay and Vapi.

`master-app/global_server/`: requires `MONGO_URI` (no default — never
hard-code credentials) and optional `MONGO_DB`. See
`master-app/global_server/.env.example`.

## Training / dataset

The dataset is **not in this repo** (it is git-ignored) — download it and place
it under `fastapi-app/model_implementation/models/` (or `server/app/ml/`) with
these exact folder names, which the code maps to the four class labels:

```
models/
├── ECG Images of Myocardial Infarction Patients (240x12=2880)/
├── ECG Images of Patient that have abnormal heartbeat (233x12=2796)/
├── ECG Images of Patient that have History of MI (172x12=2064)/
└── Normal Person ECG Images (284x12=3408)/
```

Training entry point: `fastapi-app/model_implementation/ecg_model.py`
(20 epochs, saves `best_model.keras` / `ecg_model.keras`).
`fastapi-app/model_implementation/kaggle_downloader.py` downloads the dataset
from Kaggle using a `kaggle.json` API key.

### Dataset credit

Training images come from the public Kaggle ECG-image datasets with the folder
structure/counts above — referenced in this code (`kaggle_downloader.py`) as
`suthakaranburaj/ecg-images-dataset`, the same structure as
[ECG Images Dataset of Cardiac Patients](https://www.kaggle.com/datasets/evilspirit05/ecg-analysis)
and [Cardiovascular ECG Images](https://www.kaggle.com/datasets/jayaprakashpondy/ecgimages).
Credit to those dataset creators. The dataset itself is not redistributed here;
please check the source dataset's license/terms on Kaggle before reusing or
redistributing the images — this repo's MIT license does not cover third-party
dataset images.

## License

MIT — see [`LICENSE`](LICENSE) at the root of this repository.
(Note: `client/LICENSE` is the separate license of the template that frontend
was scaffolded from; the root `LICENSE` above is the license for this project.)

## Disclaimer

Research/education prototype only — **not for medical use**, not a medical
device, and not clinically validated. See the note at the top of this README.
