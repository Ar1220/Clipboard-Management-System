"""
Data models for Clipboard Manager
"""
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import hashlib
import re
import json
from typing import Optional, List


class ContentType(Enum):
    CODE = "Code Snippet"
    LINK = "Link"
    IMAGE = "Image"
    NOTE = "Note"
    TEXT = "Plain Text"


@dataclass
class ClipboardEntry:
    id: Optional[int] = None
    content: str = ""
    content_type: ContentType = ContentType.TEXT
    title: str = ""
    snippet: str = ""
    source_app: str = "Unknown"
    char_count: int = 0
    copy_count: int = 1
    url_source: str = ""
    tags: List[str] = field(default_factory=list)
    is_pinned: bool = False
    is_favorite: bool = False
    hex_data: str = ""
    html_preview: str = ""
    created_at: datetime = field(default_factory=datetime.now)
    modified_at: datetime = field(default_factory=datetime.now)
    
    def __post_init__(self):
        if not self.title:
            self.title = self._generate_title()
        if not self.snippet:
            self.snippet = self._generate_snippet()
        if self.content_type == ContentType.IMAGE and self.content.startswith("data:image/"):
            try:
                _, b64 = self.content.split(",", 1)
                self.char_count = int(len(b64) * 3 / 4)
            except Exception:
                self.char_count = len(self.content)
        else:
            self.char_count = len(self.content)
        if not self.hex_data:
            self.hex_data = self._generate_hex()
        if not self.html_preview:
            self.html_preview = self._generate_html_preview()
    
    def _generate_title(self) -> str:
        if self.content_type == ContentType.IMAGE and self.content.startswith("data:image/"):
            # Example: data:image/png;base64,...
            mime = self.content.split(";", 1)[0].split(":", 1)[-1]
            fmt = mime.split("/", 1)[-1].upper() if "/" in mime else "IMAGE"
            return f"Image ({fmt})"
        lines = self.content.strip().split('\n')
        first_line = lines[0] if lines else ""
        if len(first_line) > 60:
            first_line = first_line[:57] + "..."
        return first_line if first_line else "Untitled"
    
    def _generate_snippet(self) -> str:
        if self.content_type == ContentType.IMAGE and self.content.startswith("data:image/"):
            try:
                _, b64 = self.content.split(",", 1)
                size_kb = int(len(b64) * 3 / 4 / 1024)
                return f"Copied image • ~{size_kb} KB"
            except Exception:
                return "Copied image"
        snippet = self.content.strip().replace('\n', ' ')
        if len(snippet) > 120:
            snippet = snippet[:117] + "..."
        return snippet
    
    def _generate_hex(self) -> str:
        if self.content_type == ContentType.IMAGE and self.content.startswith("data:image/"):
            return ""
        try:
            return self.content.encode('utf-8').hex()
        except:
            return ""
    
    def _generate_html_preview(self) -> str:
        if self.content_type == ContentType.LINK:
            return f"""
            <!DOCTYPE html>
            <html>
            <head>
                <style>
                    body {{ background: #1a1a1a; color: #e0e0e0; font-family: sans-serif; 
                            padding: 20px; display: flex; align-items: center; justify-content: center; height: 100vh; margin: 0; }}
                    .link-card {{ background: #252525; padding: 30px; border-radius: 8px; text-align: center; }}
                    .icon {{ font-size: 48px; margin-bottom: 15px; }}
                    .url {{ color: #64b5f6; font-size: 18px; word-break: break-all; }}
                </style>
            </head>
            <body>
                <div class="link-card">
                    <div class="icon">&#128279;</div>
                    <div class="url">{self.content}</div>
                </div>
            </body>
            </html>
            """
        return ""
    
    @staticmethod
    def detect_content_type(text: str) -> ContentType:
        text = text.strip()
        
        # Check for URL
        url_pattern = re.compile(
            r'^https?://(?:[-\w.])+(?:[:\d]+)?(?:/(?:[\w/_.])*(?:\?(?:[\w&=%.])*)?(?:#(?:[\w.])*)?)?$'
        )
        if url_pattern.match(text):
            return ContentType.LINK
        
        # Check for code snippets (multiple indicators)
        code_indicators = [
            r'^(function|def|class|const|let|var|import|from|#include|public|private|def\s+\w+)\s',
            r'[{};]\s*$',
            r'^(if|for|while|switch|try|catch|return|await|async)\s',
            r'[=+\-*/<>!&|]{1,2}',
            r'^(console\.|print\(|System\.|std::)',
        ]
        code_score = sum(1 for pattern in code_indicators if re.search(pattern, text, re.MULTILINE))
        if code_score >= 2 or '\n' in text and code_score >= 1:
            return ContentType.CODE
        
        # Check for image URL or base64
        if re.match(r'^data:image/', text) or re.search(r'\.(png|jpg|jpeg|gif|webp|svg)(\?|$)', text, re.IGNORECASE):
            return ContentType.IMAGE
        
        # If it has multiple lines, treat as note
        if '\n' in text and len(text) > 100:
            return ContentType.NOTE
        
        return ContentType.TEXT
    
    @staticmethod
    def get_icon_for_type(content_type: ContentType) -> str:
        icons = {
            ContentType.CODE: "</>",
            ContentType.LINK: "&#128279;",
            ContentType.IMAGE: "&#128444;",
            ContentType.NOTE: "&#128221;",
            ContentType.TEXT: "&#128203;",
        }
        return icons.get(content_type, "&#128203;")
    
    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'content': self.content,
            'content_type': self.content_type.value,
            'title': self.title,
            'snippet': self.snippet,
            'source_app': self.source_app,
            'char_count': self.char_count,
            'copy_count': self.copy_count,
            'url_source': self.url_source,
            'tags': json.dumps(self.tags),
            'is_pinned': int(self.is_pinned),
            'is_favorite': int(self.is_favorite),
            'hex_data': self.hex_data,
            'html_preview': self.html_preview,
            'created_at': self.created_at.isoformat(),
            'modified_at': self.modified_at.isoformat(),
        }
    
    @classmethod
    def from_row(cls, row: tuple) -> 'ClipboardEntry':
        """Create from database row"""
        entry = cls(
            id=row[0],
            content=row[1],
            content_type=ContentType(row[2]),
            title=row[3],
            snippet=row[4],
            source_app=row[5],
            char_count=row[6],
            copy_count=row[7],
            url_source=row[8] if row[8] else "",
            tags=json.loads(row[9]) if row[9] else [],
            is_pinned=bool(row[10]),
            is_favorite=bool(row[11]),
            hex_data=row[12] if row[12] else "",
            html_preview=row[13] if row[13] else "",
            created_at=datetime.fromisoformat(row[14]),
            modified_at=datetime.fromisoformat(row[15]),
        )
        # Normalize image rows that might have been saved before image-specific title/snippet handling.
        if entry.content_type == ContentType.IMAGE and entry.content.startswith("data:image/"):
            entry.title = entry._generate_title()
            entry.snippet = entry._generate_snippet()
            entry.hex_data = ""  # avoid huge binary previews in DB rows
            try:
                _, b64 = entry.content.split(",", 1)
                entry.char_count = int(len(b64) * 3 / 4)
            except Exception:
                entry.char_count = len(entry.content)
        return entry
