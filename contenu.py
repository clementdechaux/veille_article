"""Récupération du contenu texte réel d'un article web.

Les liens Google News sont des redirections : on suit l'URL finale, puis on
extrait le corps de l'article avec trafilatura (enlève pubs, menus, etc.).
"""

from __future__ import annotations

import requests
import trafilatura

try:
    from googlenewsdecoder import gnewsdecoder
except ImportError:
    gnewsdecoder = None

_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0 Safari/537.36"
    )
}
_TIMEOUT = 12


def extraire_contenu(url: str, max_caracteres: int = 4000) -> str:
    """Retourne le texte principal d'un article, ou "" en cas d'échec.

    Args:
        url: lien de l'article (peut être une redirection Google News).
        max_caracteres: tronque le texte pour limiter les tokens envoyés à l'IA.
    """
    if not url:
        return ""

    # Les liens RSS Google News ne redirigent pas directement vers l'article
    # (ils passent par une page de consentement cookies). On décode d'abord la
    # vraie URL source encodée dans le lien Google News.
    url_reelle = url
    if gnewsdecoder is not None and "news.google.com" in url:
        try:
            res = gnewsdecoder(url)
            if res.get("status") and res.get("decoded_url"):
                url_reelle = res["decoded_url"]
        except Exception:
            pass

    try:
        rep = requests.get(
            url_reelle, headers=_HEADERS, timeout=_TIMEOUT, allow_redirects=True
        )
        rep.raise_for_status()
    except Exception:
        return ""

    try:
        texte = trafilatura.extract(
            rep.text,
            include_comments=False,
            include_tables=False,
            favor_precision=True,
        )
    except Exception:
        texte = None

    if not texte:
        return ""

    texte = texte.strip()
    return texte[:max_caracteres]
