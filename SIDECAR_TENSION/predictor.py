"""
SIDECAR: Tension Predictor
===========================

Loads the fine-tuned tension model and predicts scores.
"""

import os
from typing import Optional, List

# Try to import torch and transformers
try:
    import torch
    from transformers import DistilBertTokenizer, DistilBertForSequenceClassification
    HAS_TORCH = True
except ImportError:
    HAS_TORCH = False
    print("WARNING: PyTorch/Transformers not installed. Tension model unavailable.")


class TensionPredictor:
    """
    Predicts narrative tension scores using fine-tuned DistilBERT.
    """
    
    def __init__(self, model_path: str):
        """
        Initialize the predictor.
        
        Args:
            model_path: Path to the trained model directory
        """
        self.model_path = model_path
        self.model = None
        self.tokenizer = None
        self.device = "cpu"
        
        if HAS_TORCH:
            self.device = "cuda" if torch.cuda.is_available() else "cpu"
            self._load_model()
    
    def _load_model(self):
        """Load the trained model."""
        if not os.path.exists(self.model_path):
            print(f"Tension model not found at {self.model_path}")
            return
        
        try:
            self.tokenizer = DistilBertTokenizer.from_pretrained(self.model_path)
            self.model = DistilBertForSequenceClassification.from_pretrained(self.model_path)
            self.model.to(self.device)
            self.model.eval()
            print(f"Tension model loaded from {self.model_path}")
        except Exception as e:
            print(f"Failed to load tension model: {e}")
    
    def predict(self, text: str) -> float:
        """
        Predict tension score for text.
        
        Args:
            text: Text to analyze
            
        Returns:
            Float from 0 (calm) to 1 (intense)
        """
        if self.model is None or self.tokenizer is None:
            # Return mock score based on keywords
            return self._mock_predict(text)
        
        try:
            inputs = self.tokenizer(
                text,
                return_tensors="pt",
                truncation=True,
                max_length=128
            ).to(self.device)
            
            with torch.no_grad():
                outputs = self.model(**inputs)
                probs = torch.softmax(outputs.logits, dim=1)
                # Index 1 is "high tension"
                tension_score = probs[0][1].item()
            
            return round(tension_score, 3)
        except Exception as e:
            print(f"Tension prediction error: {e}")
            return 0.5
    
    def predict_batch(self, texts: List[str]) -> List[float]:
        """Predict tension for multiple texts."""
        return [self.predict(text) for text in texts]
    
    def predict_sentences(self, text: str) -> List[dict]:
        """
        Predict tension for each sentence in text.
        
        Returns list of {sentence, score} objects.
        """
        # Simple sentence splitting
        sentences = []
        for sep in ['. ', '! ', '? ']:
            text = text.replace(sep, sep + '|||')
        
        raw_sentences = text.split('|||')
        
        results = []
        for sentence in raw_sentences:
            sentence = sentence.strip()
            if sentence:
                score = self.predict(sentence)
                results.append({
                    "sentence": sentence,
                    "score": score,
                    "label": "high" if score > 0.5 else "low"
                })
        
        return results
    
    def _mock_predict(self, text: str) -> float:
        """Mock prediction using keywords."""
        text_lower = text.lower()
        
        # High tension keywords
        high_tension = [
            "explosion", "bomb", "die", "death", "kill", "blood",
            "scream", "danger", "fear", "terror", "gun", "weapon",
            "attack", "fight", "war", "escape", "chase", "threat"
        ]
        
        # Low tension keywords
        low_tension = [
            "smile", "laugh", "happy", "peace", "calm", "gentle",
            "love", "kiss", "hug", "friend", "beautiful", "sunset"
        ]
        
        high_count = sum(1 for word in high_tension if word in text_lower)
        low_count = sum(1 for word in low_tension if word in text_lower)
        
        if high_count > low_count:
            return min(0.5 + (high_count * 0.15), 0.95)
        elif low_count > high_count:
            return max(0.5 - (low_count * 0.15), 0.05)
        else:
            return 0.5
    
    def is_available(self) -> bool:
        """Check if the model is loaded."""
        return self.model is not None


# Quick test
if __name__ == "__main__":
    print("\n" + "="*50)
    print("SIDECAR TEST: Tension Predictor")
    print("="*50)
    
    predictor = TensionPredictor("./model")
    
    test_sentences = [
        "She smiled and hugged her friend warmly.",
        "The bomb would explode in thirty seconds.",
        "They sat by the lake watching the sunset.",
        "He pointed the gun at her head.",
    ]
    
    for sentence in test_sentences:
        score = predictor.predict(sentence)
        bar = "#" * int(score * 20)
        label = "HIGH" if score > 0.5 else "LOW"
        print(f"\n\"{sentence[:50]}...\"")
        print(f"  Tension: [{bar:<20}] {score:.2f} ({label})")
