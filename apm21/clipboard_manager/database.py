"""
SQLite Database Layer for Clipboard Manager
"""
import sqlite3
import threading
import json
import os
from datetime import datetime, timedelta
from typing import List, Optional
from contextlib import contextmanager

from models import ClipboardEntry, ContentType


class Database:
    def __init__(self, db_path: str = None):
        if db_path is None:
            config_dir = os.path.expanduser("~/.config/clipboard_manager")
            os.makedirs(config_dir, exist_ok=True)
            db_path = os.path.join(config_dir, "clipboard.db")
        self.db_path = db_path
        self._local = threading.local()
        self._init_db()
    
    @property
    def _conn(self):
        if not hasattr(self._local, 'conn') or self._local.conn is None:
            self._local.conn = sqlite3.connect(self.db_path, check_same_thread=False)
        return self._local.conn
    
    def _init_db(self):
        """Initialize database tables"""
        cursor = self._conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS clipboard_entries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                content TEXT NOT NULL,
                content_type TEXT DEFAULT 'Plain Text',
                title TEXT,
                snippet TEXT,
                source_app TEXT DEFAULT 'Unknown',
                char_count INTEGER DEFAULT 0,
                copy_count INTEGER DEFAULT 1,
                url_source TEXT,
                tags TEXT DEFAULT '[]',
                is_pinned INTEGER DEFAULT 0,
                is_favorite INTEGER DEFAULT 0,
                hex_data TEXT,
                html_preview TEXT,
                created_at TEXT NOT NULL,
                modified_at TEXT NOT NULL
            )
        ''')
        
        # Create index for faster searches
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_created_at ON clipboard_entries(created_at)
        ''')
        
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_content_type ON clipboard_entries(content_type)
        ''')
        
        self._conn.commit()
    
    def add_entry(self, entry: ClipboardEntry) -> int:
        """Add a new clipboard entry, returns the entry ID"""
        cursor = self._conn.cursor()
        
        now = datetime.now().isoformat()
        cursor.execute('''
            INSERT INTO clipboard_entries 
            (content, content_type, title, snippet, source_app, char_count, copy_count,
             url_source, tags, is_pinned, is_favorite, hex_data, html_preview, created_at, modified_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            entry.content, entry.content_type.value, entry.title, entry.snippet,
            entry.source_app, entry.char_count, entry.copy_count,
            entry.url_source, json.dumps(entry.tags), int(entry.is_pinned),
            int(entry.is_favorite), entry.hex_data, entry.html_preview,
            now, now
        ))
        
        self._conn.commit()
        return cursor.lastrowid
    
    def update_entry(self, entry: ClipboardEntry):
        """Update an existing entry"""
        cursor = self._conn.cursor()
        now = datetime.now().isoformat()
        
        cursor.execute('''
            UPDATE clipboard_entries SET
                content = ?, content_type = ?, title = ?, snippet = ?,
                source_app = ?, char_count = ?, copy_count = ?,
                url_source = ?, tags = ?, is_pinned = ?, is_favorite = ?,
                hex_data = ?, html_preview = ?, modified_at = ?
            WHERE id = ?
        ''', (
            entry.content, entry.content_type.value, entry.title, entry.snippet,
            entry.source_app, entry.char_count, entry.copy_count,
            entry.url_source, json.dumps(entry.tags), int(entry.is_pinned),
            int(entry.is_favorite), entry.hex_data, entry.html_preview,
            now, entry.id
        ))
        
        self._conn.commit()
    
    def get_all_entries(self, search_query: str = "", content_type: str = None) -> List[ClipboardEntry]:
        """Get all entries with optional filtering"""
        cursor = self._conn.cursor()
        
        query = "SELECT * FROM clipboard_entries WHERE 1=1"
        params = []
        
        if search_query:
            query += " AND (title LIKE ? OR content LIKE ? OR snippet LIKE ? OR tags LIKE ?)"
            search_pattern = f"%{search_query}%"
            params.extend([search_pattern, search_pattern, search_pattern, search_pattern])
        
        if content_type:
            query += " AND content_type = ?"
            params.append(content_type)
        
        # Secondary sort by id ensures stable ordering when created_at timestamps match.
        query += " ORDER BY is_pinned DESC, created_at DESC, id DESC"
        
        cursor.execute(query, params)
        rows = cursor.fetchall()
        
        return [ClipboardEntry.from_row(row) for row in rows]
    
    def get_entry_by_id(self, entry_id: int) -> Optional[ClipboardEntry]:
        """Get a single entry by ID"""
        cursor = self._conn.cursor()
        cursor.execute("SELECT * FROM clipboard_entries WHERE id = ?", (entry_id,))
        row = cursor.fetchone()
        
        if row:
            return ClipboardEntry.from_row(row)
        return None
    
    def delete_entry(self, entry_id: int):
        """Delete a single entry"""
        cursor = self._conn.cursor()
        cursor.execute("DELETE FROM clipboard_entries WHERE id = ?", (entry_id,))
        self._conn.commit()
    
    def delete_all_entries(self):
        """Delete all entries"""
        cursor = self._conn.cursor()
        cursor.execute("DELETE FROM clipboard_entries")
        self._conn.commit()
    
    def increment_copy_count(self, entry_id: int):
        """Increment the copy count for an entry"""
        cursor = self._conn.cursor()
        cursor.execute('''
            UPDATE clipboard_entries SET copy_count = copy_count + 1, modified_at = ?
            WHERE id = ?
        ''', (datetime.now().isoformat(), entry_id))
        self._conn.commit()
    
    def toggle_favorite(self, entry_id: int) -> bool:
        """Toggle favorite status, returns new status"""
        cursor = self._conn.cursor()
        cursor.execute("SELECT is_favorite FROM clipboard_entries WHERE id = ?", (entry_id,))
        row = cursor.fetchone()
        
        if row:
            new_status = not bool(row[0])
            cursor.execute('''
                UPDATE clipboard_entries SET is_favorite = ?, modified_at = ?
                WHERE id = ?
            ''', (int(new_status), datetime.now().isoformat(), entry_id))
            self._conn.commit()
            return new_status
        return False
    
    def toggle_pin(self, entry_id: int) -> bool:
        """Toggle pin status, returns new status"""
        cursor = self._conn.cursor()
        cursor.execute("SELECT is_pinned FROM clipboard_entries WHERE id = ?", (entry_id,))
        row = cursor.fetchone()
        
        if row:
            new_status = not bool(row[0])
            cursor.execute('''
                UPDATE clipboard_entries SET is_pinned = ?, modified_at = ?
                WHERE id = ?
            ''', (int(new_status), datetime.now().isoformat(), entry_id))
            self._conn.commit()
            return new_status
        return False
    
    def cleanup_old_entries(self, days: int = 60):
        """Remove entries older than specified days"""
        cutoff = (datetime.now() - timedelta(days=days)).isoformat()
        cursor = self._conn.cursor()
        cursor.execute('''
            DELETE FROM clipboard_entries 
            WHERE created_at < ? AND is_pinned = 0
        ''', (cutoff,))
        deleted = cursor.rowcount
        self._conn.commit()
        return deleted
    
    def get_entry_count(self) -> int:
        """Get total number of entries"""
        cursor = self._conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM clipboard_entries")
        return cursor.fetchone()[0]
    
    def entry_exists(self, content: str) -> Optional[int]:
        """Check if content already exists, return ID if found"""
        cursor = self._conn.cursor()
        cursor.execute("SELECT id FROM clipboard_entries WHERE content = ?", (content,))
        row = cursor.fetchone()
        return row[0] if row else None
