#!/bin/bash
# Jarvis Multi-Agent Orchestrator Installer

set -e

echo "--- Installing Jarvis ---"

# 1. Clone or Update Repo
if [ -d "jarvis" ]; then
    echo "Jarvis directory exists. Updating..."
    cd jarvis && git pull
else
    echo "Cloning Jarvis repository..."
    # Replace this with your actual GitHub URL
    git clone https://github.com/YourUsername/jarvis.git
    cd jarvis
fi

# 2. Setup Virtual Environment
echo "Setting up virtual environment..."
python3 -m venv venv
source venv/bin/activate

# 3. Install as a package
echo "Installing Jarvis and dependencies..."
pip install --upgrade pip
pip install -e .

# 4. Success message
echo "--- Installation Complete! ---"
echo "You can now run 'jarvis list' to see available agents."
echo "Note: Ensure ~/.local/bin is in your PATH."
