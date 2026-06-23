"""Génération de résumés courts via une API compatible OpenAI.

Deux fournisseurs possibles, par ordre de priorité :
  - Groq (gratuit) : variable GROQ_API_KEY
  - OpenAI (payant) : variable OPENAI_API_KEY

Les clés sont lues depuis un fichier .env (jamais commité). Groq utilise la
même interface que le SDK OpenAI, il suffit de pointer la base_url.
"""

from __future__ import annotations

import os

from openai import OpenAI

_GROQ_URL = "https://api.groq.com/openai/v1"
# Modèles par défaut selon le fournisseur.
_MODELE_GROQ = "llama-3.3-70b-versatile"
_MODELE_OPENAI = "gpt-4o-mini"

_client: OpenAI | None = None
_MODELE: str = _MODELE_OPENAI  # ajusté dans _get_client selon le fournisseur

# Dernière erreur d'API rencontrée (pour information dans l'UI). "" si tout va bien.
derniere_erreur: str = ""


def _cle_valide(cle: str) -> bool:
    cle = cle.strip()
    return bool(cle) and not cle.startswith("sk-...") and cle not in ("sk-", "gsk_...")


def _get_client() -> OpenAI | None:
    """Retourne un client (Groq en priorité, sinon OpenAI), ou None."""
    global _client, _MODELE
    if _client is not None:
        return _client

    cle_groq = os.environ.get("GROQ_API_KEY", "")
    cle_openai = os.environ.get("OPENAI_API_KEY", "")

    if _cle_valide(cle_groq):
        _MODELE = _MODELE_GROQ
        _client = OpenAI(api_key=cle_groq.strip(), base_url=_GROQ_URL)
    elif _cle_valide(cle_openai):
        _MODELE = _MODELE_OPENAI
        _client = OpenAI(api_key=cle_openai.strip())
    else:
        return None

    return _client


def resumer(titre: str, contexte: str = "") -> str:
    """Résume un article en 2-3 lignes en français.

    Args:
        titre: le titre de l'article.
        contexte: extrait/description disponible (optionnel).

    Returns:
        Un résumé court, ou une chaîne vide si l'API n'est pas configurée
        ou en cas d'erreur (le bot reste fonctionnel sans résumé).
    """
    client = _get_client()
    if client is None:
        return ""

    contenu = f"Titre : {titre}"
    if contexte:
        contenu += f"\n\nContenu de l'article :\n{contexte}"

    try:
        reponse = client.chat.completions.create(
            model=_MODELE,
            temperature=0.3,
            max_tokens=220,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Tu es un assistant de veille média. À partir du contenu "
                        "de l'article fourni, rédige un résumé informatif de 2 à 3 "
                        "phrases complètes en français, qui apporte les faits "
                        "essentiels (qui, quoi, où, quand, chiffres clés). "
                        "Interdictions : ne te contente JAMAIS de reformuler le "
                        "titre, n'ajoute pas de phrase d'introduction du type "
                        "« cet article parle de », et n'invente rien qui ne soit "
                        "pas dans le contenu. Si le contenu est trop maigre pour "
                        "un vrai résumé, écris une phrase factuelle à partir de "
                        "ce qui est disponible."
                    ),
                },
                {"role": "user", "content": contenu},
            ],
        )
        return (reponse.choices[0].message.content or "").strip()
    except Exception as e:
        # On ne casse jamais la veille à cause d'un échec de résumé, mais on
        # mémorise l'erreur pour l'afficher dans l'interface.
        global derniere_erreur
        nom = type(e).__name__
        if "insufficient_quota" in str(e) or nom == "RateLimitError":
            derniere_erreur = (
                "Quota OpenAI épuisé (erreur 429). Ajoute du crédit sur "
                "platform.openai.com/settings/organization/billing."
            )
        else:
            derniere_erreur = f"Erreur OpenAI : {nom}"
        return ""
