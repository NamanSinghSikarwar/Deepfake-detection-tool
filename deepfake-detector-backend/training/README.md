# VerifyAI — Model Fine-Tuning Guide

This folder contains everything you need to fix the model's mistakes
by training it on your own labeled images.

---

## Why fine-tune?

The base model (`umm-maybe/AI-image-detector`) was trained on a generic
dataset. It makes mistakes on:

- **Smooth GAN portraits** (high-quality Midjourney/SDXL faces with no obvious
  artifacts — model says Real)
- **Heavily-compressed real photos** (WhatsApp/screenshot JPEG compression
  creates noise patterns the model interprets as synthetic)
- **Sports/action photography** (motion blur + stadium crowds look statistically
  unusual to the ViT backbone)

Fine-tuning adds YOUR specific examples so the model learns the difference
between these edge cases on your data.

---

## Folder structure

```
training/
├── prepare_dataset.py       ← Step 1: check your data is ready
├── train_model.py           ← Step 2: fine-tune the model
├── requirements-train.txt   ← extra dependencies for training
├── data/
│   ├── real/                ← PUT REAL IMAGES HERE
│   └── ai_generated/        ← PUT AI-GENERATED IMAGES HERE
└── fine_tuned_model/        ← created automatically after training
    ├── config.json
    ├── model.safetensors
    └── eval_metrics.json    ← accuracy results
```

---

## Step-by-step

### Step 1 — Install training dependencies

```bash
cd deepfake-detector-backend
pip install -r requirements.txt                  # if not already done
pip install -r training/requirements-train.txt   # training extras
```

### Step 2 — Add labeled images

Copy images into the two data folders:

```
training/data/real/          ← photos you KNOW are real
training/data/ai_generated/  ← images you KNOW are AI-generated
```

**Minimum:** 30 images per class (60 total)
**Recommended:** 100+ per class (200+ total)
**Great accuracy:** 500+ per class

**What to add first (the images that failed):**

| Image | Correct label | Add to |
|---|---|---|
| AI portrait (showed REAL) | AI-Generated | `data/ai_generated/` |
| Messi photo (showed AI)   | Real         | `data/real/`         |
| Your GPU photo            | Real         | `data/real/`         |

**Free datasets to bulk up:**

| Source | Label | URL |
|---|---|---|
| ThisPersonDoesNotExist.com | AI-Generated | Right-click → Save image |
| Lexica.art (free plan) | AI-Generated | lexica.art |
| Your phone camera roll | Real | Export originals |
| Unsplash | Real | unsplash.com (download originals) |
| CIFAKE dataset (Kaggle) | Both | search "CIFAKE Kaggle" |

### Step 3 — Check your dataset

```bash
python training/prepare_dataset.py
```

Example output:
```
==========================================================
  VerifyAI — Dataset Preparation Check
==========================================================

  [REAL]          →  training/data/real
    Valid images : 87

  [AI-GENERATED]  →  training/data/ai_generated
    Valid images : 94

──────────────────────────────────────────────────────────
  Total usable images : 181
  Real                : 87
  AI-Generated        : 94

  ✓ Dataset looks good — ready to train!

  Next step:
    python training/train_model.py
```

### Step 4 — Fine-tune

```bash
python training/train_model.py
```

Training progress is printed after each epoch:

```
08:15:02  INFO  [1/5] Scanning labeled images…
08:15:02  INFO    REAL           : 87 images
08:15:02  INFO    AI-Generated   : 94 images
08:15:02  INFO    Split → Train: 144 images | Val: 37 images
08:15:03  INFO  [2/5] Loading base model…
08:15:12  INFO  [3/5] Applying freeze strategy…
08:15:12  INFO    top 4 of 12 layers unfrozen (8.3% of params trainable)
08:15:12  INFO  [4/5] Preprocessing images…
08:15:18  INFO  [5/5] Training for 5 epochs…

Epoch 1/5  loss: 0.6821  val_accuracy: 0.7568
Epoch 2/5  loss: 0.5134  val_accuracy: 0.8378
Epoch 3/5  loss: 0.3892  val_accuracy: 0.8919
Epoch 4/5  loss: 0.2901  val_accuracy: 0.9189
Epoch 5/5  loss: 0.2345  val_accuracy: 0.9459

Training complete!
Model saved → training/fine_tuned_model/
```

**Typical training times:**
| Hardware | 100 images | 200 images | 500 images |
|---|---|---|---|
| CPU (i5/i7) | ~8 min | ~18 min | ~45 min |
| GPU (RTX 3060) | ~1 min | ~2 min | ~5 min |

### Step 5 — Test the fine-tuned model

```bash
# Test on the images that were previously wrong
python training/train_model.py --test path/to/ai_portrait.jpg
python training/train_model.py --test path/to/messi_photo.jpg
```

Output:
```
Image: ai_portrait.jpg
Predictions:
  AI-Generated     91.20%  ████████████████████████████
  Real              8.80%  ██

Verdict: AI-GENERATED  (91.2% confidence)
```

### Step 6 — Model activates automatically

`model_helper.py` checks for `training/fine_tuned_model/config.json`
on every startup. Once training is done, **just restart Flask** — the
fine-tuned model is loaded automatically with no code changes needed:

```bash
python app.py
# [app] Real model loaded from model_helper.py
# [model_helper] Using fine-tuned local model: training/fine_tuned_model
```

---

## Iterative improvement

The model gets better every time you add more labeled images and retrain:

```
Round 1: 60 images   → ~80% accuracy
Round 2: 150 images  → ~90% accuracy
Round 3: 400 images  → ~95% accuracy
```

Each time you find a misclassified image in the app:
1. Save it to the correct folder in `training/data/`
2. Re-run `python training/train_model.py`
3. Restart Flask

---

## Hyper-parameter tuning

Edit the constants at the top of `train_model.py`:

| Variable | Default | When to change |
|---|---|---|
| `NUM_EPOCHS` | 5 | Increase to 8–10 if val accuracy is still rising |
| `LEARNING_RATE` | 3e-5 | Reduce to 1e-5 if accuracy oscillates |
| `TRAIN_BATCH_SIZE` | 8 | Reduce to 4 on low-RAM machines |
| `VAL_SPLIT` | 0.2 | Increase to 0.25 with 500+ images |
| `num_unfrozen_layers` | auto | Set to 6 or -1 with 300+ images/class |

---

## GPU setup (optional — 10× faster)

```bash
# Replace CPU torch with CUDA 12.1 build
pip install torch==2.3.1+cu121 torchvision==0.18.1+cu121 \
    --index-url https://download.pytorch.org/whl/cu121

# In train_model.py, the GPU is detected automatically (use_cuda = True)
# In model_helper.py, change device=-1 to device=0
```
