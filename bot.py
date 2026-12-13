
import json
import logging
import asyncio
from pathlib import Path
from datetime import datetime

from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
)
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

from config import BOT_TOKEN, ADMIN_CHAT_ID, is_admin, VISUAL_STYLES
from scheduler import check_due_tasks
from video_generator import generate_video

logging.basicConfig(level=logging.INFO)

DATA = Path("data")
REFERENCES = DATA / "references"
QUEUE_FILE = DATA / "queue.json"

DATA.mkdir(exist_ok=True)
REFERENCES.mkdir(exist_ok=True)


def load_queue():
    if QUEUE_FILE.exists():
        try:
            return json.loads(
                QUEUE_FILE.read_text(encoding="utf-8")
            )
        except (json.JSONDecodeError, OSError):
            logging.exception("Erreur de lecture de la file")
    return []


def save_queue(items):
    QUEUE_FILE.write_text(
        json.dumps(items, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def authorized(update):
    chat = update.effective_chat
    return bool(chat and is_admin(chat.id))


def panel():
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "🎬 CRÉER UNE VIDÉO",
                callback_data="create",
            )
        ],
        [
            InlineKeyboardButton(
                "🎨 CHOISIR UN STYLE",
                callback_data="styles",
            ),
            InlineKeyboardButton(
                "🖼️ IMAGE",
                callback_data="style",
            ),
        ],
        [
            InlineKeyboardButton(
                "📅 PROGRAMMER",
                callback_data="schedule",
            ),
            InlineKeyboardButton(
                "📂 MES TÂCHES",
                callback_data="queue",
            ),
        ],
        [
            InlineKeyboardButton(
                "🤖 AUTOPOST",
                callback_data="autopost",
            ),
            InlineKeyboardButton(
                "📊 STATISTIQUES",
                callback_data="stats",
            ),
        ],
        [
            InlineKeyboardButton(
                "⚙️ PARAMÈTRES",
                callback_data="settings",
            )
        ],
    ])


def styles_panel():
    buttons = []

    for key, name in VISUAL_STYLES.items():
        buttons.append([
            InlineKeyboardButton(
                f"✨ {name}",
                callback_data=f"visual_{key}",
            )
        ])

    buttons.append([
        InlineKeyboardButton(
            "⬅️ Retour",
            callback_data="home",
        )
    ])

    return InlineKeyboardMarkup(buttons)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not authorized(update):
        return

    context.user_data.setdefault("visual_style", "cinematic")

    await update.message.reply_text(
        "✨ TOUCHLINE STUDIO\n\n"
        "Bienvenue dans ton studio de création IA.\n\n"
        "🎬 Génère tes vidéos verticales\n"
        "🎨 Choisis ton univers visuel\n"
        "🎙️ Ajoute une voix française\n"
        "💬 Génère tes sous-titres\n\n"
        "Sélectionne une action :",
        reply_markup=panel(),
    )


async def get_id(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        f"Ton Chat ID : {update.effective_chat.id}"
    )


async def buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    if not authorized(update):
        return

    action = query.data

    if action == "home":
        await query.message.reply_text(
            "✨ TOUCHLINE STUDIO",
            reply_markup=panel(),
        )

    elif action == "create":
        context.user_data["mode"] = "idea"

        await query.message.reply_text(
            "🎬 Quel est le sujet de ta vidéo ?\n\n"
            "Exemple :\n"
            "Sujet : Les marques de luxe\n"
            "Accroche : Attends, tu savais ça ?\n"
            "Développement : raconte une histoire captivante.\n"
            "Conclusion : pose une question."
        )

    elif action == "styles":
        await query.message.reply_text(
            "🎨 CHOISIS TON STYLE VISUEL",
            reply_markup=styles_panel(),
        )

    elif action.startswith("visual_"):
        selected = action.replace("visual_", "", 1)

        if selected not in VISUAL_STYLES:
            await query.message.reply_text("Style inconnu.")
            return

        context.user_data["visual_style"] = selected

        await query.message.reply_text(
            f"✅ Style sélectionné : {VISUAL_STYLES[selected]}",
            reply_markup=panel(),
        )

    elif action == "style":
        context.user_data["mode"] = "image"

        await query.message.reply_text(
            "🖼️ Envoie une image de référence.\n\n"
            "Elle sera enregistrée dans ton dossier de références."
        )

    elif action == "schedule":
        context.user_data["mode"] = "schedule"

        await query.message.reply_text(
            "📅 Envoie la date et l'heure :\n\n"
            "Format : AAAA-MM-JJ HH:MM\n"
            "Exemple : 2026-12-20 18:30"
        )

    elif action == "queue":
        tasks = load_queue()

        if not tasks:
            text = "📂 Aucune tâche enregistrée."
        else:
            lines = []

            for item in tasks:
                lines.append(
                    f"• {item.get('idea', 'Sans titre')}\n"
                    f"  📅 {item.get('when', '?')}\n"
                    f"  Statut : {item.get('status', 'pending')}"
                )

            text = "📂 TES TÂCHES\n\n" + "\n\n".join(lines)

        await query.message.reply_text(
            text,
            reply_markup=panel(),
        )

    elif action == "autopost":
        await query.message.reply_text(
            "🤖 AUTPOST\n\n"
            "La publication automatique TikTok n'est pas encore "
            "connectée à l'API officielle.\n\n"
            "Ce bouton ne publie aucune vidéo pour le moment.",
            reply_markup=panel(),
        )

    elif action == "stats":
        tasks = load_queue()

        pending = sum(
            1 for task in tasks
            if task.get("status", "pending") == "pending"
        )

        done = sum(
            1 for task in tasks
            if task.get("status") == "done"
        )

        await query.message.reply_text(
            "📊 STATISTIQUES\n\n"
            f"📁 Total : {len(tasks)}\n"
            f"⏳ En attente : {pending}\n"
            f"✅ Terminées : {done}",
            reply_markup=panel(),
        )

    elif action == "settings":
        selected = context.user_data.get(
            "visual_style",
            "cinematic",
        )

        await query.message.reply_text(
            "⚙️ PARAMÈTRES\n\n"
            f"🎨 Style : {VISUAL_STYLES.get(selected, selected)}\n"
            "📱 Format : vertical 9:16\n"
            "🎙️ Voix : française\n"
            "🎬 Export : MP4",
            reply_markup=panel(),
        )


async def receive(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not authorized(update):
        return

    message = update.message
    if not message:
        return

    mode = context.user_data.get("mode")

    if mode == "image" and message.photo:
        photo = message.photo[-1]
        telegram_file = await photo.get_file()

        filename = datetime.now().strftime(
            "reference_%Y%m%d_%H%M%S.jpg"
        )

        await telegram_file.download_to_drive(
            custom_path=str(REFERENCES / filename)
        )

        context.user_data.pop("mode", None)

        await message.reply_text(
            "✅ Image enregistrée dans tes références.\n"
            "Son intégration automatique au rendu reste à développer.",
            reply_markup=panel(),
        )

    elif mode == "idea" and message.text:
        subject = message.text.strip()

        if not subject:
            await message.reply_text("Envoie un sujet valide.")
            return

        selected_style = context.user_data.get(
            "visual_style",
            "cinematic",
        )

        await message.reply_text(
            "🎬 Génération en cours...\n"
            "🖼️ Création des images\n"
            "🎙️ Création de la voix\n"
            "💬 Préparation des sous-titres"
        )

        try:
            video_path = await asyncio.to_thread(
                generate_video,
                subject,
                "data/touchline_video.mp4",
                selected_style,
            )

            with open(video_path, "rb") as video:
                await message.reply_video(
                    video=video,
                    caption="✨ Vidéo créée avec Touchline Studio",
                )

        except Exception:
            logging.exception("Erreur de génération vidéo")

            await message.reply_text(
                "❌ La génération a échoué.\n\n"
                "Vérifie les secrets Cloudflare, les dépendances "
                "et les logs GitHub Actions."
            )

        finally:
            context.user_data.pop("mode", None)

    elif mode == "schedule" and message.text:
        try:
            date = datetime.strptime(
                message.text.strip(),
                "%Y-%m-%d %H:%M",
            )

            if date <= datetime.now():
                raise ValueError

            tasks = load_queue()

            tasks.append({
                "idea": "Nouvelle tâche",
                "when": date.strftime("%Y-%m-%d %H:%M"),
                "status": "pending",
            })

            save_queue(tasks)

            context.user_data.pop("mode", None)

            await message.reply_text(
                "✅ Tâche enregistrée dans la file.\n"
                "La publication TikTok automatique reste à connecter.",
                reply_markup=panel(),
            )

        except ValueError:
            await message.reply_text(
                "❌ Format incorrect.\n"
                "Exemple : 2026-12-20 18:30"
            )


def main():
    if not BOT_TOKEN:
        raise RuntimeError("Secret BOT_TOKEN manquant.")

    if ADMIN_CHAT_ID == 0:
        raise RuntimeError("Secret ADMIN_CHAT_ID manquant.")

    app = Application.builder().token(BOT_TOKEN).build()

    app.job_queue.run_repeating(
        check_due_tasks,
        interval=30,
        first=5,
    )

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("id", get_id))
    app.add_handler(CallbackQueryHandler(buttons))

    app.add_handler(
        MessageHandler(
            (filters.PHOTO | filters.TEXT) & ~filters.COMMAND,
            receive,
        )
    )

    logging.info("Touchline Studio démarré.")
    app.run_polling()


if __name__ == "__main__":
    main()
