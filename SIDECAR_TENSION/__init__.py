"""
SIDECAR: Tension Model
======================

This module loads and runs the fine-tuned DistilBERT model
for tension scoring. The model is trained by your teammate.

USAGE:
    from SIDECAR_TENSION.predictor import TensionPredictor
    
    predictor = TensionPredictor("./model")
    score = predictor.predict("The bomb was about to explode.")
    # Returns: 0.87 (high tension)
"""
