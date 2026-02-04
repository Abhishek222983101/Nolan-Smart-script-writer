"""
NOLAN - Tension Arc Model Training Script
==========================================
FOR TEAMMATE (RTX 4050 Machine)

This script fine-tunes DistilBERT on an emotion dataset to predict
"narrative tension" in text. The output is a score from 0 (calm) to 1 (intense).

RUNTIME: ~20-30 minutes on RTX 4050
OUTPUT: Saved model in ./model/ folder

HOW TO RUN:
-----------
1. Open terminal in this folder
2. Activate your Python environment
3. Run: python train_model.py
4. Wait for training to complete
5. Model will be saved to ./model/

WHAT THIS DOES:
---------------
- Downloads the "emotion" dataset from HuggingFace (automatic)
- Maps emotions to tension levels:
    - Low tension (0): joy, love, surprise
    - High tension (1): anger, fear, sadness
- Fine-tunes DistilBERT for 3 epochs
- Saves the trained model for use in the main app
"""

import os
import sys
import torch
from datetime import datetime

# Check for GPU
device = "cuda" if torch.cuda.is_available() else "cpu"
print(f"\n{'='*60}")
print(f"NOLAN Tension Model Trainer")
print(f"{'='*60}")
print(f"Device: {device}")
if device == "cuda":
    print(f"GPU: {torch.cuda.get_device_name(0)}")
    print(f"VRAM: {torch.cuda.get_device_properties(0).total_memory / 1e9:.1f} GB")
else:
    print("WARNING: No GPU detected. Training will be SLOW.")
    response = input("Continue anyway? (y/n): ")
    if response.lower() != 'y':
        sys.exit(0)
print(f"{'='*60}\n")

# Import after GPU check (these take time to load)
print("Loading libraries...")
from datasets import load_dataset
from transformers import (
    DistilBertTokenizer,
    DistilBertForSequenceClassification,
    Trainer,
    TrainingArguments,
    EarlyStoppingCallback
)
from sklearn.metrics import accuracy_score, f1_score
import numpy as np

# Configuration
MODEL_NAME = "distilbert-base-uncased"
OUTPUT_DIR = "./model"
EPOCHS = 3
BATCH_SIZE = 16  # Reduce if you get OOM errors
LEARNING_RATE = 2e-5
MAX_LENGTH = 128

# Emotion to tension mapping
# We convert 6 emotions into binary: low tension (0) vs high tension (1)
EMOTION_TO_TENSION = {
    0: 1,  # sadness -> high tension
    1: 0,  # joy -> low tension
    2: 0,  # love -> low tension
    3: 1,  # anger -> high tension
    4: 1,  # fear -> high tension
    5: 0,  # surprise -> low tension (can be good surprise)
}

def load_and_prepare_data():
    """Load emotion dataset and convert to tension labels."""
    print("\n[1/5] Loading emotion dataset from HuggingFace...")
    
    # This downloads automatically (~1.5MB)
    dataset = load_dataset("emotion")
    
    print(f"  Train samples: {len(dataset['train'])}")
    print(f"  Validation samples: {len(dataset['validation'])}")
    print(f"  Test samples: {len(dataset['test'])}")
    
    # Convert emotion labels to tension (0 = calm, 1 = intense)
    def convert_to_tension(example):
        example['label'] = EMOTION_TO_TENSION[example['label']]
        return example
    
    print("\n[2/5] Converting emotions to tension levels...")
    dataset = dataset.map(convert_to_tension)
    
    # Check class balance
    train_labels = dataset['train']['label']
    low_count = train_labels.count(0)
    high_count = train_labels.count(1)
    print(f"  Low tension samples: {low_count}")
    print(f"  High tension samples: {high_count}")
    
    return dataset

def tokenize_data(dataset, tokenizer):
    """Tokenize the text data."""
    print("\n[3/5] Tokenizing text data...")
    
    def tokenize(batch):
        return tokenizer(
            batch['text'],
            padding='max_length',
            truncation=True,
            max_length=MAX_LENGTH
        )
    
    tokenized = dataset.map(tokenize, batched=True)
    
    # Set format for PyTorch
    tokenized.set_format('torch', columns=['input_ids', 'attention_mask', 'label'])
    
    return tokenized

def compute_metrics(eval_pred):
    """Compute accuracy and F1 for evaluation."""
    predictions, labels = eval_pred
    predictions = np.argmax(predictions, axis=1)
    
    return {
        'accuracy': accuracy_score(labels, predictions),
        'f1': f1_score(labels, predictions, average='weighted')
    }

def train_model(tokenized_dataset, tokenizer):
    """Fine-tune DistilBERT."""
    print("\n[4/5] Setting up model and training...")
    
    # Load pre-trained model
    model = DistilBertForSequenceClassification.from_pretrained(
        MODEL_NAME,
        num_labels=2,  # Binary: low tension vs high tension
        id2label={0: "low_tension", 1: "high_tension"},
        label2id={"low_tension": 0, "high_tension": 1}
    )
    model.to(device)
    
    # Training arguments
    training_args = TrainingArguments(
        output_dir=OUTPUT_DIR,
        num_train_epochs=EPOCHS,
        per_device_train_batch_size=BATCH_SIZE,
        per_device_eval_batch_size=BATCH_SIZE,
        learning_rate=LEARNING_RATE,
        weight_decay=0.01,
        evaluation_strategy="epoch",
        save_strategy="epoch",
        load_best_model_at_end=True,
        metric_for_best_model="f1",
        logging_dir='./logs',
        logging_steps=100,
        report_to="none",  # Disable wandb
        fp16=torch.cuda.is_available(),  # Use mixed precision on GPU
    )
    
    # Create trainer
    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=tokenized_dataset['train'],
        eval_dataset=tokenized_dataset['validation'],
        tokenizer=tokenizer,
        compute_metrics=compute_metrics,
        callbacks=[EarlyStoppingCallback(early_stopping_patience=2)]
    )
    
    # Train!
    print("\n" + "="*60)
    print("TRAINING STARTED - This will take ~20-30 minutes")
    print("="*60 + "\n")
    
    start_time = datetime.now()
    trainer.train()
    end_time = datetime.now()
    
    print(f"\nTraining completed in: {end_time - start_time}")
    
    return trainer, model

def save_model(trainer, tokenizer):
    """Save the trained model."""
    print("\n[5/5] Saving model...")
    
    # Save model and tokenizer
    trainer.save_model(OUTPUT_DIR)
    tokenizer.save_pretrained(OUTPUT_DIR)
    
    # Create a simple info file
    with open(os.path.join(OUTPUT_DIR, "model_info.txt"), "w") as f:
        f.write("NOLAN Tension Model\n")
        f.write("="*40 + "\n")
        f.write(f"Base model: {MODEL_NAME}\n")
        f.write(f"Training epochs: {EPOCHS}\n")
        f.write(f"Trained on: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n")
        f.write("\nLabels:\n")
        f.write("  0 = low_tension (calm, peaceful)\n")
        f.write("  1 = high_tension (intense, dramatic)\n")
    
    print(f"\nModel saved to: {os.path.abspath(OUTPUT_DIR)}")

def test_model(model, tokenizer):
    """Quick test with sample sentences."""
    print("\n" + "="*60)
    print("TESTING MODEL")
    print("="*60)
    
    test_sentences = [
        "She smiled and hugged her friend warmly.",
        "The bomb would explode in thirty seconds.",
        "They sat by the lake watching the sunset.",
        "He pointed the gun at her head.",
        "The children laughed and played in the garden.",
        "She discovered the bloody knife hidden under the bed.",
    ]
    
    model.eval()
    
    for sentence in test_sentences:
        inputs = tokenizer(
            sentence,
            return_tensors="pt",
            truncation=True,
            max_length=MAX_LENGTH
        ).to(device)
        
        with torch.no_grad():
            outputs = model(**inputs)
            probs = torch.softmax(outputs.logits, dim=1)
            tension_score = probs[0][1].item()  # Probability of high tension
        
        bar = "#" * int(tension_score * 20)
        label = "HIGH" if tension_score > 0.5 else "LOW"
        print(f"\n\"{sentence[:50]}...\"")
        print(f"  Tension: [{bar:<20}] {tension_score:.2f} ({label})")

def main():
    try:
        # Step 1: Load data
        dataset = load_and_prepare_data()
        
        # Step 2: Load tokenizer
        print("\nLoading tokenizer...")
        tokenizer = DistilBertTokenizer.from_pretrained(MODEL_NAME)
        
        # Step 3: Tokenize data
        tokenized = tokenize_data(dataset, tokenizer)
        
        # Step 4: Train
        trainer, model = train_model(tokenized, tokenizer)
        
        # Step 5: Save
        save_model(trainer, tokenizer)
        
        # Step 6: Test
        test_model(model, tokenizer)
        
        print("\n" + "="*60)
        print("SUCCESS! Model is ready.")
        print("="*60)
        print("\nNEXT STEPS:")
        print("1. Copy the ./model/ folder to your teammate")
        print("2. Or push to GitHub so they can pull it")
        print("3. The main app will load this model automatically")
        print("="*60 + "\n")
        
    except KeyboardInterrupt:
        print("\n\nTraining cancelled by user.")
        sys.exit(1)
    except Exception as e:
        print(f"\n\nERROR: {e}")
        print("\nIf you see 'CUDA out of memory', try:")
        print("  1. Close other GPU applications")
        print("  2. Reduce BATCH_SIZE to 8 in this script")
        sys.exit(1)

if __name__ == "__main__":
    main()
