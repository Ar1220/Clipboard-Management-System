from pathlib import Path
import json
import time
import hashlib


class Storage:
    RETENTION_DAYS = 15

    def __init__(self):
        self.data_dir = Path.home() / ".clipboard-manager"
        self.data_dir.mkdir(exist_ok=True)
        self.history_file = self.data_dir / "history.json"
        self.images_dir = self.data_dir / "images"
        self.images_dir.mkdir(exist_ok=True)
        self._data = self._load()
        self._prune_expired()

    def _load(self):
        if self.history_file.exists():
            try:
                with open(self.history_file, encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return {
            "history": [],
            "snippets": [
                {"content": "Thank you! Let me know if you need anything else.", "type": "text", "pinned": False},
                {"content": "npm install tailwindcss @tailwindcss/vite", "type": "code", "pinned": False},
                {"content": "https://figma.com", "type": "url", "pinned": False},
            ],
            "emojis": ["😂", "👍", "❤️", "🔥", "✨", "🙏"],
        }

    def _save(self):
        self._prune_expired()
        with open(self.history_file, "w", encoding="utf-8") as f:
            json.dump(self._data, f, indent=2, ensure_ascii=False)

    def _prune_expired(self):
        cutoff = time.time() - (self.RETENTION_DAYS * 24 * 60 * 60)
        before = list(self._data.get("history", []))
        keep = []
        removed_image_paths = []

        for item in before:
            ts = item.get("timestamp", 0) or 0
            pinned = bool(item.get("pinned", False))
            if pinned or ts >= cutoff:
                keep.append(item)
                continue
            if item.get("type") == "image" and item.get("image_path"):
                removed_image_paths.append(item["image_path"])

        if len(keep) == len(before):
            return

        self._data["history"] = keep
        self._trim()
        self._cleanup_images(removed_image_paths)

    def _cleanup_images(self, removed_paths=None):
        removed_paths = removed_paths or []
        referenced = set()
        for item in self._data.get("history", []):
            p = item.get("image_path")
            if p:
                referenced.add(str(p))

        # Delete files that were removed from history and are not referenced anymore.
        for p in removed_paths:
            if not p or str(p) in referenced:
                continue
            try:
                path = Path(p).expanduser()
                if not path.exists():
                    continue
                if self.images_dir.resolve() not in path.resolve().parents:
                    continue
                path.unlink(missing_ok=True)
            except Exception:
                pass

    def add_item(self, content, item_type="text", image_path=None):
        if not content and not image_path:
            return None

        self._prune_expired()
        if item_type == "image" and image_path:
            hash_basis = f"{content or ''}|{image_path}"
        else:
            hash_basis = content or image_path or ""
        content_hash = hashlib.md5(hash_basis.encode()).hexdigest()[:12]
        for item in self._data["history"]:
            if item.get("hash") == content_hash:
                item["timestamp"] = time.time()
                self._save()
                return item

        item = {
            "id": f"{int(time.time() * 1000)}-{content_hash}",
            "type": item_type,
            "content": content,
            "hash": content_hash,
            "timestamp": time.time(),
            "pinned": False,
            "image_path": str(image_path) if image_path else None,
        }
        self._data["history"].insert(0, item)
        self._trim()
        self._save()
        return item

    def _trim(self):
        pinned = [i for i in self._data["history"] if i.get("pinned")]
        unpinned = [i for i in self._data["history"] if not i.get("pinned")]
        if len(unpinned) > 200:
            unpinned = unpinned[:200]
        self._data["history"] = pinned + unpinned
        self._data["history"].sort(
            key=lambda x: (-int(x.get("pinned", False)), -x.get("timestamp", 0))
        )

    def get_history(self, search=""):
        self._prune_expired()
        items = self._data["history"]
        if search:
            search_lower = search.lower()
            items = [
                i
                for i in items
                if search_lower in i.get("content", "").lower()
                or search_lower in i.get("type", "").lower()
            ]
        return items

    def toggle_pin(self, item_id):
        for item in self._data["history"]:
            if item["id"] == item_id:
                item["pinned"] = not item.get("pinned", False)
                break
        self._trim()
        self._save()

    def clear_all(self):
        self._data["history"] = [i for i in self._data["history"] if i.get("pinned")]
        self._save()

    def delete_item(self, item_id):
        self._data["history"] = [i for i in self._data["history"] if i["id"] != item_id]
        self._save()

    def get_snippets(self):
        return self._data.get("snippets", [])

    def get_emojis(self):
        return self._data.get("emojis", [])
