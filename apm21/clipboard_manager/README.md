# Clipboard Manager

A modern, dark-themed Real-Time Clipboard Monitor and Manager for Linux.

## Features

- **Real-Time Monitoring** - Automatically captures every copy action
- **Persistent History** - SQLite database stores all clipboard entries
- **Smart Content Detection** - Auto-detects code, links, images, and notes
- **Syntax Highlighting** - Code preview with language detection via Pygments
- **Tabbed Preview** - Text View, Hex View, and Web View tabs
- **Search & Filter** - Real-time search through clipboard history
- **Pin & Favorite** - Mark important entries for quick access
- **Metadata Tracking** - Source application, timestamps, copy count, tags
- **Global Hotkeys** - Quick access from anywhere (Alt+V)
- **Auto-Cleanup** - Automatic removal of entries older than 60 days
- **Dark Theme** - Modern dark UI matching the Codex design

## Screenshots

The application features a two-pane layout:
- **Left Sidebar** - Search bar, clipboard item list with type icons, copy counts, timestamps
- **Right Panel** - Tabbed preview (Text/Hex/Web) with syntax highlighting + metadata footer

## Installation

### Quick Install (All Linux Distros)

```bash
cd clipboard_manager
chmod +x setup.sh
./setup.sh
```

The setup script auto-detects your distribution and installs all dependencies.

### Manual Install

**1. Install system dependencies:**

| Distro | Command |
|--------|---------|
| Ubuntu/Debian | `sudo apt install python3-pip python3-venv xclip xdotool` |
| Fedora/RHEL | `sudo dnf install python3-pip xclip xdotool` |
| Arch/Manjaro | `sudo pacman -S python-pip xclip xdotool` |
| openSUSE | `sudo zypper install python3-pip xclip xdotool` |

For Wayland: also install `wl-clipboard`

**2. Create virtual environment and install Python packages:**

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

**3. Run:**

```bash
python3 main.py
```

## Dependencies

- **PySide6** - Qt-based GUI framework
- **pyperclip** - Cross-platform clipboard access (uses xclip/xsel/wl-clipboard on Linux)
- **Pygments** - Syntax highlighting for code
- **pynput** - Global hotkey support

All dependencies are listed in `requirements.txt`.

## Usage

### Basic Usage
1. Run the application - it starts monitoring your clipboard automatically
2. Copy any text - it appears instantly in the sidebar
3. Click items to preview them in the right panel
4. Use **Ctrl+F** to search through history

### Keyboard Shortcuts
| Shortcut | Action |
|----------|--------|
| `Ctrl+F` | Focus search bar |
| `Escape` | Clear search / Cancel editing |
| `Delete` | Delete selected entry |
| `Up/Down` | Navigate items |
| `Alt+V` | Show/hide window (global) |

### Right-Click Menu
Right-click any item for:
- **Paste to Active App** - Paste into the previously focused window
- **Copy to Clipboard** - Re-copy with count tracking
- **Edit Content** - Modify the saved text
- **Add to Favorites** - Star important items
- **Delete** - Remove from history

### Actions Menu
Click the **Actions** button at the bottom of the sidebar for:
- **Delete All** - Clear history (preserves pinned items)
- **Settings** - Configure retention, hotkeys, behavior

## Data Storage

- **Database**: `~/.config/clipboard_manager/clipboard.db` (SQLite)
- **Config**: `~/.config/clipboard_manager/`
- Entries older than 60 days are automatically cleaned up (configurable)

## Linux Compatibility

Works on all major Linux distributions:
- Ubuntu, Debian, Linux Mint, Pop!_OS
- Fedora, RHEL, CentOS, AlmaLinux, Rocky Linux
- Arch Linux, Manjaro, EndeavourOS
- openSUSE, SUSE Linux Enterprise

**Display Server Support:**
- **X11** - Full support with xclip + xdotool
- **Wayland** - Supported with wl-clipboard (xdotool features limited)

## Architecture

```
clipboard_manager/
  main.py              # Entry point
  models.py            # Data models (ClipboardEntry, ContentType)
  database.py          # SQLite operations
  clipboard_listener.py # Background clipboard monitor
  styles.py            # Dark theme QSS
  setup.sh             # Install script
  ui/
    main_window.py     # Main window logic
    sidebar.py         # Search + clipboard list
    preview_pane.py    # Tabbed preview (Text/Hex/Web)
    metadata_bar.py    # Entry metadata display
    context_menu.py    # Right-click menus
    settings_dialog.py # Settings dialog
```

## License

MIT License
