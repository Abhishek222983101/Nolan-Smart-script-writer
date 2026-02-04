#!/bin/bash
set -e

echo "🚀 Starting NOLAN 'Lightweight CPU' Auto-Installer..."

# 1. CLEANUP
echo "🧹 Cleaning up broken environments..."
rm -rf venv
rm -rf ~/.cache/pip
echo "✅ Cleanup complete."

# 2. CREATE VENV
echo "🐍 Creating Virtual Environment (Python 3.11)..."
python -m venv venv
source venv/bin/activate
echo "✅ Venv created."

# 3. INSTALL CPU PYTORCH
echo "⬇️ Installing PyTorch (CPU Version - Lightweight)..."
pip install --upgrade pip
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cpu
echo "✅ PyTorch (CPU) installed successfully."

# 4. INSTALL REST
echo "📦 Installing remaining dependencies..."
pip install -r requirements.txt
echo "✅ Dependencies installed."

# 5. SPACY
echo "🧠 Downloading Spacy NLP Model..."
python -m spacy download en_core_web_sm
echo "✅ Spacy model ready."

echo "---------------------------------------"
echo "🎉 SETUP COMPLETE!"
echo "---------------------------------------"
