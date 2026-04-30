<div align="center">

![Clipboard Tools Suite](https://img.shields.io/badge/Clipboard%20Tools%20Suite-v1.0-black?style=for-the-badge&logo=github&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.9+-black?style=for-the-badge&logo=python&logoColor=FFD43B)
![PySide6](https://img.shields.io/badge/PySide6-Qt6-black?style=for-the-badge&logo=qt&logoColor=41CD52)
![Platform](https://img.shields.io/badge/Platform-Linux-black?style=for-the-badge&logo=linux&logoColor=white)
![License](https://img.shields.io/badge/License-Educational-black?style=for-the-badge)

</div>

---

<div align="center">

```
╔══════════════════════════════════════════════════════════╗
║           🗂️  CLIPBOARD TOOLS SUITE                      ║
║       Fast · Persistent · Keyboard-Friendly              ║
╚══════════════════════════════════════════════════════════╝
```

</div>

---

## 📌 Overview

> **Built with Python & PySide6 (Qt) — designed for Linux clipboard power users.**

This repository contains two clipboard-related applications developed using **Python and PySide6 (Qt)**.
The goal of this project is to explore different approaches to clipboard management on Linux systems, focusing on both **speed** and **functionality**.

Instead of building a single large application, the project is divided into two independent tools, each solving a specific problem in clipboard usage.

---

## 🧠 Project Description

This project consists of two components:

---

### 🔹 Quick Clipboard — apm2/clip

> *Lightweight · Fast · Keyboard-Friendly*

A lightweight, fast-access clipboard tool designed for quick usage.

| Feature | Detail |
|---|---|
| 🖼️ Interface | Popup-based, keyboard-friendly |
| ⚡ Access | Instant access to recently copied items |
| 🎯 Design | Minimal and efficient |
| 💾 Storage | **JSON** (optimised for speed) |
| 🔄 Usage | Focused on **real-time usability** |

👉 **Best for:** quick paste, temporary access, minimal interaction

---

### 🔹 Clipboard Manager — apm21

> *Full-Featured · Persistent · Powerful*

A full-featured clipboard management application.

| Feature | Detail |
|---|---|
| 📚 History | Stores complete clipboard history |
| 🗂️ Data Types | Text, code, URLs, and images |
| 🖥️ UI | Advanced UI with preview system |
| 🔍 Search | Search, pinning, and editing features |
| 💾 Storage | **SQLite database** for persistent storage |

👉 **Best for:** long-term storage, organisation, and productivity

---

## 🐧 Platform Support

This project is designed and tested for **Linux environments**.

* Fully compatible with **X11**
* Works on **Wayland** (with some limitations depending on compositor)

> ⚠️ Windows and macOS are not officially supported at this time.

---

## ⚙️ Key Idea

> Both modules are developed **independently** for modularity and performance optimisation.

| Tool | Focus |
|---|---|
| ⚡ Quick Clipboard | **Speed** |
| 🗄️ Clipboard Manager | **Features and persistence** |

This separation helps avoid performance overhead and keeps each tool efficient for its purpose.

---

## 🏗️ Project Structure

```
Clipboard-Management-System/
│
├── apm2/clip     (quick clipboard)        # ⚡ Lightweight popup clipboard tool
│
├── apm21    (clipboard-manager)      # 🗄️ Full-featured clipboard manager
│
├── screenshots/            # 📸 UI screenshots
│
└── README.md
```

---

## 🔄 How It Works (Conceptual Flow)

```
┌─────────────────────┐
│   User Copies Data  │
└────────┬────────────┘
         ↓
┌─────────────────────┐
│ System Clipboard    │
│      Update         │
└────────┬────────────┘
         ↓
┌─────────────────────┐
│ Clipboard Detection │
│  (Qt - QClipboard)  │
└────────┬────────────┘
         ↓
┌─────────────────────────────┐
│  Processing                 │
│  (Type detection +          │
│   deduplication)            │
└────────┬────────────────────┘
         ↓
┌────────────────────────────────────┐
│  Storage                           │
│  → ⚡ Quick Clipboard  (JSON)      │
│  → 🗄️  Clipboard Manager (SQLite)  │
└────────┬───────────────────────────┘
         ↓
┌─────────────────────┐
│  User Interface     │
│      Update         │
└─────────────────────┘
```

---

## 🖥️ Features Summary

### ✅ Common Features

- 🔄 Real-time clipboard monitoring
- 🗂️ Supports multiple data types (text, code, URLs, images)
- 🛠️ Built using **PySide6 (Qt Widgets)**
- 🐧 Linux compatible (X11 + Wayland support)

---

### ⚡ Quick Clipboard

- 🚀 Fast popup UI
- 🪶 Lightweight storage
- ⌨️ Keyboard-friendly usage

---

### 🗄️ Clipboard Manager

- 📚 Persistent history
- 🔍 Search and filtering
- 🎨 Syntax-highlighted code preview
- 🖼️ Image preview support
- 📊 Metadata tracking (copy count, timestamps, etc.)

---

## 🚀 Technologies Used

| Technology | Purpose |
|---|---|
| ![Python](https://img.shields.io/badge/-Python%203.9+-black?style=flat-square&logo=python) | Core language |
| ![PySide6](https://img.shields.io/badge/-PySide6%20Qt6-black?style=flat-square&logo=qt) | UI framework |
| ![SQLite](https://img.shields.io/badge/-SQLite-black?style=flat-square&logo=sqlite) | Persistent storage |
| ![JSON](https://img.shields.io/badge/-JSON%20Storage-black?style=flat-square&logo=json) | Fast lightweight storage |
| ![Linux](https://img.shields.io/badge/-QClipboard%20API-black?style=flat-square&logo=linux) | Clipboard API |

---

## 📸 Screenshots

<div align="center">

![Clipboard Manager Screenshot](https://github.com/user-attachments/assets/480079dc-36b4-4fca-94d4-88895d7cd38b)

</div>

---

## ⚠️ Notes

> ⚠️ Both tools are **not tightly integrated** — they are intentionally kept separate.

- 🧩 Designed and implemented **independently**
- 🔬 Demonstrates **different design approaches** rather than a single unified application

---

## 🔮 Future Improvements

- [ ] 🔗 Integration between both tools
- [ ] ⚡ Performance optimisations for large data
- [ ] 🌍 Cross-platform support

---

## 📚 Learning Outcomes

- 📡 Event-driven programming using Qt
- 📋 Clipboard API handling
- 🎨 UI/UX design for productivity tools
- 🗄️ Database vs lightweight storage comparison
- ⚙️ Performance optimisation techniques

---

<div align="center">

Made with 🖤 using Python & PySide6

</div>
