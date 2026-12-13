
# 🎬 Touchline Studio

Assistant Telegram de création et de préparation de vidéos verticales.

## Fonctionnalités actuelles

- Panel Telegram avec boutons
- Choix du style visuel
- Génération d'images avec Cloudflare
- Voix française avec Edge TTS
- Sous-titres animés
- Montage vidéo MP4 avec FFmpeg
- File d'attente et rappels

## Installation

```bash
pip install -r requirements.txt
python bot.py
```

FFmpeg doit être installé sur la machine.

## Configuration GitHub

Ajouter ces secrets dans Settings > Secrets and variables > Actions :

- BOT_TOKEN
- ADMIN_CHAT_ID
- CLOUDFLARE_ACCOUNT_ID
- CLOUDFLARE_API_TOKEN

Ne jamais publier les valeurs de ces secrets.

## Limites actuelles

- Les scènes utilisent des images animées, pas encore de véritables séquences vidéo IA.
- La publication automatique TikTok n'est pas encore intégrée.
- Les images de référence ne sont pas encore utilisées dans le rendu.
- GitHub Actions n'est pas un hébergement permanent.

## Lancement

Dans GitHub > Actions > Touchline Studio, lancer le workflow manuellement avec Run workflow.
