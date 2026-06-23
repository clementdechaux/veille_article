"""Interface Streamlit de veille d'articles.

Lancer avec :  streamlit run app.py
"""

import os

import streamlit as st

try:
    from dotenv import load_dotenv

    load_dotenv()  # en local : charge .env
except ImportError:
    pass

# Sur Streamlit Community Cloud, il n'y a pas de .env : les clés viennent des
# "Secrets" (st.secrets). On les recopie dans l'environnement pour que le reste
# du code (qui lit os.environ) fonctionne à l'identique en local et en ligne.
try:
    for _nom in ("GROQ_API_KEY", "OPENAI_API_KEY"):
        if _nom in st.secrets and not os.environ.get(_nom):
            os.environ[_nom] = str(st.secrets[_nom])
except Exception:
    pass

from veille import chercher_articles

def _cle_ok_pour(nom: str, prefixe_modele: str) -> bool:
    v = os.environ.get(nom, "").strip()
    return bool(v) and not v.startswith(prefixe_modele)


# Une clé valide chez l'un OU l'autre fournisseur suffit (Groq prioritaire).
_cle_ok = _cle_ok_pour("GROQ_API_KEY", "gsk_...") or _cle_ok_pour(
    "OPENAI_API_KEY", "sk-..."
)

st.set_page_config(page_title="Veille d'articles", page_icon="📰", layout="centered")

st.title("📰 Veille d'articles")
st.caption("Sélection d'articles récents sur un sujet, via Google News.")

with st.form("recherche"):
    sujet = st.text_input(
        "Sujet de veille",
        placeholder="ex. : fête de la musique 2026",
    )
    # Fenêtre fixée à 24h (pas de choix).
    heures = 24
    limite = st.slider("Nombre d'articles", min_value=5, max_value=10, value=7, step=1)

    avec_resume = st.checkbox(
        "Résumés IA (2-3 lignes via OpenAI)",
        value=_cle_ok,
        disabled=not _cle_ok,
        help=(
            "Détecté : clé API configurée (Groq ou OpenAI)."
            if _cle_ok
            else "Aucune clé GROQ_API_KEY / OPENAI_API_KEY dans .env — résumés bruts du flux RSS."
        ),
    )
    lancer = st.form_submit_button("Lancer la veille", type="primary")

if lancer:
    if not sujet.strip():
        st.warning("Entre un sujet pour lancer la veille.")
        st.stop()

    with st.spinner(f"Recherche d'articles sur « {sujet} »…"):
        articles = chercher_articles(
            sujet, heures=heures, limite=limite, avec_resume=avec_resume
        )

    if not articles:
        st.info(
            f"Aucun article trouvé sur « {sujet} » dans les {heures} dernières heures. "
            "Essaie d'élargir la fenêtre ou de reformuler le sujet."
        )
        st.stop()

    st.success(f"{len(articles)} article(s) trouvé(s) dans les {heures} dernières heures.")

    # Si les résumés IA étaient demandés mais ont échoué, on le dit clairement.
    if avec_resume:
        import resume as _resume

        if _resume.derniere_erreur:
            st.warning(
                f"⚠️ Résumés IA indisponibles — {_resume.derniere_erreur} "
                "Les textes affichés ci-dessous sont les extraits bruts du flux RSS."
            )

    # Titre de section = le sujet recherché, en gras (comme dans l'email).
    st.markdown(f"## **{sujet}**")
    st.caption(
        "Survole un article et clique l'icône de copie (en haut à droite du "
        "bloc gris) pour le coller dans ton email. Fais ton tri à la copie."
    )

    for art in articles:
        # Ligne d'en-tête lisible : Source - Titre (cliquable), avec la date.
        st.markdown(f"**{art.source}** — [{art.titre}]({art.lien})")
        st.caption(f"🕒 Publié le {art.date_str}")
        if art.resume:
            st.write(art.resume)

        # Bloc copiable de CET article : format email synthétique, SANS résumé.
        bloc = f"{art.source} - {art.titre}\n{art.lien}"
        st.code(bloc, language=None)

        st.divider()
