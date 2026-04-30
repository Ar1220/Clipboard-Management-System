# Clipboard Manager

A beautiful, dark-themed cross-platform clipboard history manager built with **PySide6 / Qt Widgets**. Works on all Linux distributions (Ubuntu, Debian, Fedora, Arch, openSUSE, etc.) with both **X11** and **Wayland** support.

![UI Preview](https://raw.githubusercontent.com/user/repo/main/preview.png)

## Features

- **Clipboard History** – automatically records everything you copy (text, URLs, code, images)
- **Search** – quickly find any previously copied item
- **Pinning** – pin important items so they stay at the top
- **Categories** – Frequently Used, Emojis, Snippets, and full Clipboard history
- **Dark modern UI** – matches the design language of native Linux apps
- **System tray** – runs silently in the background, click tray icon to open
- **Cross-distro** – pure Qt, no external clipboard utilities required

## Installation

### 1. Install Python & pip

Most Linux distributions come with Python 3. Ensure you have it:

```bash
python3 --version
```

### 2. Install Qt platform dependencies (recommended)

#### Ubuntu / Debian / Linux Mint / Pop!_OS
```bash
sudo apt update
sudo apt install python3-pip python3-venv libxkbcommon-x11-0 libgl1-mesa-glx libegl1
# Optional: for emoji rendering
sudo apt install fonts-noto-color-emoji
```

#### Fedora / RHEL / CentOS / Rocky Linux
```bash
sudo dnf install python3-pip python3-qt6-base libxkbcommon-x11
# Optional: for emoji rendering
sudo dnf install google-noto-emoji-color-fonts
```

#### Arch Linux / Manjaro / EndeavourOS
```bash
sudo pacman -S python-pip python-pyqt6 libxkbcommon-x11
# Optional: for emoji rendering
sudo pacman -S noto-fonts-emoji
```

#### openSUSE
```bash
sudo zypper install python3-pip python3-PySide6 libxkbcommon-x11-0
# Optional: for emoji rendering
sudo zypper install noto-coloremoji-fonts
```

### 3. Clone & Install

```bash
git clone <repo-url> clipboard-manager
cd clipboard-manager
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install -e .
```

### 4. Run

```bash
clipboard-manager
```

Or directly (without installing the package):

```bash
PYTHONPATH=src python3 -m clipboard_manager.main
```

## Optional: Create a Desktop Entry

Create `~/.local/share/applications/clipboard-manager.desktop`:

```ini
[Desktop Entry]
Name=Clipboard Manager
Exec=/path/to/clipboard-manager/.venv/bin/clipboard-manager
Icon=edit-paste
Type=Application
Categories=Utility;
StartupNotify=false
Terminal=false
```

Then update your desktop database:

```bash
update-desktop-database ~/.local/share/applications/
```

## Optional: Auto-start on Login

Add the `Exec=` command above to your desktop environment's **Startup Applications** (GNOME Settings, KDE System Settings, etc.).

## Usage

| Action | How |
|--------|-----|
| Open manager | Click the system tray icon (📋) |
| Copy from history | Click any card |
| Pin / Unpin | Click the pin icon on a card |
| Search | Start typing in the search bar (or press `Ctrl+F`) |
| Clear history | Click **Clear all** in Clipboard tab |
| Close window | Press `Esc` or click ✕ |

## Clipboard Support

| Platform | Support |
|----------|---------|
| Linux X11 | ✅ Full (Qt native integration) |
| Linux Wayland | ✅ Full (with polling fallback) |
| Text | ✅ |
| URLs | ✅ |
| Code / Multi-line | ✅ |
| Images | ✅ (saved to `~/.clipboard-manager/images/`) |

## Data Storage

All history is stored locally in:
- `~/.clipboard-manager/history.json` – text metadata
- `~/.clipboard-manager/images/` – copied images

Maximum 200 unpinned items are kept automatically.

## Keyboard Shortcuts

| Shortcut | Action |
|----------|--------|
| `Esc` | Hide window |
| `Ctrl + F` | Focus search bar |

## Troubleshooting

### Window doesn't have rounded corners
Some window managers (especially tiling WMs like i3/sway) may force rectangular windows. The app uses a frameless translucent window with rounded container – if your WM clips it, the border-radius may be cut off. This is a WM limitation, not a bug.

### Emojis show as boxes
Install a color emoji font for your distro (see step 2 above). The app functions perfectly without emojis – they are just a convenience feature.

### Tray icon doesn't appear
Some minimal WMs or panel configurations don't support StatusNotifierItem / XEmbed system tray. Run the app from terminal and it will open as a regular window.

### Wayland clipboard issues
Qt's Wayland clipboard integration can be limited in some compositors. The app includes a 800ms polling fallback to ensure clipboard changes are captured even if `dataChanged` signals are unreliable.

## License

MIT License – free for personal and commercial use.
