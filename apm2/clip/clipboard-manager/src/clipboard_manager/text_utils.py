import re


_TAG_RE = re.compile(r"<[^>]+>")


def html_to_text(html: str) -> str:
    # Intentionally simple (no external deps). Good enough for clipboard snippets.
    return _TAG_RE.sub("", html or "").strip()


def detect_type(text: str) -> str:
    stripped = (text or "").strip()
    if stripped.startswith("http://") or stripped.startswith("https://"):
        return "url"
    lines = stripped.splitlines()
    if len(lines) > 1:
        code_keywords = (
            "import ",
            "def ",
            "class ",
            "SELECT ",
            "FROM ",
            "INSERT ",
            "UPDATE ",
            "const ",
            "let ",
            "var ",
            "function ",
            "if ",
            "for ",
            "while ",
            "return ",
        )
        if any(kw in stripped for kw in code_keywords):
            return "code"
    if stripped.startswith("npm ") or stripped.startswith("pip ") or stripped.startswith("git "):
        return "code"
    return "text"

