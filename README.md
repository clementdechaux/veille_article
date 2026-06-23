# 📰 Veille d'articles

Petit outil de veille : on saisit un sujet, l'app récupère les articles des
dernières 24h via Google News, en extrait le contenu et génère un résumé court
de chaque article. Pensé pour préparer une newsletter / un email de veille.

## Fonctionnement

- **Source** : flux RSS de Google News (gratuit, filtré sur les 24 dernières heures).
- **Contenu** : extraction du texte réel de chaque article (trafilatura).
- **Résumés** : générés via l'API Groq (gratuite) ou OpenAI, au choix.
- **Sortie** : lecture à l'écran avec résumé + bloc « Source - Titre + lien »
  copiable article par article pour coller dans un email.

## Lancer en local

```bash
pip install -r requirements.txt
cp .env.example .env          # puis colle ta clé dans .env
python -m streamlit run app.py
```

## Configuration de la clé API

Crée une clé gratuite sur [console.groq.com](https://console.groq.com) puis :

- **En local** : mets-la dans un fichier `.env` :
  ```
  GROQ_API_KEY=gsk_...
  ```
- **Sur Streamlit Cloud** : Settings → Secrets :
  ```
  GROQ_API_KEY = "gsk_..."
  ```

> Le fichier `.env` est ignoré par git (`.gitignore`) — ta clé n'est jamais
> publiée, même sur un repo public.
