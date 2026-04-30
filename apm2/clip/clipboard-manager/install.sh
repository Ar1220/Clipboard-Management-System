#!/usr/bin/env bash
set -e

echo "Clipboard Manager - Linux Installer"
echo "===================================="
echo ""

# Detect distro
if [ -f /etc/os-release ]; then
    . /etc/os-release
    DISTRO=$ID
else
    DISTRO="unknown"
fi

# Install system dependencies
echo "Installing system dependencies for $DISTRO..."
case "$DISTRO" in
    ubuntu|debian|linuxmint|pop)
        sudo apt update
        sudo apt install -y python3-pip python3-venv libxkbcommon-x11-0 libgl1 libegl1
        sudo apt install -y fonts-noto-color-emoji || true
        ;;
    fedora|rhel|centos|rocky|almalinux)
        sudo dnf install -y python3-pip libxkbcommon-x11
        sudo dnf install -y google-noto-emoji-color-fonts || true
        ;;
    arch|manjaro|endeavouros)
        sudo pacman -S --noconfirm python-pip libxkbcommon-x11
        sudo pacman -S --noconfirm noto-fonts-emoji || true
        ;;
    opensuse*)
        sudo zypper install -y python3-pip libxkbcommon-x11-0
        sudo zypper install -y noto-coloremoji-fonts || true
        ;;
    *)
        echo "Unknown distro. Please install Python 3, pip, and Qt6 platform plugins manually."
        ;;
esac

# Create virtual environment
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

if [ ! -d ".venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv .venv
fi

source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
# Install this project into the venv so imports/entrypoints work
pip install -e .

# Install desktop entry
mkdir -p ~/.local/share/applications
cat > ~/.local/share/applications/clipboard-manager.desktop << 'EOF'
[Desktop Entry]
Name=Clipboard Manager
Comment=Clipboard history manager with search and pins
Exec=%s/.venv/bin/clipboard-manager
Icon=edit-paste
Type=Application
Categories=Utility;
StartupNotify=false
Terminal=false
EOF

sed -i "s|Exec=%s/.venv/bin/clipboard-manager|Exec=$SCRIPT_DIR/.venv/bin/clipboard-manager|" ~/.local/share/applications/clipboard-manager.desktop

cat > ~/.local/share/applications/clipboard-manager-toggle.desktop << 'EOF'
[Desktop Entry]
Name=Clipboard Manager (Toggle)
Comment=Toggle Clipboard Manager window
Exec=%s/.venv/bin/clipboard-manager --toggle
Icon=edit-paste
Type=Application
Categories=Utility;
StartupNotify=false
Terminal=false
EOF

sed -i "s|Exec=%s/.venv/bin/clipboard-manager --toggle|Exec=$SCRIPT_DIR/.venv/bin/clipboard-manager --toggle|" ~/.local/share/applications/clipboard-manager-toggle.desktop

update-desktop-database ~/.local/share/applications/ || true

echo ""
echo "Installation complete!"
echo "Run with: cd $SCRIPT_DIR && source .venv/bin/activate && clipboard-manager"
echo "Or click 'Clipboard Manager' in your applications menu."
