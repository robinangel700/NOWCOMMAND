"""Blackletter faces for NOWCOMMAND books.

Grenze Gotisch carries titles and headings because Robin finds pure
blackletter hard to read and chose this legible Gothic face.
UnifrakturMaguntia carries the wordmark. Both are SIL Open Font
Licensed; the license texts sit in backend/assets/fonts. The font
files themselves are fetched once from Google Fonts and cached beside
the licenses, so the repository stays text-only.
"""
import os
import urllib.request

_FONT_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "fonts"
)
_FACES = {
    "GrenzeGotisch-Bold": (
        "GrenzeGotisch-Bold.ttf",
        "https://fonts.gstatic.com/s/grenzegotisch/v20/Fh4hPjjqNDz1osh_jX9YfjudpBJBNV5y5wf_k1i5yDhUcA.ttf",
    ),
    "GrenzeGotisch-ExtraBold": (
        "GrenzeGotisch-ExtraBold.ttf",
        "https://fonts.gstatic.com/s/grenzegotisch/v20/Fh4hPjjqNDz1osh_jX9YfjudpBJBNV5y5wf_k1i5rzhUcA.ttf",
    ),
    "UnifrakturMaguntia": (
        "UnifrakturMaguntia.ttf",
        "https://fonts.gstatic.com/s/unifrakturmaguntia/v22/WWXPlieVYwiGNomYU-ciRLRvEmK7oaVunw.ttf",
    ),
}
_registered = False


def _ensure_file(filename: str, url: str) -> str:
    path = os.path.join(_FONT_DIR, filename)
    if os.path.exists(path) and os.path.getsize(path) > 10000:
        return path
    try:
        os.makedirs(_FONT_DIR, exist_ok=True)
        request = urllib.request.Request(url, headers={"User-Agent": "NOWCOMMAND"})
        with urllib.request.urlopen(request, timeout=20) as response:
            data = response.read()
        if len(data) > 10000:
            with open(path, "wb") as handle:
                handle.write(data)
            return path
    except Exception:
        pass
    return ""


def register_blackletter() -> dict:
    """Register the blackletter faces; fall back to Times if unavailable."""
    global _registered
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    names = {}
    for name, (filename, url) in _FACES.items():
        path = _ensure_file(filename, url)
        if path:
            if not _registered:
                try:
                    pdfmetrics.registerFont(TTFont(name, path))
                except Exception:
                    pass
            names[name] = name
        else:
            names[name] = "Times-Bold"
    _registered = True
    return names
