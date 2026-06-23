"""Cœur de la veille : récupération d'articles via Google News RSS."""

from __future__ import annotations

import urllib.parse
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

import feedparser

try:
    from dotenv import load_dotenv

    load_dotenv()  # charge OPENAI_API_KEY depuis .env si présent
except ImportError:
    pass

from resume import resumer

# Flux RSS de recherche Google News (FR / France).
# hl = langue, gl = pays, ceid = combinaison pays:langue
_RSS_BASE = "https://news.google.com/rss/search"


@dataclass
class Article:
    titre: str
    lien: str
    source: str
    date: datetime | None
    resume: str

    @property
    def date_str(self) -> str:
        if self.date is None:
            return "date inconnue"
        return self.date.astimezone().strftime("%d/%m/%Y %H:%M")


def _build_url(sujet: str, langue: str, pays: str, heures: int) -> str:
    """Construit l'URL du flux RSS Google News pour un sujet donné.

    On ajoute l'opérateur natif `when:Nd` / `when:Nh` à la requête : il force
    Google News à ne renvoyer que des articles récents (sinon, sur un sujet
    générique, Google renvoie des articles de fond parfois vieux de plusieurs
    mois, qui sont ensuite tous écartés par le filtre de date).
    """
    # when: ne gère bien que les heures (<=24) et les jours.
    fenetre = f"{heures}h" if heures <= 24 else f"{max(1, round(heures / 24))}d"
    query = urllib.parse.quote(f"{sujet} when:{fenetre}")
    ceid = f"{pays}:{langue}"
    return f"{_RSS_BASE}?q={query}&hl={langue}&gl={pays}&ceid={ceid}"


def _parse_date(entry) -> datetime | None:
    """Extrait une date timezone-aware depuis une entrée feedparser."""
    parsed = entry.get("published_parsed") or entry.get("updated_parsed")
    if parsed is None:
        return None
    # published_parsed est en UTC (struct_time).
    return datetime(*parsed[:6], tzinfo=timezone.utc)


def _nettoyer_resume(entry) -> str:
    """Récupère un résumé lisible depuis l'entrée RSS (sans HTML)."""
    import html
    import re

    brut = entry.get("summary", "") or entry.get("description", "")
    # Google News emballe souvent le résumé dans du HTML (liens, balises).
    texte = re.sub(r"<[^>]+>", " ", brut)
    texte = html.unescape(texte)  # &nbsp;, &amp;, etc.
    texte = re.sub(r"\s+", " ", texte).strip()
    return texte


def chercher_articles(
    sujet: str,
    heures: int = 24,
    langue: str = "fr",
    pays: str = "FR",
    limite: int = 30,
    avec_resume: bool = False,
) -> list[Article]:
    """Retourne les articles publiés dans les `heures` dernières heures sur `sujet`.

    Args:
        sujet: le sujet de veille, ex. "fête de la musique 2026".
        heures: fenêtre temporelle (24h par défaut).
        langue / pays: localisation Google News.
        limite: nombre max d'articles renvoyés.
    """
    if not sujet.strip():
        return []

    url = _build_url(sujet, langue, pays, heures)
    flux = feedparser.parse(url)

    seuil = datetime.now(timezone.utc) - timedelta(hours=heures)
    articles: list[Article] = []

    for entry in flux.entries:
        date = _parse_date(entry)
        # On ne garde que ce qui est dans la fenêtre. Si pas de date, on garde
        # par prudence (Google renvoie surtout du récent quand on trie ainsi).
        if date is not None and date < seuil:
            continue

        # La source est souvent disponible dans entry.source.title.
        source = ""
        if "source" in entry and isinstance(entry.source, dict):
            source = entry.source.get("title", "")
        if not source:
            source = entry.get("author", "") or "Source inconnue"

        articles.append(
            Article(
                titre=entry.get("title", "(sans titre)"),
                lien=entry.get("link", ""),
                source=source,
                date=date,
                resume=_nettoyer_resume(entry),
            )
        )

    # Tri du plus récent au plus ancien (dates inconnues à la fin).
    articles.sort(
        key=lambda a: a.date or datetime.min.replace(tzinfo=timezone.utc),
        reverse=True,
    )
    articles = articles[:limite]

    # Résumés OpenAI optionnels : on va chercher le vrai contenu de chaque
    # article puis on le résume en 2-3 lignes. Sans le contenu réel, l'IA ne
    # ferait que paraphraser le titre — d'où l'extraction de page.
    # Si la clé n'est pas configurée, resumer() renvoie "" et on garde
    # l'extrait RSS d'origine.
    if avec_resume:
        from contenu import extraire_contenu

        for art in articles:
            contenu = extraire_contenu(art.lien)
            # Si l'extraction échoue, on retombe sur l'extrait RSS comme contexte.
            r = resumer(art.titre, contenu or art.resume)
            if r:
                art.resume = r

    return articles


if __name__ == "__main__":
    import sys

    sujet = " ".join(sys.argv[1:]) or "fête de la musique 2026"
    for i, art in enumerate(chercher_articles(sujet), 1):
        print(f"\n{i}. {art.titre}")
        print(f"   {art.source} — {art.date_str}")
        print(f"   {art.lien}")
        if art.resume:
            print(f"   {art.resume[:200]}")
