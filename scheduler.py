
import json
import logging
from pathlib import Path
from datetime import datetime

from config import ADMIN_CHAT_ID

QUEUE_FILE = Path("data/queue.json")

logging.basicConfig(level=logging.INFO)


def load_queue():
    if not QUEUE_FILE.exists():
        return []

    try:
        return json.loads(
            QUEUE_FILE.read_text(encoding="utf-8")
        )
    except (json.JSONDecodeError, OSError):
        logging.exception("Impossible de lire la file.")
        return []


def save_queue(tasks):
    QUEUE_FILE.parent.mkdir(parents=True, exist_ok=True)

    QUEUE_FILE.write_text(
        json.dumps(tasks, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


async def check_due_tasks(context):
    if ADMIN_CHAT_ID == 0:
        logging.warning("ADMIN_CHAT_ID manquant.")
        return

    tasks = load_queue()
    now = datetime.now()
    changed = False

    for task in tasks:
        if task.get("status", "pending") != "pending":
            continue

        try:
            scheduled_date = datetime.strptime(
                task["when"],
                "%Y-%m-%d %H:%M",
            )
        except (KeyError, ValueError):
            task["status"] = "invalid"
            changed = True
            continue

        if scheduled_date <= now:
            await context.bot.send_message(
                chat_id=ADMIN_CHAT_ID,
                text=(
                    "⏰ RAPPEL TOUCHLINE STUDIO\n\n"
                    f"🎬 Tâche : {task.get('idea', 'Sans titre')}\n"
                    f"📅 Prévue : {task.get('when')}\n\n"
                    "La tâche est arrivée à échéance.\n"
                    "La publication TikTok automatique n'est pas encore connectée."
                ),
            )

            task["status"] = "notified"
            changed = True

    if changed:
        save_queue(tasks)
