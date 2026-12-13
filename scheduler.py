
import json
import logging
from datetime import datetime
from pathlib import Path

from config import ADMIN_CHAT_ID

QUEUE_FILE = Path("data/queue.json")


async def check_due_tasks(context):
    """Repère les tâches programmées arrivées à échéance."""
    if not QUEUE_FILE.exists():
        return

    try:
        tasks = json.loads(QUEUE_FILE.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        logging.exception("Impossible de lire la file d'attente")
        return

    now = datetime.now()
    changed = False

    for task in tasks:
        if task.get("status", "pending") != "pending":
            continue

        try:
            due = datetime.strptime(task["when"], "%Y-%m-%d %H:%M")
        except (KeyError, ValueError):
            continue

        if due <= now:
            task["status"] = "done"
            changed = True

            await context.bot.send_message(
                chat_id=ADMIN_CHAT_ID,
                text="⏰ Une tâche programmée est arrivée à échéance !\n"
                     "La publication TikTok automatique reste à connecter."
            )

    if changed:
        QUEUE_FILE.write_text(
            json.dumps(tasks, ensure_ascii=False, indent=2),
            encoding="utf-8"
        )
