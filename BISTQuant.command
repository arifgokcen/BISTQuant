#!/bin/bash

# Navigate to the script's directory
cd "$(dirname "$0")"

echo ""
echo "========================================"
echo "  BIST Quant Trader Başlatılıyor..."
echo "========================================"
echo ""

# Find Python
if command -v python3 &>/dev/null; then
    PYTHON=python3
elif command -v python &>/dev/null; then
    PYTHON=python
else
    echo "[HATA] Python bulunamadı!"
    echo "Lütfen Python 3.8+ yükleyin: https://www.python.org/downloads/"
    echo ""
    read -p "Çıkmak için Enter'a basın..."
    exit 1
fi

VENV_DIR=".venv"

# Create virtual environment if it doesn't exist
if [ ! -d "$VENV_DIR" ]; then
    echo "Sanal ortam oluşturuluyor..."
    $PYTHON -m venv "$VENV_DIR"
    if [ $? -ne 0 ]; then
        echo "[HATA] Sanal ortam oluşturulamadı!"
        read -p "Çıkmak için Enter'a basın..."
        exit 1
    fi
    echo "Sanal ortam oluşturuldu."
    # Force dependency install on first venv creation
    rm -f .deps_installed
fi

# Activate virtual environment
source "$VENV_DIR/bin/activate"

# Install dependencies if needed
if [ ! -f ".deps_installed" ]; then
    echo "Gerekli paketler yükleniyor..."
    pip install --upgrade pip --quiet
    pip install -r requirements.txt --quiet
    if [ $? -eq 0 ]; then
        touch .deps_installed
        echo "Paketler başarıyla yüklendi."
    else
        echo "[HATA] Paketler yüklenemedi!"
        read -p "Çıkmak için Enter'a basın..."
        exit 1
    fi
    echo ""
fi

# Run the application
python run.py
