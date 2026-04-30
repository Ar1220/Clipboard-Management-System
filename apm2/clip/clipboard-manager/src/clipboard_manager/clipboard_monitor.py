import hashlib
import time

from PySide6.QtCore import QObject, Signal, QTimer, QBuffer, QByteArray, QIODevice
from PySide6.QtGui import QImage, QPixmap, QClipboard
from PySide6.QtWidgets import QApplication

from clipboard_manager.text_utils import detect_type, html_to_text

class ClipboardMonitor(QObject):
    new_text = Signal(str, str)   # content, item_type
    new_image = Signal(object)    # QImage

    def __init__(self, parent=None):
        super().__init__(parent)
        self.clipboard = QApplication.clipboard()
        self.last_text = ""
        self.last_image_hash = ""
        self._last_text_hash = ""
        self._last_image_fp = None
        self._suppress_until = 0.0
        self._init_values()
        self.clipboard.dataChanged.connect(self._on_change)
        # Fallback polling for Wayland / unreliable dataChanged
        self._poll_timer = QTimer(self)
        self._poll_timer.timeout.connect(self._poll)
        self._poll_timer.start(250)

    def _init_values(self):
        text = self._read_text() or ""
        self.last_text = text
        img = self._read_image()
        if not img.isNull():
            self._last_image_fp = self._image_fingerprint(img)
            # Hash only once during init; future checks avoid re-hashing unless needed.
            self.last_image_hash = self._image_hash(img)
        self._last_text_hash = self._text_hash(text)

    def _on_change(self):
        self._check(source="signal")

    def _poll(self):
        self._check(source="poll")

    def _check(self, source: str):
        # When we programmatically set clipboard content from the app UI,
        # ignore the resulting transient clipboard change events.
        if time.monotonic() < self._suppress_until:
            text = self._read_text() or ""
            img = self._read_image()
            self.last_text = text
            self._last_text_hash = self._text_hash(text)
            if not img.isNull():
                self._last_image_fp = self._image_fingerprint(img)
            return

        text = self._read_text() or ""
        img = self._read_image()
        text_hash = self._text_hash(text)

        # Text: treat "signal + same text" as a re-copy so storage can bump it.
        if text and (text_hash != self._last_text_hash or (source == "signal" and text_hash == self._last_text_hash)):
            self.last_text = text
            self._last_text_hash = text_hash
            item_type = detect_type(text)
            self.new_text.emit(text, item_type)
        else:
            # Keep state in sync even when no new item is emitted.
            self.last_text = text
            self._last_text_hash = text_hash

        # Images: hashing/PNG serialization can be expensive, especially when the
        # clipboard currently holds a large image. Avoid doing it on every poll.
        if img.isNull():
            return

        fp = self._image_fingerprint(img)
        fp_changed = fp != self._last_image_fp
        should_hash = fp_changed or source in ("signal", "manual")
        if not should_hash:
            return

        h = self._image_hash(img)
        self._last_image_fp = fp
        if h != self.last_image_hash:
            self.last_image_hash = h
            self.new_image.emit(img)

    def sync_now(self):
        # Public helper: force a read of the clipboard and emit signals if changed.
        # Useful on Wayland where clipboard updates may be delivered only when focused.
        self._check(source="manual")

    def _read_text(self) -> str:
        """
        Read clipboard text more robustly than QClipboard.text() alone.
        Some apps primarily populate HTML; Qt can still expose a derived text
        via mimeData(), and if not, we fall back to a very small HTML->text.
        """
        try:
            mime = self.clipboard.mimeData(QClipboard.Clipboard)
            if mime is not None:
                t = mime.text() or ""
                if t:
                    return t
                html = getattr(mime, "html", lambda: "")() or ""
                if html:
                    return html_to_text(html)
        except Exception:
            pass
        try:
            return self.clipboard.text() or ""
        except Exception:
            return ""

    def _read_image(self) -> QImage:
        """
        Read clipboard image robustly, falling back to raw mime image data.
        Some screenshot tools expose only image/* mime data on Wayland.
        """
        try:
            img = self.clipboard.image(QClipboard.Clipboard)
            if img is not None and not img.isNull():
                return img
        except Exception:
            pass
        try:
            img = self.clipboard.image()
            if img is not None and not img.isNull():
                return img
        except Exception:
            pass
        try:
            mime = self.clipboard.mimeData(QClipboard.Clipboard)
            if mime is None:
                return QImage()
            if hasattr(mime, "hasImage") and mime.hasImage():
                data = mime.imageData()
                if isinstance(data, QImage):
                    return data
                if isinstance(data, QPixmap):
                    return data.toImage()
            for fmt, hint in (("image/png", "PNG"), ("image/jpeg", "JPG"), ("image/jpg", "JPG")):
                if hasattr(mime, "hasFormat") and mime.hasFormat(fmt):
                    ba = mime.data(fmt)
                    if ba:
                        return QImage.fromData(bytes(ba), hint)
        except Exception:
            pass
        return QImage()

    def _text_hash(self, text: str) -> str:
        if not text:
            return ""
        return hashlib.md5(text.encode("utf-8", errors="ignore")).hexdigest()

    def _image_bytes(self, image: QImage) -> bytes:
        # PNG serialization is stable enough here and avoids platform-specific
        # raw-pixel layout quirks.
        out = QByteArray()
        buf = QBuffer(out)
        buf.open(QIODevice.WriteOnly)
        image.save(buf, "PNG")
        buf.close()
        return bytes(out)

    def _image_fingerprint(self, image: QImage):
        # Cheap fingerprint used to decide whether we should do expensive hashing.
        try:
            size_bytes = image.sizeInBytes()
        except Exception:
            size_bytes = None
        fmt = image.format()
        try:
            fmt_val = int(fmt)
        except Exception:
            fmt_val = getattr(fmt, "value", fmt)
        return (image.width(), image.height(), fmt_val, size_bytes)

    def _image_hash(self, image: QImage):
        # Use content hash so same-size images don't get dropped.
        try:
            b = self._image_bytes(image)
            return hashlib.md5(b).hexdigest()
        except Exception:
            return f"{image.width()}x{image.height()}x{image.format()}"

    def set_text(self, text):
        # Suppress events triggered by our own clipboard writes.
        self._suppress_until = time.monotonic() + 0.35
        self.clipboard.setText(text)
        self.last_text = text
        self._last_text_hash = self._text_hash(text or "")

    def set_image(self, image: QImage):
        self._suppress_until = time.monotonic() + 0.35
        self.clipboard.setImage(image)
        self._last_image_fp = self._image_fingerprint(image)
        self.last_image_hash = self._image_hash(image)
