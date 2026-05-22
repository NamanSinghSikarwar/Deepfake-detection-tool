# DeepFake Detector — Backend

Lightweight Flask API for the AI-image detection web app.

---

## Project Structure

```
deepfake-detector-backend/
├── app.py            ← Flask entry point  (all routes + DB logic)
├── requirements.txt  ← Python dependencies
├── history.db        ← SQLite file (auto-created on first run)
├── uploads/          ← Uploaded images   (auto-created on first run)
└── README.md
```

---

## Quick Start

### 1 — Create & activate a virtual environment

```bash
# macOS / Linux
python3 -m venv venv
source venv/bin/activate

# Windows (PowerShell)
python -m venv venv
.\venv\Scripts\Activate.ps1
```

### 2 — Install dependencies

```bash
pip install -r requirements.txt
```

### 3 — Run the server

```bash
python app.py
```

The API will be available at **http://localhost:5000**.

---

## API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/health` | Liveness check |
| `POST` | `/api/scan` | Upload & analyse an image |
| `GET` | `/api/history` | List all scans (paginated) |
| `GET` | `/api/history/<id>` | Get one scan record |
| `DELETE` | `/api/history/<id>` | Delete one scan record |
| `DELETE` | `/api/history` | Clear all history |

### POST /api/scan

Send a `multipart/form-data` request with field name `image`.

```bash
curl -X POST http://localhost:5000/api/scan \
     -F "image=@/path/to/photo.jpg"
```

**Response**

```json
{
  "id": "a3f1bc29-...",
  "filename": "photo.jpg",
  "status": "Completed",
  "result": "AI-Generated",
  "confidence_score": 87.34,
  "timestamp": "2025-06-01T10:22:05Z"
}
```

### GET /api/history

Optional query params: `limit` (default 50, max 200) and `offset` (default 0).

```bash
curl "http://localhost:5000/api/history?limit=10&offset=0"
```

---

## Swapping in a Real Model

Open `app.py` and replace the body of `run_model()`:

```python
def run_model(image_path: str) -> dict:
    # ── load your real model here ──────────────
    # from your_model import load_model, predict
    # model  = load_model("weights/best.pt")
    # result, confidence = predict(model, image_path)
    # ───────────────────────────────────────────
    return {
        "result":           result,       # "Real" | "AI-Generated"
        "confidence_score": confidence,   # float 0.0 – 100.0
    }
```

No other changes needed — the rest of the pipeline stays the same.

---

## CORS

The server allows requests from:
- `http://localhost:3000` (Create React App)
- `http://localhost:5173` (Vite)

To add more origins, edit the `CORS(...)` call near the top of `app.py`.
