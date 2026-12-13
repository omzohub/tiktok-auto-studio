
import json
import logging
import os
import requests

API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
API_URL = "https://api.openai.com/v1/chat/completions"


def generate_script(subject):
    if not API_KEY:
        raise RuntimeError(
            "Secret OPENAI_API_KEY manquant dans GitHub."
        )

    prompt = f"""
Tu es un scénariste professionnel de vidéos courtes.

Écris un script captivant en français sur ce sujet :
{subject}

Contraintes :
- Exactement 4 scènes.
- Une accroche forte dès le début.
- Une narration naturelle et courte.
- Des informations prudentes et vérifiables.
- Aucun fait, chiffre ou citation inventé.
- Une question intéressante à la fin.

Réponds uniquement en JSON avec cette structure :
{{
  "scenes": [
    {{"title": "ACCROCHE", "text": "..."}},
    {{"title": "DÉCOUVERTE", "text": "..."}},
    {{"title": "DÉTAIL", "text": "..."}},
    {{"title": "QUESTION", "text": "..."}}
  ]
}}
"""

    response = requests.post(
        API_URL,
        headers={
            "Authorization": f"Bearer {API_KEY}",
            "Content-Type": "application/json",
        },
        json={
            "model": MODEL,
            "temperature": 0.8,
            "response_format": {"type": "json_object"},
            "messages": [
                {
                    "role": "system",
                    "content": "Tu écris des scripts vidéo en français."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ]
        },
        timeout=90
    )

    if not response.ok:
        logging.error("Erreur API : %s", response.text[:300])
        raise RuntimeError(
            f"Erreur OpenAI : HTTP {response.status_code}"
        )

    try:
        data = response.json()
        content = data["choices"][0]["message"]["content"]
        scenes = json.loads(content)["scenes"]
    except (ValueError, KeyError, TypeError, IndexError) as exc:
        raise RuntimeError("Réponse IA invalide.") from exc

    if not isinstance(scenes, list) or len(scenes) != 4:
        raise RuntimeError("Le script doit contenir 4 scènes.")

    result = []

    for scene in scenes:
        title = str(scene.get("title", "")).strip()
        text = str(scene.get("text", "")).strip()

        if not title or not text:
            raise RuntimeError("Une scène est vide.")

        result.append((title, text))

    return result
