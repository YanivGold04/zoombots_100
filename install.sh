#!/bin/bash

echo "=========================================="
echo "ZOOM BOT - Installing Dependencies"
echo "=========================================="

# Update system
echo -e "\n[1/4] Updating system..."
sudo apt-get update -qq

# Install system dependencies for Chrome
echo -e "\n[2/4] Installing system dependencies..."
sudo apt-get install -y \
    wget \
    python3-pip \
    xvfb \
    libglib2.0-0 \
    libnss3 \
    libgconf-2-4 \
    libfontconfig1 \
    fonts-liberation \
    libappindicator3-1 \
    libasound2 \
    libatk-bridge2.0-0 \
    libatk1.0-0 \
    libcups2 \
    libdbus-1-3 \
    libdrm2 \
    libgbm1 \
    libgtk-3-0 \
    libnspr4 \
    libxcomposite1 \
    libxdamage1 \
    libxrandr2 \
    xdg-utils

# Install Google Chrome
echo -e "\n[3/4] Installing Google Chrome..."
if command -v google-chrome &> /dev/null; then
    echo "✓ Chrome already installed"
else
    wget -q https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb -O /tmp/chrome.deb
    sudo dpkg -i /tmp/chrome.deb 2>/dev/null || true
    sudo apt-get install -f -y
    rm /tmp/chrome.deb
    echo "✓ Chrome installed"
fi

# Install Python packages
echo -e "\n[4/4] Installing Python packages..."
pip3 install -r requirements.txt --break-system-packages

echo ""
echo "=========================================="
echo "✓ Installation Complete!"
echo "=========================================="
echo ""
echo "Run your bot with: python3 main.py"
echo ""
```

---

## **Your GitHub Repo Structure:**
```
your-repo/
├── main.py
├── names.txt
├── requirements.txt
└── install.sh