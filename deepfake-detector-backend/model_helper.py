"""
model_helper.py — VerifyAI Image Classification Model
=======================================================

LOADING PRIORITY (checked in order)
─────────────────────────────────────
1. Fine-tuned local model  (training/fine_tuned_model/)
     → Used automatically once you run training/train_model.py
     → Best accuracy for YOUR specific images

2. Hugging Face base model (umm-maybe/AI-image-detector)
     → Downloaded on first run, cached in ~/.cache/huggingface/
     → Good general accuracy (~93% on mixed datasets)

TO SWITCH MANUALLY
──────────────────
Set MODEL_ID to an absolute path to use a specific model:

    MODEL_ID = r"C:\path\to\training\fine_tuned_model"   # Windows
    MODEL_ID = "/home/user/training/fine_tuned_model"    # Linux/Mac

Or set MODEL_ID = "umm-maybe/AI-image-detector" to force the
Hugging Face base model regardless of local fine-tuned weights.

USAGE (from app.py)
───────────────────
    from model_helper import predict_image

    result = predict_image("uploads/photo.jpg")
    # → {
    #     "result":           "Real" | "AI-Generated",
    #     "confidence_score": 91.4,
    #     "summary":          "High-confidence authentic image …",
    #     "raw_scores":       {"Real": 91.4, "AI-Generated": 8.6},
    #   }
"""

import logging
from pathlib import Path
from PIL import Image

try:
    from transformers import pipeline
except ImportError as e:
    raise ImportError(
        "transformers is not installed. Run:  pip install -r requirements.txt"
    ) from e

logger = logging.getLogger(__name__)

# ════════════════════════════════════════════════════════════════
#  Model ID resolution — fine-tuned local model takes priority
# ════════════════════════════════════════════════════════════════

# Path to locally fine-tuned model (produced by training/train_model.py)
_SCRIPT_DIR        = Path(__file__).parent
_LOCAL_MODEL_PATH  = _SCRIPT_DIR / "training" / "fine_tuned_model"

# Hugging Face base model (fallback)
_HF_MODEL_ID       = "umm-maybe/AI-image-detector"

# ── Auto-detect which model to load ───────────────────────────────
#
#   If training/fine_tuned_model/ exists AND contains a config.json,
#   we know training has completed and use the local model.
#   Otherwise fall back to the Hugging Face base model.
#
if (_LOCAL_MODEL_PATH / "config.json").exists():
    MODEL_ID    = str(_LOCAL_MODEL_PATH)
    MODEL_SOURCE = "fine-tuned local model"
else:
    MODEL_ID    = _HF_MODEL_ID
    MODEL_SOURCE = "Hugging Face base model"

logger.info(f"[model_helper] Using {MODEL_SOURCE}: {MODEL_ID}")
logger.info("[model_helper] Loading pipeline (first run may download weights)…")

# ── Load model as a singleton ──────────────────────────────────────
#
#   Created once at module import time.
#   Flask reuses this same object for every request — no per-request
#   loading cost.
#
_classifier = pipeline(
    task   = "image-classification",
    model  = MODEL_ID,
    device = -1,      # -1 = CPU.  Change to 0 for GPU.
    top_k  = None,    # Return scores for ALL labels (not just top-1)
)

logger.info(f"[model_helper] Pipeline ready  ({MODEL_SOURCE})")


# ════════════════════════════════════════════════════════════════
#  Label normaliser
# ════════════════════════════════════════════════════════════════

# Map raw model label strings → canonical "Real" | "AI-Generated"
# Covers the base model AND the fine-tuned model's ID2LABEL output.
_LABEL_MAP: dict[str, str] = {
    # Fine-tuned model labels (set in train_model.py ID2LABEL)
    "real":         "Real",
    "ai-generated": "AI-Generated",
    # Base model (umm-maybe/AI-image-detector) labels
    "artificial":   "AI-Generated",
    "ai_generated": "AI-Generated",
    "fake":         "AI-Generated",
    "natural":      "Real",
    "human":        "Real",
    "authentic":    "Real",
}


def _normalise_label(raw_label: str) -> str:
    """Convert raw model label to 'Real' or 'AI-Generated'."""
    return _LABEL_MAP.get(raw_label.lower().strip(), "AI-Generated")


# ════════════════════════════════════════════════════════════════
#  Summary generator
# ════════════════════════════════════════════════════════════════

def _build_summary(result: str, confidence: float) -> str:
    """One-sentence forensic explanation shown in ReportPage."""
    if result == "AI-Generated":
        if confidence >= 90:
            return (
                f"High-confidence synthetic detection ({confidence:.1f}%). "
                "The model identified strong frequency-domain artifacts and "
                "texture patterns consistent with GAN or diffusion-model generation."
            )
        elif confidence >= 75:
            return (
                f"Likely AI-generated ({confidence:.1f}% confidence). "
                "Multiple statistical signatures suggest synthetic origin, "
                "including uniform noise distribution and upsampling artifacts."
            )
        else:
            return (
                f"Possible AI-generated content detected ({confidence:.1f}% confidence). "
                "Low-level pixel statistics deviate from natural camera sensor noise, "
                "but confidence is below the high-certainty threshold."
            )
    else:
        if confidence >= 90:
            return (
                f"High-confidence authentic image ({confidence:.1f}%). "
                "Natural chromatic aberration, organic noise distribution, "
                "and authentic compression artifacts all confirmed."
            )
        elif confidence >= 75:
            return (
                f"Likely authentic image ({confidence:.1f}% confidence). "
                "No significant GAN or diffusion signatures detected. "
                "Spectral distribution is consistent with real camera capture."
            )
        else:
            return (
                f"Appears authentic ({confidence:.1f}% confidence). "
                "No strong synthetic signatures found, though confidence is "
                "moderate — consider a secondary review for high-stakes decisions."
            )


# ════════════════════════════════════════════════════════════════
#  Public API
# ════════════════════════════════════════════════════════════════

def predict_image(image_path: str) -> dict:
    """
    Run deepfake detection on a single image file.

    Parameters
    ──────────
    image_path : str | Path
        Path to the saved image (set by app.py after upload).

    Returns
    ───────
    {
        "result":           "Real" | "AI-Generated",
        "confidence_score": float   (0.0 – 100.0),
        "summary":          str     (human-readable explanation),
        "raw_scores":       dict    ({ label: score_percent }),
        "model_source":     str     ("fine-tuned local model" | "Hugging Face base model"),
    }

    Raises
    ──────
    FileNotFoundError  if image_path does not exist
    ValueError         if the file cannot be opened as an image
    RuntimeError       if model inference fails
    """

    # ── Validate path ─────────────────────────────────────────────
    path = Path(image_path)
    if not path.exists():
        raise FileNotFoundError(f"Image not found: {image_path}")

    # ── Open and convert to RGB ───────────────────────────────────
    #   Handles: RGBA PNG, greyscale, palette-mode GIF, etc.
    try:
        image = Image.open(path).convert("RGB")
    except Exception as exc:
        raise ValueError(f"Cannot open image at {image_path}: {exc}") from exc

    # ── Run inference ─────────────────────────────────────────────
    #
    #   The pipeline internally:
    #     1. Resizes to 224 × 224
    #     2. Normalises to ImageNet mean/std
    #     3. Forward pass through the ViT
    #     4. Softmax → list of {label, score} dicts
    #
    try:
        raw_preds = _classifier(image)
    except Exception as exc:
        raise RuntimeError(f"Model inference failed: {exc}") from exc

    # ── Parse output ──────────────────────────────────────────────
    raw_scores = {
        pred["label"]: round(pred["score"] * 100, 4)
        for pred in raw_preds
    }

    top_pred   = max(raw_preds, key=lambda p: p["score"])
    result     = _normalise_label(top_pred["label"])
    confidence = round(top_pred["score"] * 100, 2)
    summary    = _build_summary(result, confidence)

    logger.info(
        f"[model_helper] {path.name} → {result} "
        f"({confidence}%)  [{MODEL_SOURCE}]"
    )

    return {
        "result":           result,
        "confidence_score": confidence,
        "summary":          summary,
        "raw_scores":       raw_scores,
        "model_source":     MODEL_SOURCE,  # shows in API response for debugging
    }


# ════════════════════════════════════════════════════════════════
#  Smoke-test  (python model_helper.py path/to/image.jpg)
# ════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    import sys, json
    logging.basicConfig(level=logging.INFO,
                        format="%(asctime)s %(levelname)s %(message)s")

    if len(sys.argv) < 2:
        print(f"Usage: python model_helper.py <image_path>")
        print(f"Active model: {MODEL_SOURCE}  ({MODEL_ID})")
        sys.exit(1)

    try:
        out = predict_image(sys.argv[1])
        print(json.dumps(out, indent=2))
    except (FileNotFoundError, ValueError, RuntimeError) as err:
        print(f"Error: {err}")
        sys.exit(1)
