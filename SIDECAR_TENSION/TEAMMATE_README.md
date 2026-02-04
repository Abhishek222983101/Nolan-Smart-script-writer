# TEAMMATE TRAINING INSTRUCTIONS
## Tension Arc Model for NOLAN

You're training the "sidecar" ML model that powers the real-time tension chart.
This runs on YOUR machine (RTX 4050) while the main app is developed.

---

## WHAT YOU'RE BUILDING

A fine-tuned DistilBERT that reads sentences and scores them:
- **0.0** = Calm (peaceful scene, happy dialogue)
- **1.0** = Intense (action, conflict, danger)

This creates a "heartbeat" chart showing the story's emotional arc.

---

## STEP-BY-STEP INSTRUCTIONS

### Step 1: Open Terminal
Open Command Prompt or PowerShell in this folder:
```
cd C:\path\to\nolan-scriptwriter\SIDECAR_TENSION
```

### Step 2: Create Virtual Environment (if not done)
```bash
python -m venv venv
.\venv\Scripts\activate
```

### Step 3: Install Dependencies
```bash
pip install -r requirements_training.txt
```

### Step 4: Run Training
```bash
python train_model.py
```

### Step 5: Wait (~20-30 minutes)
You'll see progress like:
```
[1/5] Loading emotion dataset from HuggingFace...
[2/5] Converting emotions to tension levels...
[3/5] Tokenizing text data...
[4/5] Setting up model and training...
TRAINING STARTED - This will take ~20-30 minutes
...
Epoch 1/3: 100%|████████| 1000/1000 [08:32<00:00]
...
```

### Step 6: Verify Success
When done, you'll see test output:
```
"She smiled and hugged her friend warmly."
  Tension: [####                ] 0.21 (LOW)

"The bomb would explode in thirty seconds."
  Tension: [##################  ] 0.89 (HIGH)
```

### Step 7: The Model is Ready!
Files saved in `./model/` folder:
- `config.json`
- `model.safetensors`
- `tokenizer.json`
- etc.

---

## AFTER TRAINING

1. **Push to GitHub:**
   ```bash
   git add model/
   git commit -m "Add trained tension model"
   git push
   ```

2. **Or share the folder directly** (if model is too big for git):
   - Zip the `model/` folder
   - Send via Google Drive / Discord

---

## TROUBLESHOOTING

### "CUDA out of memory"
1. Close Chrome and other apps
2. Open `train_model.py` and change `BATCH_SIZE = 16` to `BATCH_SIZE = 8`
3. Run again

### "No module named torch"
```bash
pip install torch --index-url https://download.pytorch.org/whl/cu118
```

### Training is very slow
Make sure you see "Device: cuda" at the start. If it says "cpu", PyTorch isn't using your GPU.

---

## TIME ESTIMATE

| Step | Time |
|------|------|
| Install dependencies | 5 min |
| Download dataset | 1 min |
| Training | 20-30 min |
| **Total** | ~30-35 min |

You can do other things while it trains. Just don't close the terminal.

---

## WHAT HAPPENS NEXT

Once the model is trained:
1. Main app loads it from `SIDECAR_TENSION/model/`
2. Every sentence gets a tension score
3. Frontend shows a real-time line chart

This is your contribution to the "Model Training" judging criteria!
