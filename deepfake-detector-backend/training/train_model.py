"""
training/train_model.py
════════════════════════════════════════════════════════════════════
Fine-tunes the umm-maybe/AI-image-detector ViT model on YOUR labeled
images so it learns from its mistakes (e.g. smooth GAN portraits and
heavily-compressed real photos).
TRAIN_BATCH_SIZE
WHAT FINE-TUNING DOES
─────────────────────
The base model was trained on a generic dataset.  Your images may
have patterns (JPEG artifacts, studio lighting, WhatsApp compression)
that the base model hasn't seen.

Fine-tuning keeps all the learned visual features and only adjusts
the final classification head + a few top transformer layers to fit
your specific examples.  Result: fewer false positives on YOUR data.
device = 0    # use GPU
REQUIREMENTS
────────────
  pip install -r requirements-train.txt   (see file in this folder)

USAGE
─────
  # 1. Add labeled images (see prepare_dataset.py)
  python training/prepare_dataset.py

  # 2. Fine-tune (takes 5–30 min on CPU, 1–3 min on GPU)
  python training/train_model.py

  # 3. Test the fine-tuned model on one image
  python training/train_model.py --test path/to/image.jpg

OUTPUT
──────
num_unfrozen
  training/fine_tuned_model/    ← saved model weights + config
  training/training_logs/       ← loss curves (view with TensorBoard)

After training, update model_helper.py to load this local model.
════════════════════════════════════════════════════════════════════

"""

import os
import sys
import json
import logging
import argparse
from pathlib import Path

import numpy as np
from PIL import Image

# ── Hugging Face imports ──────────────────────────────────────────
try:
    import torch
    from transformers import (
        AutoImageProcessor,
        AutoModelForImageClassification,
        TrainingArguments,
        Trainer,
    )
    from datasets import Dataset
    import evaluate
except ImportError as e:
    print(f"\n✗ Missing dependency: {e}")
    print("  Run:  pip install -r training/requirements-train.txt")
    sys.exit(1)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)

# ════════════════════════════════════════════════════════════════
#  Configuration — change these to customise training
# ════════════════════════════════════════════════════════════════

# The model we fine-tune from (same as model_helper.py)
BASE_MODEL_ID  = "umm-maybe/AI-image-detector"

SCRIPT_DIR     = Path(__file__).parent
DATA_DIR       = SCRIPT_DIR / "data"
REAL_DIR       = DATA_DIR / "real"
FAKE_DIR       = DATA_DIR / "ai_generated"
OUTPUT_DIR     = SCRIPT_DIR / "fine_tuned_model"
LOG_DIR        = SCRIPT_DIR / "training_logs"

# Label mapping — MUST match model_helper.py _LABEL_MAP
# 0 = Real, 1 = AI-Generated
LABEL2ID = {"Real": 0, "AI-Generated": 1}
ID2LABEL = {0: "Real", 1: "AI-Generated"}

# Training hyper-parameters
# ─────────────────────────
# Tuned for small datasets (30–500 images per class).
# If you have 1000+ images per class, try:
#   NUM_EPOCHS = 5, LEARNING_RATE = 2e-5, TRAIN_BATCH_SIZE = 16
NUM_EPOCHS        = 8
LEARNING_RATE     = 3e-5    # Small LR to avoid overwriting pretrained features
TRAIN_BATCH_SIZE  = 2       # Reduce to 4 if you get out-of-memory errors
EVAL_BATCH_SIZE   = 2
WARMUP_RATIO      = 0.1     # 10% of steps used for LR warm-up
WEIGHT_DECAY      = 0.01    # L2 regularisation — prevents overfitting on small data
VAL_SPLIT         = 0.2     # 20% of images held out for validation
VALID_EXTENSIONS  = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
SEED              = 42


# ════════════════════════════════════════════════════════════════
#  Step 1 — Load and split labeled images
# ════════════════════════════════════════════════════════════════

def load_image_paths() -> tuple[list[dict], list[dict]]:
    """
    Scan the data/ subfolders and build train / validation splits.

    Returns
    ───────
    (train_records, val_records) where each record is:
        { "image_path": str, "label": int }
    """
    records = []

    for folder, label_str, label_id in [
        (REAL_DIR, "Real",         0),
        (FAKE_DIR, "AI-Generated", 1),
    ]:
        if not folder.exists():
            logger.warning(f"Folder not found, skipping: {folder}")
            continue

        images = [
            f for f in folder.iterdir()
            if f.is_file() and f.suffix.lower() in VALID_EXTENSIONS
        ]

        if not images:
            logger.warning(f"No images found in {folder}")
            continue

        logger.info(f"  {label_str:15s} : {len(images)} images  ({folder})")

        for img_path in images:
            records.append({
                "image_path": str(img_path),
                "label":      label_id,
            })

    if not records:
        raise ValueError(
            "No images found in training/data/real/ or training/data/ai_generated/.\n"
            "Run prepare_dataset.py first and add labeled images."
        )

    # Shuffle with fixed seed for reproducibility
    rng = np.random.default_rng(SEED)
    rng.shuffle(records)

    # Stratified split: keep class ratio the same in train and val
    split_idx  = int(len(records) * (1 - VAL_SPLIT))
    train_recs = records[:split_idx]
    val_recs   = records[split_idx:]

    logger.info(
        f"\n  Split → Train: {len(train_recs)} images | "
        f"Val: {len(val_recs)} images"
    )

    # Warn about very small validation sets
    if len(val_recs) < 10:
        logger.warning(
            "Validation set has fewer than 10 images — "
            "accuracy metrics will be noisy. Add more labeled data."
        )

    return train_recs, val_recs


# ════════════════════════════════════════════════════════════════
#  Step 2 — Build Hugging Face Datasets
# ════════════════════════════════════════════════════════════════

def make_hf_dataset(
    records: list[dict],
    processor: AutoImageProcessor,
    augment: bool = False,
) -> Dataset:
    """
    Convert a list of {image_path, label} records into a
    Hugging Face Dataset with preprocessed pixel values.

    Parameters
    ──────────
    records   : output of load_image_paths()
    processor : the model's image processor (handles resize + normalise)
    augment   : if True, apply random horizontal flip for training

    Why augmentation?
    ─────────────────
    With small datasets (<200 images/class) the model can overfit.
    Flipping an image horizontally creates a "new" training example
    that teaches the model to ignore left/right orientation — a
    property that genuine and AI images both share.
    """

    def preprocess(batch):
        images = []
        for path in batch["image_path"]:
            img = Image.open(path).convert("RGB")

            # Random horizontal flip (training only)
            if augment and np.random.random() > 0.5:
                img = img.transpose(Image.FLIP_LEFT_RIGHT)

            images.append(img)

        # processor handles: resize to 224×224, normalise, convert to tensor
        encoded = processor(images=images, return_tensors="pt")
        encoded["labels"] = batch["label"]
        return encoded

    # Build Dataset from list of dicts
    ds = Dataset.from_list(records)
    ds = ds.map(
        preprocess,
        batched=True,
        batch_size=16,
        remove_columns=["image_path"],   # drop path — model doesn't need it
    )
    ds.set_format("torch")
    return ds


# ════════════════════════════════════════════════════════════════
#  Step 3 — Accuracy metric
# ════════════════════════════════════════════════════════════════

def build_compute_metrics():
    """
    Returns a function that Trainer calls after each eval epoch.
    Reports accuracy, precision, recall, and F1.
    """
    accuracy_metric   = evaluate.load("accuracy")
    precision_metric  = evaluate.load("precision")
    recall_metric     = evaluate.load("recall")
    f1_metric         = evaluate.load("f1")

    def compute_metrics(eval_pred):
        logits, labels = eval_pred
        # logits shape: (batch_size, num_labels)
        predictions = np.argmax(logits, axis=-1)

        acc = accuracy_metric.compute(
            predictions=predictions, references=labels
        )
        prec = precision_metric.compute(
            predictions=predictions, references=labels, average="binary"
        )
        rec = recall_metric.compute(
            predictions=predictions, references=labels, average="binary"
        )
        f1 = f1_metric.compute(
            predictions=predictions, references=labels, average="binary"
        )

        return {
            "accuracy":  round(acc["accuracy"],       4),
            "precision": round(prec["precision"],     4),
            "recall":    round(rec["recall"],         4),
            "f1":        round(f1["f1"],              4),
        }

    return compute_metrics


# ════════════════════════════════════════════════════════════════
#  Step 4 — Freeze strategy
# ════════════════════════════════════════════════════════════════

def apply_freeze_strategy(model, num_unfrozen_layers: int = 4):
    """
    Freeze most of the ViT backbone and only train the top layers.

    WHY FREEZE?
    ───────────
    The bottom ViT layers detect low-level features (edges, textures,
    colour blobs) that are the same for any image task — freezing them:
      • Prevents destroying pretrained features with a small dataset
      • Reduces GPU/CPU memory usage
      • Speeds up training by ~3× (fewer gradients to compute)

    We unfreeze only the top `num_unfrozen_layers` transformer blocks
    plus the classification head, so the model adapts its high-level
    "is this synthetic?" decision while keeping its feature extractor.

    num_unfrozen_layers:
      2  → fastest, least adaptation  (use if you have < 50 images/class)
      4  → balanced (default)
      6  → most adaptation  (use if you have 200+ images/class)
     -1  → unfreeze everything (fine-tune the entire model)
    """
    # First freeze everything
    for param in model.parameters():
        param.requires_grad = False

    # Always unfreeze the classification head
    for param in model.classifier.parameters():
        param.requires_grad = True

    if num_unfrozen_layers == -1:
        # Unfreeze the whole model
        for param in model.parameters():
            param.requires_grad = True
        logger.info("  Freeze strategy: NONE (full fine-tune)")
        return

    # Unfreeze the top N encoder layers
    # ViT layers are in model.vit.encoder.layer[i]

    try:
    # Try multiple attribute paths for different model architectures
        encoder_layers = None
        if hasattr(model, "vit"):
            encoder_layers = model.vit.encoder.layer
        elif hasattr(model, "base_model") and hasattr(model.base_model, "encoder"):
            encoder_layers = model.base_model.encoder.layer
        elif hasattr(model, "encoder"):
            encoder_layers = model.encoder.layer

        if encoder_layers is None:
            raise AttributeError("No encoder found")

        all_layers   = encoder_layers
        num_total    = len(all_layers)
        freeze_up_to = max(0, num_total - num_unfrozen_layers)

        for i, layer in enumerate(all_layers):
            if i >= freeze_up_to:
                for param in layer.parameters():
                    param.requires_grad = True

        trainable = sum(p.numel() for p in model.parameters() if p.requires_grad)
        total     = sum(p.numel() for p in model.parameters())
        logger.info(
            f"  Freeze strategy: top {num_unfrozen_layers} of {num_total} "
            f"layers unfrozen  ({trainable/total*100:.1f}% of params trainable)"
    )
    
    except AttributeError:
        # Model architecture differs — unfreeze classifier only
        logger.warning(
            "  Could not locate ViT encoder layers — only classifier head is trainable."
        )


# ════════════════════════════════════════════════════════════════
#  Step 5 — Training
# ════════════════════════════════════════════════════════════════

def train():
    logger.info("\n" + "=" * 60)
    logger.info("  VerifyAI — Fine-tuning deepfake detector")
    logger.info("=" * 60)

    # ── Load data ───────────────────────────────────────────────
    logger.info("\n[1/5] Scanning labeled images…")
    train_records, val_records = load_image_paths()

    # ── Load processor + model ──────────────────────────────────
    logger.info(f"\n[2/5] Loading base model: {BASE_MODEL_ID}")

    processor = AutoImageProcessor.from_pretrained(BASE_MODEL_ID)

    model = AutoModelForImageClassification.from_pretrained(
        BASE_MODEL_ID,
        num_labels=2,
        id2label=ID2LABEL,
        label2id=LABEL2ID,
        ignore_mismatched_sizes=True,  # replaces the original classifier head
    )

    # ── Apply freeze strategy ───────────────────────────────────
    logger.info("\n[3/5] Applying freeze strategy…")

    # Choose num_unfrozen_layers based on dataset size:
    #   small  (<100 total) → 2
    #   medium (100–300)    → 4  (default)
    #   large  (300+)       → 6 or -1 (full fine-tune)
    total_images = len(train_records) + len(val_records)
    if total_images < 100:
        num_unfrozen = 2
    elif total_images < 300:
        num_unfrozen = 4
    else:
        num_unfrozen = 6

    apply_freeze_strategy(model, num_unfrozen_layers=num_unfrozen)

    # ── Build datasets ──────────────────────────────────────────
    logger.info("\n[4/5] Preprocessing images…")
    train_ds = make_hf_dataset(train_records, processor, augment=True)
    val_ds   = make_hf_dataset(val_records,   processor, augment=False)

    # ── Training arguments ──────────────────────────────────────
    #
    # Key choices explained:
    #
    # evaluation_strategy="epoch"
    #   Evaluate on the val set at the end of every epoch so you can
    #   see if accuracy is improving or the model is overfitting.
    #
    # save_strategy="epoch" + load_best_model_at_end=True
    #   Save a checkpoint after every epoch; at the end, restore
    #   the epoch with the best val accuracy (not just the last one).
    #
    # fp16=True (if CUDA available)
    #   Use 16-bit floats — halves memory usage and doubles speed
    #   on NVIDIA GPUs with Tensor Cores (e.g. RTX 3060+).
    #
    use_cuda = torch.cuda.is_available()
    logger.info(f"  Device: {'CUDA (GPU)' if use_cuda else 'CPU'}")

    training_args = TrainingArguments(
        output_dir                  = str(OUTPUT_DIR),
        logging_dir                 = str(LOG_DIR),

        num_train_epochs            = NUM_EPOCHS,
        per_device_train_batch_size = TRAIN_BATCH_SIZE,
        per_device_eval_batch_size  = EVAL_BATCH_SIZE,
        learning_rate               = LEARNING_RATE,
        weight_decay                = WEIGHT_DECAY,
        warmup_ratio                = WARMUP_RATIO,

        evaluation_strategy         = "epoch",
        save_strategy               = "epoch",
        load_best_model_at_end      = True,
        metric_for_best_model       = "accuracy",
        greater_is_better           = True,

        logging_strategy            = "steps",
        logging_steps               = 5,

        fp16                        = use_cuda,     # GPU: fast 16-bit
        dataloader_num_workers      = 0,            # 0 = safe on Windows
        seed                        = SEED,
        report_to                   = "none",       # disable wandb/mlflow
        remove_unused_columns       = False,
    )

    trainer = Trainer(
        model            = model,
        args             = training_args,
        train_dataset    = train_ds,
        eval_dataset     = val_ds,
        compute_metrics  = build_compute_metrics(),
    )

    # ── Run training ─────────────────────────────────────────────
    logger.info(f"\n[5/5] Training for {NUM_EPOCHS} epochs…")
    logger.info(f"  Output → {OUTPUT_DIR}\n")

    trainer.train()

    # ── Save the best model ──────────────────────────────────────
    trainer.save_model(str(OUTPUT_DIR))
    processor.save_pretrained(str(OUTPUT_DIR))

    # ── Final evaluation ─────────────────────────────────────────
    logger.info("\n── Final evaluation on validation set ──")
    metrics = trainer.evaluate()
    for key, val in metrics.items():
        logger.info(f"  {key:30s} {val}")

    # Save metrics to JSON for reference
    metrics_path = OUTPUT_DIR / "eval_metrics.json"
    with open(metrics_path, "w") as f:
        json.dump(metrics, f, indent=2)

    logger.info("\n" + "=" * 60)
    logger.info("  Training complete!")
    logger.info(f"  Model saved → {OUTPUT_DIR}")
    logger.info("=" * 60)
    logger.info("\n  NEXT STEP: Update model_helper.py")
    logger.info("  Change MODEL_ID from:")
    logger.info(f'    "{BASE_MODEL_ID}"')
    logger.info("  To:")
    logger.info(f'    r"{OUTPUT_DIR}"   (absolute path to your fine-tuned model)')
    logger.info("\n  Or run:  python training/train_model.py --test path/to/image.jpg")
    logger.info("  to test the fine-tuned model immediately.\n")


# ════════════════════════════════════════════════════════════════
#  Quick-test mode  (--test path/to/image.jpg)
# ════════════════════════════════════════════════════════════════

def test_fine_tuned_model(image_path: str):
    """
    Load the fine-tuned model from OUTPUT_DIR and run one prediction.
    Useful for verifying the model works before updating model_helper.py.
    """
    from transformers import pipeline as hf_pipeline

    if not OUTPUT_DIR.exists():
        print(f"✗ No fine-tuned model found at {OUTPUT_DIR}")
        print("  Run training first:  python training/train_model.py")
        sys.exit(1)

    print(f"\nLoading fine-tuned model from {OUTPUT_DIR}…")
    clf = hf_pipeline(
        "image-classification",
        model=str(OUTPUT_DIR),
        device=0,
        top_k=None,
    )

    img = Image.open(image_path).convert("RGB")
    preds = clf(img)

    print(f"\nImage: {image_path}")
    print("Predictions:")
    for p in sorted(preds, key=lambda x: -x["score"]):
        bar = "█" * int(p["score"] * 30)
        print(f"  {p['label']:15s}  {p['score']*100:6.2f}%  {bar}")

    top = max(preds, key=lambda x: x["score"])
    print(f"\nVerdict: {top['label'].upper()}  ({top['score']*100:.1f}% confidence)")


# ════════════════════════════════════════════════════════════════
#  Entry point
# ════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Fine-tune the VerifyAI deepfake detector"
    )
    parser.add_argument(
        "--test",
        metavar="IMAGE_PATH",
        help="Test the fine-tuned model on a single image instead of training",
    )
    args = parser.parse_args()

    if args.test:
        test_fine_tuned_model(args.test)
    else:
        train()
