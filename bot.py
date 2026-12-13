
import json
import logging
import asyncio
from pathlib import Path
from datetime import datetime

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

from config import BOT_TOKEN, ADMIN_CHAT_ID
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
            return json.loads(QUEUE_FILE.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            logging.exception("Erreur de lecture de la file")
    return []


def save_queue(items):
    QUEUE_FILE.write_text(
        json.dumps(items, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def authorized(update):
    return (
        ADMIN_CHAT_ID == 0
        or str(update.effective_chat.id) == str(ADMIN_CHAT_ID)
    )


def panel():
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("🎬 Créer une vidéo", callback_data="create"),
            InlineKeyboardButton("🖼️ Style de référence", callback_data="style"),
        ],
        [
            InlineKeyboardButton("📅 Programmer", callback_data="schedule"),
            InlineKeyboardButton("📂 Mes tâches", callback_data="queue"),
        ],
        [
            InlineKeyboardButton("🤖 AutoPost ON/OFF", callback_data="autopost"),
            InlineKeyboardButton("📊 Statistiques", callback_data="stats"),
        ],
        [
            InlineKeyboardButton("⚙️ Paramètres", callback_data="settings"),
        ],
    ])


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not authorized(update):
        return

    await update.message.reply_text(
        "⚫⚪ TOUCHLINE AUTOPOST\n\nBienvenue dans ton panel.",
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

    if action == "create":
        context.user_data["mode"] = "idea"
        await query.message.reply_text("🎬 Envoie le sujet de ta vidéo.")

    elif action == "style":
        context.user_data["mode"] = "image"
        await query.message.reply_text("🖼️ Envoie ton image de référence.")

    elif action == "schedule":
        context.user_data["mode"] = "schedule"
        await query.message.reply_text(
            "📅 Envoie la date et l'heure :\n"
            "Exemple : 2026-12-20 18:30"
        )

    elif action == "queue":
        tasks = load_queue()

        text = "📂 Aucune tâche enregistrée." if not tasks else (
            "📂 TES TÂCHES\n\n" + "\n".join(
                f"• {item.get('idea', 'Sans titre')} — "
                f"{item.get('when', '?')} "
                f"({item.get('status', 'pending')})"
                for item in tasks
            )
        )

        await query.message.reply_text(text, reply_markup=panel())

    elif action == "autopost":
        enabled = not context.application.bot_data.get(
            "autopost_enabled", False
        )
        context.application.bot_data["autopost_enabled"] = enabled

        await query.message.reply_text(
            "AutoPost : " + ("ACTIVÉ" if enabled else "DÉSACTIVÉ")
            + "\nLa publication TikTok officielle reste à connecter.",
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
            f"📊 STATISTIQUES\n\nTâches : {len(tasks)}\n"
            f"En attente : {pending}\nTerminées : {done}",
            reply_markup=panel(),
        )

    elif action == "settings":
        await query.message.reply_text(
            "⚙️ Paramètres Touchline AutoPost",
            reply_markup=panel(),
        )


async def receive(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not authorized(update):
        return

    mode = context.user_data.get("mode")

    if mode == "image" and update.message.photo:
        photo = update.message.photo[-1]
        file = await photo.get_file()

        filename = datetime.now().strftime(
            "reference_%Y%m%d_%H%M%S.jpg"
        )

        await file.download_to_drive(
            custom_path=str(REFERENCES / filename)
        )

        context.user_data.clear()

        await update.message.reply_text(
            "✅ Image de référence enregistrée !",
            reply_markup=panel(),
        )

    elif mode == "idea" and update.message.text:
        subject = update.message.text.strip()

        if not subject:
            await update.message.reply_text("Envoie un sujet valide.")
            return

        await update.message.reply_text(
            "🎬 Génération de ta vidéo en cours..."
        )

        try:
            video_path = await asyncio.to_thread(
                generate_video,
                subject,
            )

            with open(video_path, "rb") as video:
                await update.message.reply_video(
                    video=video,
                    caption="⚫⚪ Vidéo générée par Touchline Studio"
                )

        except Exception:
            logging.exception("Erreur de génération vidéo")
            await update.message.reply_text(
                "❌ Impossible de générer la vidéo. "
                "Vérifie les dépendances et FFmpeg."
            )

        finally:
            context.user_data.clear()

    elif mode == "schedule" and update.message.text:
        try:
            date = datetime.strptime(
                update.message.text.strip(),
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

            context.user_data.clear()

            await update.message.reply_text(
                "✅ Tâche enregistrée.",
                reply_markup=panel(),
            )

        except ValueError:
            await update.message.reply_text(
                "Format incorrect. Exemple : 2026-12-20 18:30"
            )


def main():
    if not BOT_TOKEN:
        raise RuntimeError("Configure BOT_TOKEN dans config.py")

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

    print("Touchline AutoPost démarré.")
    app.run_polling()


if __name__ == "__main__":
    main()
