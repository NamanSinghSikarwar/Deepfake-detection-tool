# VerifyAI — Full-Stack Architecture

End-to-end data-flow for the Deepfake & AI-Image Detection application.

---

## Directory layout

```
verifyai/
├── deepfake-detector-backend/      Flask API
│   ├── app.py                      All routes + DB + model hook
│   ├── requirements.txt
│   ├── .env.example
│   ├── history.db                  ← auto-created on first run
│   └── uploads/                    ← auto-created on first run
│
└── deepfake-detector-frontend/     React SPA
    ├── src/
    │   ├── App.jsx                 Root — router + health-check state
    │   ├── api/
    │   │   └── client.js           Single source of truth for HTTP calls
    │   └── components/
    │       ├── Navbar.jsx          Status dot (backendOnline prop)
    │       ├── HomePage.jsx        Landing (status badge prop)
    │       ├── UploadPage.jsx      Upload form → POST /api/detect
    │       ├── ReportPage.jsx      Verdict display + copy button
    │       └── HistoryPage.jsx     Table → GET /api/history + DELETE
    ├── vite.config.js              /api proxy → localhost:5000
    ├── tailwind.config.js
    └── .env.example
```

---

## Request flow — image scan

```
  User picks a file (drag-and-drop or file picker)
         │
         ▼
  UploadPage.jsx — client-side validation
    • MIME type in [image/jpeg, image/png, image/webp]
    • File size ≤ VITE_MAX_UPLOAD_MB (default 10 MB)
         │
         ▼
  src/api/client.js  detectImage(file)
    const fd = new FormData();
    fd.append("image", file);
    fetch("/api/detect", { method: "POST", body: fd })
         │
         │  Vite dev proxy rewrites → http://localhost:5000/api/detect
         ▼
  Flask  POST /api/detect  (app.py)
    1. Validate field "image" present
    2. Check extension  (.jpg .png .webp)
    3. Check size       (≤ MAX_FILE_MB)
    4. Save to disk     uploads/<uuid>.ext
    5. Pillow verify    (rejects disguised files)
    6. INSERT Pending   → history.db (SQLite)
    7. run_model()      (mock: sleep 1-3 s, random result)
    8. UPDATE Completed → history.db
    9. Return JSON      { id, filename, status, result,
                          confidence_score, timestamp }
         │
         ▼
  client.js resolves the Promise with the parsed JSON
         │
         ▼
  UploadPage.jsx
    setReport({ ...data, previewUrl })   ← lift state to App.jsx
    setView("report")                    ← navigate to ReportPage
         │
         ▼
  ReportPage.jsx
    • Displays verdict, confidence bar, signal breakdown
    • summary chosen via useMemo (stable across re-renders)
    • "Copy Report" serialises scan to clipboard JSON
    • "View History" navigates to HistoryPage
```

---

## Request flow — history page

```
  User clicks "History" in Navbar
         │
         ▼
  HistoryPage.jsx  useEffect on mount
         │
         ▼
  src/api/client.js  fetchHistory({ limit: 100 })
    fetch("/api/history?limit=100&offset=0")
         │
         │  Vite proxy → http://localhost:5000/api/history
         ▼
  Flask  GET /api/history  (app.py)
    SELECT * FROM scan_history
    ORDER BY timestamp DESC
    LIMIT 100 OFFSET 0
    Returns { total, limit, offset, records: [...] }
         │
         ▼
  HistoryPage.jsx
    setRecords(data.records)
    Renders filterable, sortable table
    Per-row ✕ button → DELETE /api/history/:id (optimistic update)
```

---

## Request flow — health check

```
  App.jsx  useEffect on mount (+ every 30 s)
         │
         ▼
  src/api/client.js  checkHealth()
    fetch("/api/health")
         │
         │  Vite proxy → http://localhost:5000/api/health
         ▼
  Flask  GET /api/health
    Returns { status: "ok", message: "…" }
         │
         ▼
  App.jsx  setBackendOnline(true | false)
         │
         ├── Navbar.jsx     status dot colour + hover label
         ├── HomePage.jsx   status badge text + colour
         └── App.jsx        red offline banner (backendOnline === false)
```

---

## SQLite schema

```sql
CREATE TABLE scan_history (
    id               TEXT PRIMARY KEY,   -- UUID  e.g. "3f1abc29-…"
    filename         TEXT NOT NULL,      -- original browser filename
    stored_filename  TEXT,               -- UUID-based name on disk
    status           TEXT NOT NULL       -- "Pending" | "Completed" | "Error"
                     DEFAULT 'Pending',
    result           TEXT,               -- "Real" | "AI-Generated"  (NULL until model)
    confidence_score REAL,               -- 0.0 – 100.0             (NULL until model)
    timestamp        TEXT NOT NULL       -- ISO-8601 UTC  "2025-06-01T10:22:05Z"
);
```

`stored_filename` is never returned by the API — it stays server-side
to prevent path-traversal and filename-collision attacks.

---

## Plugging in a real model

Open `app.py` and replace only the body of `run_model()`:

```python
def run_model(image_path: str) -> dict:
    # ── Your model here ────────────────────────────────────────────
    # import torch
    # from torchvision import transforms
    # from your_model import load_model
    #
    # model = load_model("weights/detector.pt")
    # img   = transforms.ToTensor()(Image.open(image_path)).unsqueeze(0)
    # with torch.no_grad():
    #     prob = torch.sigmoid(model(img)).item()
    #
    # return {
    #     "result":           "AI-Generated" if prob > 0.5 else "Real",
    #     "confidence_score": round(prob * 100 if prob > 0.5 else (1-prob)*100, 2),
    # }
    # ──────────────────────────────────────────────────────────────
    pass  # replace with the block above
```

No other file needs to change. The rest of the pipeline (file saving,
DB logging, JSON response, frontend display) is model-agnostic.

To also surface per-signal scores and an explanation sentence in the
frontend, add them to the returned dict and return them from the route:

```python
return {
    "result":           result,
    "confidence_score": confidence,
    "summary":          "Your model's explanation here…",
    "signals": {
        "gan_score":    42.1,
        "metadata_ok":  True,
        "noise_score":  78.3,
    },
}
```

`ReportPage` already reads `report.summary` — if present, it replaces
the local explanation bank entry.

---

## CORS policy

| Environment | How handled |
|---|---|
| Development | Vite proxy rewrites `/api/*` — browser never makes cross-origin request |
| Production | Flask `CORS(app, origins=[…])` must include your frontend domain |

Flask's CORS config (top of `app.py`):
```python
CORS(app, resources={r"/api/*": {"origins": [
    "http://localhost:3000",
    "http://localhost:5173",
    # add "https://yourapp.com" for production
]}})
```
