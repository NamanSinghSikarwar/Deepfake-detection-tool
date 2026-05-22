"""
app.py — DeepFake & AI-Image Detector  ·  Flask Backend
========================================================

ROUTES
──────
  GET  /api/health          Liveness check
  POST /api/detect          ← PRIMARY: Upload image → run model → return result
  GET  /api/history         ← HISTORY: Return all past scans as JSON list
  GET  /api/history/<id>    Single scan record lookup
  DELETE /api/history/<id>  Delete one record
  DELETE /api/history       Wipe all records

HOW TO RUN
──────────
  python -m venv venv && source venv/bin/activate
  pip install -r requirements.txt
  python app.py
  # → http://localhost:5000
"""

import os
import sqlite3
import uuid
from datetime import datetime

from flask import Flask, request, jsonify, g
from flask_cors import CORS
from PIL import Image

# ── Real ML model ─────────────────────────────────────────────────
# predict_image() loads the Hugging Face ViT pipeline on first import
# and caches it as a module-level singleton.
#
# If model_helper.py is not present (e.g. you haven't installed the
# ML deps yet), the server falls back to the mock automatically.
# Remove the try/except and always import once you're ready for prod.
try:
    from model_helper import predict_image as _ml_predict
    _USE_REAL_MODEL = True
    print("[app] Real model loaded from model_helper.py")
except ImportError:
    _ml_predict    = None
    _USE_REAL_MODEL = False
    print("[app] model_helper not found — using mock predictions")


# ═══════════════════════════════════════════════════════════════════
#  App initialisation & config
# ═══════════════════════════════════════════════════════════════════

app = Flask(__name__)

# Allow requests from both common React dev-server ports.
# In production replace these with your real frontend origin(s).
CORS(app, resources={
    r"/api/*": {
        "origins": [
            "http://localhost:3000",   # Create React App
            "http://localhost:5173",   # Vite (used in this project)
        ]
    }
})

BASE_DIR    = os.path.dirname(os.path.abspath(__file__))
UPLOAD_DIR  = os.path.join(BASE_DIR, "uploads")   # saved image files
DATABASE    = os.path.join(BASE_DIR, "history.db") # SQLite file
ALLOWED_EXT = {"png", "jpg", "jpeg", "webp"}
MAX_FILE_MB = 10

os.makedirs(UPLOAD_DIR, exist_ok=True)


# ═══════════════════════════════════════════════════════════════════
#  SQLite helpers
# ═══════════════════════════════════════════════════════════════════

def get_db() -> sqlite3.Connection:
    """
    Return the per-request SQLite connection stored on Flask's g object.

    Using g ensures:
      • One connection per request (thread-safe)
      • Automatic cleanup via close_db() below
    """
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE, detect_types=sqlite3.PARSE_DECLTYPES)
        # row_factory lets us access columns by name: row["filename"]
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(exc=None):
    """Called automatically after every request to release the connection."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    """
    Create the scan_history table if it doesn't already exist.
    Called once at startup from __main__.

    Schema
    ──────
    id               TEXT  UUID primary key
    filename         TEXT  Original filename as supplied by the browser
    stored_filename  TEXT  UUID-based name used on disk (prevents collisions)
    status           TEXT  "Pending" → "Completed" | "Error"
    result           TEXT  "Real" | "AI-Generated"  (NULL until model runs)
    confidence_score REAL  0.0 – 100.0              (NULL until model runs)
    timestamp        TEXT  ISO-8601 UTC string e.g. "2025-06-01T10:22:05Z"
    """
    with app.app_context():
        db = get_db()
        db.execute("""
            CREATE TABLE IF NOT EXISTS scan_history (
                id               TEXT PRIMARY KEY,
                filename         TEXT NOT NULL,
                stored_filename  TEXT,
                status           TEXT NOT NULL DEFAULT 'Pending',
                result           TEXT,
                confidence_score REAL,
                timestamp        TEXT NOT NULL
            )
        """)
        db.commit()
    print(f"[DB] SQLite ready → {DATABASE}")


def row_to_dict(row: sqlite3.Row) -> dict:
    """
    Convert a sqlite3.Row to a plain dict for jsonify().
    Only expose fields the frontend needs — stored_filename stays server-side.
    """
    return {
        "id":               row["id"],
        "filename":         row["filename"],
        "status":           row["status"],
        "result":           row["result"],
        "confidence_score": row["confidence_score"],
        "timestamp":        row["timestamp"],
    }


# ═══════════════════════════════════════════════════════════════════
#  ML model dispatcher
# ═══════════════════════════════════════════════════════════════════

def run_model(image_path: str) -> dict:
    """
    Single entry-point called by the /api/detect route.

    Routing logic
    ─────────────
    • If model_helper.py was imported successfully (_USE_REAL_MODEL=True):
        → calls predict_image(image_path) from model_helper.py
          which runs the Hugging Face ViT pipeline and returns:
          {
            "result":           "Real" | "AI-Generated",
            "confidence_score": float,   # 0.0 – 100.0
            "summary":          str,     # one-sentence explanation
            "raw_scores":       dict,    # per-label probabilities
          }

    • If model_helper.py is missing or ML deps aren't installed
      (_USE_REAL_MODEL=False):
        → falls back to the mock (random result) so the server stays
          runnable during development without the large ML packages.

    The /api/detect route only reads "result" and "confidence_score"
    from this dict — "summary" and "raw_scores" are passed through as
    bonus fields in the JSON response for the frontend to display.

    Returns
    ───────
    dict — must always contain at minimum:
        {
          "result":           "Real" | "AI-Generated",
          "confidence_score": float 0.0 – 100.0,
        }
    Any extra keys are forwarded to the JSON response unchanged.
    """

    if _USE_REAL_MODEL:
        # ── Real inference path ───────────────────────────────────
        #
        # predict_image() is defined in model_helper.py.
        # It uses a module-level singleton pipeline so the model is
        # NOT reloaded on every request — it loads once at startup.
        #
        # Typical latency (CPU): 1 – 4 s depending on image size.
        # Typical latency (GPU): 0.1 – 0.5 s.
        #
        return _ml_predict(image_path)

    else:
        # ── Mock fallback path ────────────────────────────────────
        #
        # Used when model_helper.py is absent or ML deps not installed.
        # Identical to the original mock so existing tests still pass.
        #
        import time, random
        time.sleep(random.uniform(1.0, 2.0))
        confidence = round(random.uniform(52.0, 99.0), 2)
        result     = "AI-Generated" if random.random() < 0.6 else "Real"
        return {
            "result":           result,
            "confidence_score": confidence,
            "summary":          "[Mock] Install model_helper deps for real predictions.",
            "raw_scores":       {},
        }


# ═══════════════════════════════════════════════════════════════════
#  Upload utilities
# ═══════════════════════════════════════════════════════════════════

def allowed_extension(filename: str) -> bool:
    """True if the file's extension is in ALLOWED_EXT."""
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXT


def validate_image_bytes(path: str) -> bool:
    """
    Open the saved file with Pillow to confirm it is a real image,
    not a renamed script or binary disguised with an image extension.
    """
    try:
        with Image.open(path) as img:
            img.verify()   # raises if the file is corrupt or not an image
        return True
    except Exception:
        return False


def build_stored_filename(original: str) -> str:
    """
    Generate a UUID-based filename that:
      • Prevents path traversal (no user-controlled characters on disk)
      • Avoids filename collisions for concurrent uploads
      e.g.  profile.jpg  →  3f1abc29-...-4e8d.jpg
    """
    ext = original.rsplit(".", 1)[-1].lower() if "." in original else "bin"
    return f"{uuid.uuid4()}.{ext}"


# ═══════════════════════════════════════════════════════════════════
#  Route: GET /api/health
# ═══════════════════════════════════════════════════════════════════

@app.route("/api/health", methods=["GET"])
def health():
    """
    Liveness check.
    The frontend calls this to decide whether to show the offline banner.
    """
    return jsonify({"status": "ok", "message": "DeepFake Detector API is running"}), 200


# ═══════════════════════════════════════════════════════════════════
#  Route: POST /api/detect
# ═══════════════════════════════════════════════════════════════════

@app.route("/api/detect", methods=["POST"])
def detect():
    """
    PRIMARY DETECTION ENDPOINT
    ──────────────────────────
    Accepts a multipart/form-data POST with a single file field named "image".

    Frontend call (from src/api/client.js):
        const fd = new FormData();
        fd.append("image", file);           ← field name must be "image"
        fetch("/api/detect", { method: "POST", body: fd });

    Pipeline
    ────────
    1.  Validate the request  (field present? extension allowed? size OK?)
    2.  Save the file to disk with a UUID filename
    3.  Deep-validate the bytes with Pillow
    4.  INSERT a "Pending" record to SQLite
    5.  Run the ML model
    6.  UPDATE the record to "Completed" with result + confidence
    7.  Return the full record as JSON

    Success response (200):
        {
          "id":               "3f1abc29-...",
          "filename":         "photo.jpg",
          "status":           "Completed",
          "result":           "AI-Generated",
          "confidence_score": 87.34,
          "timestamp":        "2025-06-01T10:22:05Z"
        }

    Error responses:
        400  Missing or empty file field
        413  File exceeds MAX_FILE_MB
        415  Extension not in ALLOWED_EXT
        422  Bytes don't validate as a real image
        500  Model inference raised an exception
    """

    # ── Step 1: Validate the request ────────────────────────────────

    # The FormData field MUST be named "image" (matches fd.append("image", file) in the frontend)
    if "image" not in request.files:
        return jsonify({"error": 'No file field named "image" found in request'}), 400

    file = request.files["image"]

    if file.filename == "":
        return jsonify({"error": "No file was selected"}), 400

    if not allowed_extension(file.filename):
        return jsonify({
            "error": f"File type not allowed. Accepted: {', '.join(sorted(ALLOWED_EXT))}"
        }), 415

    # ── Step 2: Size check (without writing to disk first) ──────────
    # Seek to end to measure, then rewind before saving
    file.seek(0, 2)
    size_mb = file.tell() / (1024 * 1024)
    file.seek(0)

    if size_mb > MAX_FILE_MB:
        return jsonify({"error": f"File exceeds the {MAX_FILE_MB} MB limit"}), 413

    # ── Step 3: Save to disk with a safe UUID filename ───────────────
    stored_name = build_stored_filename(file.filename)
    save_path   = os.path.join(UPLOAD_DIR, stored_name)
    file.save(save_path)

    # ── Step 4: Deep-validate the saved bytes ────────────────────────
    if not validate_image_bytes(save_path):
        os.remove(save_path)   # clean up the rejected file
        return jsonify({"error": "The uploaded file is not a valid image"}), 422

    # ── Step 5: Insert a Pending record ─────────────────────────────
    #
    #   We write the record BEFORE running the model so that if the
    #   server crashes mid-inference the upload is still audited.
    #
    scan_id   = str(uuid.uuid4())
    timestamp = datetime.utcnow().isoformat(timespec="seconds") + "Z"

    db = get_db()
    db.execute(
        """
        INSERT INTO scan_history (id, filename, stored_filename, status, timestamp)
        VALUES (?, ?, ?, 'Pending', ?)
        """,
        (scan_id, file.filename, stored_name, timestamp),
    )
    db.commit()

    print(f"[DETECT] Scan {scan_id} pending — file: {file.filename}")

    # ── Step 6: Run the ML model ─────────────────────────────────────
    try:
        prediction = run_model(save_path)
        # prediction = { "result": "Real"|"AI-Generated", "confidence_score": float }

    except Exception as exc:
        # Mark the DB record as errored and return 500
        db.execute(
            "UPDATE scan_history SET status = 'Error' WHERE id = ?",
            (scan_id,),
        )
        db.commit()
        print(f"[DETECT] Model error for {scan_id}: {exc}")
        return jsonify({"error": f"Model inference failed: {exc}"}), 500

    # ── Step 7: Update the record with the model result ──────────────
    db.execute(
        """
        UPDATE scan_history
        SET    status = 'Completed',
               result = ?,
               confidence_score = ?
        WHERE  id = ?
        """,
        (prediction["result"], prediction["confidence_score"], scan_id),
    )
    db.commit()

    # ── Step 8: Fetch the final record and return it ─────────────────
    row = db.execute(
        "SELECT * FROM scan_history WHERE id = ?", (scan_id,)
    ).fetchone()

    print(
        f"[DETECT] Scan {scan_id} complete — "
        f"{prediction['result']} ({prediction['confidence_score']}%)"
    )

    # Build the response dict from the DB row …
    response_data = row_to_dict(row)

    # … then attach any extra fields the model returned.
    # "summary" is used by ReportPage.jsx to show a real explanation.
    # "raw_scores" can drive additional signal bars in the frontend.
    # Neither is stored in SQLite (add columns if you need persistence).
    if prediction.get("summary"):
        response_data["summary"] = prediction["summary"]
    if prediction.get("raw_scores"):
        response_data["raw_scores"] = prediction["raw_scores"]

    return jsonify(response_data), 200


# ═══════════════════════════════════════════════════════════════════
#  Route: GET /api/history
# ═══════════════════════════════════════════════════════════════════

@app.route("/api/history", methods=["GET"])
def get_history():
    """
    Returns all past scans from SQLite as a JSON list.

    Frontend call (from src/api/client.js):
        fetch("/api/history?limit=100&offset=0")

    Query params
    ────────────
    limit  (int, default 100, max 200)  — rows per page
    offset (int, default 0)             — rows to skip

    Response (200):
        {
          "total":   42,          ← total rows in DB (ignores limit/offset)
          "limit":   100,
          "offset":  0,
          "records": [            ← array of scan objects, newest first
            {
              "id":               "...",
              "filename":         "photo.jpg",
              "status":           "Completed",
              "result":           "AI-Generated",
              "confidence_score": 87.34,
              "timestamp":        "2025-06-01T10:22:05Z"
            },
            ...
          ]
        }
    """

    # Parse and validate pagination params
    try:
        limit  = min(int(request.args.get("limit",  100)), 200)
        offset = max(int(request.args.get("offset",   0)),   0)
    except ValueError:
        return jsonify({"error": "'limit' and 'offset' must be integers"}), 400

    db = get_db()

    # Fetch rows — newest first so the UI shows the latest scan at the top
    rows = db.execute(
        """
        SELECT *
        FROM   scan_history
        ORDER  BY timestamp DESC
        LIMIT  ? OFFSET ?
        """,
        (limit, offset),
    ).fetchall()

    # Separate COUNT query so the frontend knows the real total
    total = db.execute(
        "SELECT COUNT(*) FROM scan_history"
    ).fetchone()[0]

    return jsonify({
        "total":   total,
        "limit":   limit,
        "offset":  offset,
        "records": [row_to_dict(r) for r in rows],
    }), 200


# ═══════════════════════════════════════════════════════════════════
#  Route: GET /api/history/<scan_id>
# ═══════════════════════════════════════════════════════════════════

@app.route("/api/history/<scan_id>", methods=["GET"])
def get_scan(scan_id: str):
    """
    Fetch a single scan record by its UUID.

    Response (200):  same shape as one item in /api/history records[]
    Response (404):  { "error": "Scan not found" }
    """
    row = get_db().execute(
        "SELECT * FROM scan_history WHERE id = ?", (scan_id,)
    ).fetchone()

    if row is None:
        return jsonify({"error": "Scan not found"}), 404

    return jsonify(row_to_dict(row)), 200


# ═══════════════════════════════════════════════════════════════════
#  Route: DELETE /api/history/<scan_id>
# ═══════════════════════════════════════════════════════════════════

@app.route("/api/history/<scan_id>", methods=["DELETE"])
def delete_scan(scan_id: str):
    """
    Delete a single scan record.

    Frontend call (from src/api/client.js):
        fetch(`/api/history/${id}`, { method: "DELETE" })

    Response (200):  { "message": "Record deleted" }
    Response (404):  { "error": "Scan not found" }
    """
    db  = get_db()
    cur = db.execute(
        "DELETE FROM scan_history WHERE id = ?", (scan_id,)
    )
    db.commit()

    if cur.rowcount == 0:
        return jsonify({"error": "Scan not found"}), 404

    return jsonify({"message": "Record deleted"}), 200


# ═══════════════════════════════════════════════════════════════════
#  Route: DELETE /api/history  (wipe all)
# ═══════════════════════════════════════════════════════════════════

@app.route("/api/history", methods=["DELETE"])
def clear_history():
    """
    Delete ALL scan records. Use with caution.

    Response (200): { "message": "History cleared" }
    """
    db = get_db()
    db.execute("DELETE FROM scan_history")
    db.commit()
    return jsonify({"message": "History cleared"}), 200


# ═══════════════════════════════════════════════════════════════════
#  Entry point
# ═══════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    init_db()
    print("[API] DeepFake Detector running → http://localhost:5000")
    app.run(debug=True, host="0.0.0.0", port=5000)
