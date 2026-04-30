"""
Clipboard Listener - Monitors system clipboard for changes
Works on all Linux distros using pyperclip (which uses xclip/wl-clipboard)
"""
import threading
import time
import pyperclip
from typing import Callable, Optional
from PySide6.QtCore import QObject, Signal

from models import ClipboardEntry, ContentType


class ClipboardSignals(QObject):
    """Qt signals for thread-safe clipboard updates"""
    new_content = Signal(str)
    error = Signal(str)


class ClipboardListener(threading.Thread):
    """
    Background thread that monitors the system clipboard.
    Works on all Linux distros via pyperclip (xclip/xsel/wl-clipboard).
    """
    
    def __init__(self, check_interval: float = 0.5):
        super().__init__(daemon=True)
        self.check_interval = check_interval
        self._running = False
        self._last_content = ""
        self.signals = ClipboardSignals()
        self._callback: Optional[Callable[[str], None]] = None
    
    def set_callback(self, callback: Callable[[str], None]):
        """Set callback for new clipboard content"""
        self._callback = callback
        self.signals.new_content.connect(callback)
    
    def run(self):
        """Main loop - continuously check clipboard"""
        self._running = True
        
        # Get initial clipboard content
        try:
            self._last_content = pyperclip.paste() or ""
        except Exception:
            self._last_content = ""
        
        while self._running:
            try:
                current = pyperclip.paste() or ""
                
                if current and current != self._last_content:
                    self._last_content = current
                    self.signals.new_content.emit(current)
                    
            except Exception as e:
                self.signals.error.emit(str(e))
            
            time.sleep(self.check_interval)
    
    def stop(self):
        """Stop the listener thread"""
        self._running = False
    
    @staticmethod
    def copy_to_clipboard(text: str):
        """Copy text to system clipboard"""
        pyperclip.copy(text)
    
    @staticmethod
    def get_clipboard_content() -> str:
        """Get current clipboard content"""
        try:
            return pyperclip.paste() or ""
        except:
            return ""


class ClipboardAnalyzer:
    """Analyzes clipboard content and creates structured entries"""
    
    @staticmethod
    def create_entry(content: str, source_app: str = "Unknown") -> ClipboardEntry:
        """Create a ClipboardEntry from raw clipboard content"""
        content_type = ClipboardAnalyzer._detect_type(content)
        
        # Auto-detect tags from content
        tags = ClipboardAnalyzer._extract_tags(content, content_type)
        
        entry = ClipboardEntry(
            content=content,
            content_type=content_type,
            source_app=source_app,
            tags=tags,
        )
        
        # Set URL source if it's a link
        if content_type == ContentType.LINK:
            entry.url_source = content.strip()
        
        return entry
    
    @staticmethod
    def _detect_type(content: str) -> ContentType:
        return ClipboardEntry.detect_content_type(content)
    
    @staticmethod
    def _extract_tags(content: str, content_type: ContentType) -> list:
        """Auto-extract relevant tags from content"""
        tags = []
        content_lower = content.lower()
        
        # Language/framework tags
        tech_tags = {
            'react': 'React', 'vue': 'Vue', 'angular': 'Angular',
            'python': 'Python', 'javascript': 'JavaScript', 'js': 'JS',
            'typescript': 'TypeScript', 'ts': 'TS', 'java': 'Java',
            'go': 'Go', 'rust': 'Rust', 'cpp': 'C++', 'c++': 'C++',
            'html': 'HTML', 'css': 'CSS', 'sql': 'SQL',
            'docker': 'Docker', 'kubernetes': 'K8s', 'aws': 'AWS',
            'git': 'Git', 'node': 'Node.js', 'npm': 'npm',
        }
        
        for keyword, tag in tech_tags.items():
            if keyword in content_lower:
                tags.append(tag)
        
        # Content type tags
        if content_type == ContentType.CODE:
            if 'function' in content_lower or 'def ' in content_lower:
                tags.append('Function')
            if 'class ' in content_lower:
                tags.append('Class')
            if 'import ' in content_lower or 'from ' in content_lower:
                tags.append('Import')
        
        # Setup/Config tags
        if 'setup' in content_lower or 'config' in content_lower or 'install' in content_lower:
            tags.append('Setup')
        
        # Remove duplicates and limit
        return list(dict.fromkeys(tags))[:4]
