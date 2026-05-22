# 🕵️ Deepfake Detection Tool

A web-based application that detects deepfake images and videos using deep learning models.

## 📌 Features

- 🔍 Detects deepfake images and videos with high accuracy
- 🌐 Web-based interface (Frontend + Backend)
- ⚡ Fast inference using optimized deep learning models
- 📊 Returns confidence score for predictions
- 🗂️ Maintains detection history

---

## 🛠️ Tech Stack

| Layer | Technology |
|-------|------------|
| Frontend | HTML, CSS, JavaScript |
| Backend | Python, Flask |
| ML Model | Deep Learning (PyTorch/ONNX) |
| Database | SQLite |

---

## ⚙️ Installation & Setup

### 1. Clone the repository
```bash
git clone https://github.com/NamanSinghSikarwar/Deepfake-Detection-tool.git
cd Deepfake-Detection-tool
```

### 2. Set up virtual environment
```bash
cd deepfake-detector-backend
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Mac/Linux
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure environment variables
```bash
cp .env.example .env
# Edit .env with your settings
```

### 5. Run the application
```bash
python app.py
```

The app will be running at `http://localhost:5000`

---

## 📡 API Documentation

### Detect Deepfake
**POST** `/api/detect`

| Parameter | Type | Description |
|-----------|------|-------------|
| `file` | File | Image or video file to analyze |

**Response:**
```json
{
  "prediction": "FAKE",
  "confidence": 0.97,
  "message": "This media is likely a deepfake."
}
```

---

## 📁 Project Structure

Deepfake-Detection-tool/
├── deepfake-detector-backend/
│   ├── app.py              # Flask application
│   ├── model_helper.py     # ML model inference
│   ├── requirements.txt    # Python dependencies
│   └── training/           # Model training scripts
├── frontend/               # Web interface
└── README.md
