#!/bin/bash
# Setup script for Clipboard Manager on Linux
# Works on all major distributions (Ubuntu, Debian, Fedora, Arch, etc.)

set -e

SKIP_SYSTEM_DEPS=0
for arg in "$@"; do
    case "$arg" in
        --skip-system-deps)
            SKIP_SYSTEM_DEPS=1
            ;;
        -h|--help)
            cat << 'EOF'
Usage: setup.sh [--skip-system-deps]

Options:
  --skip-system-deps   Skip installing OS packages (apt/dnf/pacman/zypper)
EOF
            exit 0
            ;;
    esac
done

echo "============================================"
echo "  Clipboard Manager - Installation Script"
echo "============================================"
echo ""

# Detect Linux distribution
if [ -f /etc/os-release ]; then
    . /etc/os-release
    DISTRO=$NAME
    DISTRO_ID=$ID
else
    echo "ERROR: Cannot detect Linux distribution"
    exit 1
fi

echo "Detected distribution: $DISTRO"
echo ""

# Check if Python 3 is installed
if ! command -v python3 &> /dev/null; then
    echo "ERROR: Python 3 is not installed"
    echo "Please install Python 3.8 or higher"
    exit 1
fi

PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}')
echo "Python version: $PYTHON_VERSION"

# Check Python version >= 3.8
REQUIRED_VERSION="3.8"
if [ "$(printf '%s\n' "$REQUIRED_VERSION" "$PYTHON_VERSION" | sort -V | head -n1)" != "$REQUIRED_VERSION" ]; then
    echo "ERROR: Python 3.8 or higher is required"
    exit 1
fi

if [ "$SKIP_SYSTEM_DEPS" -eq 1 ]; then
    echo ""
    echo "Skipping system dependency installation (--skip-system-deps)."
else
    if ! command -v sudo &> /dev/null; then
        echo "ERROR: 'sudo' is required to install system dependencies."
        echo "Re-run with --skip-system-deps, or install packages manually."
        exit 1
    fi

    if [ ! -t 0 ] || [ ! -t 1 ]; then
        echo "ERROR: This script needs an interactive terminal for sudo authentication."
        echo "Run it in your local terminal, or re-run with --skip-system-deps."
        exit 1
    fi

    # Install system dependencies based on distribution
    echo ""
    echo "Installing system dependencies..."
    echo ""

    case $DISTRO_ID in
        ubuntu|debian|linuxmint|pop)
            sudo apt-get update
            sudo apt-get install -y \
                python3-pip \
                python3-venv \
                xclip \
                xdotool \
                libxkbcommon-x11-0 \
                libegl1 \
                libfontconfig1 \
                libxcb-cursor0 \
                libxcb-shape0
            ;;
        
        fedora|rhel|centos|almalinux|rocky)
            sudo dnf install -y \
                python3-pip \
                xclip \
                xdotool \
                libxkbcommon-x11 \
                mesa-libEGL \
                fontconfig \
                libxcb
            ;;
        
        arch|manjaro|endeavouros)
            sudo pacman -S --noconfirm \
                python-pip \
                xclip \
                xdotool \
                libxkbcommon-x11 \
                mesa \
                fontconfig \
                libxcb
            ;;
        
        opensuse*|suse*)
            sudo zypper install -y \
                python3-pip \
                xclip \
                xdotool \
                libxkbcommon-x11-0 \
                Mesa-libEGL1 \
                fontconfig \
                libxcb-cursor0
            ;;
        
        *)
            echo "WARNING: Unknown distribution. Attempting generic install..."
            echo "You may need to manually install: xclip, xdotool, Python 3 development headers"
            ;;
    esac

    # Install clipboard tools for Wayland (if applicable)
    if [ "$XDG_SESSION_TYPE" = "wayland" ] || [ -n "$WAYLAND_DISPLAY" ]; then
        echo ""
        echo "Wayland detected. Installing Wayland clipboard tools..."
        case $DISTRO_ID in
            ubuntu|debian|linuxmint|pop)
                sudo apt-get install -y wl-clipboard
                ;;
            fedora|rhel|centos|almalinux|rocky)
                sudo dnf install -y wl-clipboard
                ;;
            arch|manjaro|endeavouros)
                sudo pacman -S --noconfirm wl-clipboard
                ;;
            opensuse*|suse*)
                sudo zypper install -y wl-clipboard
                ;;
        esac
    fi
fi

# Create virtual environment
APP_DIR="$(cd "$(dirname "$0")" && pwd)"
VENV_DIR="$HOME/.local/share/clipboard_manager/venv"

echo ""
echo "Creating Python virtual environment..."
mkdir -p "$VENV_DIR"
python3 -m venv "$VENV_DIR"

# Activate virtual environment
source "$VENV_DIR/bin/activate"

# Upgrade pip
pip install --upgrade pip

# Install Python dependencies
echo ""
echo "Installing Python dependencies..."
pip install PySide6 pyperclip pygments pynput keyboard

# Create application directory
INSTALL_DIR="$HOME/.local/share/clipboard_manager"
mkdir -p "$INSTALL_DIR"

# Copy application files
echo ""
echo "Installing application files..."
cp -r "$APP_DIR"/*.py "$INSTALL_DIR/"
cp -r "$APP_DIR"/ui "$INSTALL_DIR/"
cp -r "$APP_DIR"/assets "$INSTALL_DIR/" 2>/dev/null || true

# Create launcher script
LAUNCHER="$HOME/.local/bin/clipboard-manager"
mkdir -p "$HOME/.local/bin"

cat > "$LAUNCHER" << 'EOF'
#!/bin/bash
APP_DIR="$HOME/.local/share/clipboard_manager"
VENV_DIR="$APP_DIR/venv"
source "$VENV_DIR/bin/activate"
python3 "$APP_DIR/main.py" "$@"
EOF

chmod +x "$LAUNCHER"

# Create desktop entry
DESKTOP_DIR="$HOME/.local/share/applications"
mkdir -p "$DESKTOP_DIR"

cat > "$DESKTOP_DIR/clipboard-manager.desktop" << EOF
[Desktop Entry]
Name=Clipboard Manager
Comment=Real-Time Clipboard Monitor and Manager
Exec=$LAUNCHER
Icon=edit-paste
Type=Application
Terminal=false
Categories=Utility;Office;
Keywords=clipboard;copy;paste;history;
StartupNotify=true
EOF

# Update desktop database
if command -v update-desktop-database &> /dev/null; then
    update-desktop-database "$DESKTOP_DIR" 2>/dev/null || true
fi

# Create config directory
CONFIG_DIR="$HOME/.config/clipboard_manager"
mkdir -p "$CONFIG_DIR"

echo ""
echo "============================================"
echo "  Installation Complete!"
echo "============================================"
echo ""
echo "You can now launch Clipboard Manager by:"
echo "  1. Running: clipboard-manager"
echo "  2. Searching 'Clipboard Manager' in your applications menu"
echo ""
echo "Or run directly without installing:"
echo "  cd '$APP_DIR' && python3 main.py"
echo ""
echo "Config directory: $CONFIG_DIR"
echo "Data directory: $INSTALL_DIR"
echo ""

# Ask if user wants to run now
read -p "Would you like to launch Clipboard Manager now? (y/n): " -n 1 -r
echo ""
if [[ $REPLY =~ ^[Yy]$ ]]; then
    "$LAUNCHER"
fi
