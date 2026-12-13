
import os
import re
import base64
import subprocess
import textwrap
from pathlib import Path

import requests
from PIL import Image, ImageDraw, ImageFont

# FORMAT VIDEO
WIDTH = 720
HEIGHT = 1280
DURATION = 3
FPS = 30

# DOSSIERS
DATA_DIR = Path("data")
FRAMES_DIR = DATA_DIR / "video_frames"

# CLOUDFLARE
ACCOUNT_ID = os.getenv("CLOUDFLARE_ACCOUNT_ID")
API_TOKEN = os.getenv("CLOUDFLARE_API_TOKEN")
MODEL = "@cf/black-forest-labs/flux-1-schnell"


def extract_section(text, label):
    pattern = rf"{label}\s*:\s*(.*?)(?=\n\S[^:\n]*\s*:|$)"
    match = re.search(pattern, text, re.I | re.S)
    return match.group(1).strip() if match else ""


def build_script(subject):
    topic = extract_section(subject, "Sujet") or subject.strip()

    hook = extract_section(subject, "Accroche")
    story = extract_section(subject, "Développement")
    ending = extract_section(subject, "Conclusion")

    return [
        ("INTRODUCTION", hook or f"Imagine : {topic}"),
        ("L'HISTOIRE", story or f"Découvrons l'histoire de {topic}."),
        (
            "LE MOMENT FORT",
            f"Voici ce qu'il faut retenir sur {topic}."
        ),
        ("ET TOI ?", ending or "Qu'en penses-tu ?"),
    ]


def generate_image(prompt, destination):
    if not ACCOUNT_ID or not API_TOKEN:
        raise RuntimeError(
            "Les secrets Cloudflare sont manquants."
        )

    url = (
        "https://api.cloudflare.com/client/v4/accounts/"
        f"{ACCOUNT_ID}/ai/run/{MODEL}"
    )

    response = requests.post(
        url,
        headers={
            "Authorization": f"Bearer {API_TOKEN}",
            "Content-Type": "application/json",
        },
        json={"prompt": prompt},
        timeout=180,
    )

    if not response.ok:
        raise RuntimeError(
            f"Cloudflare erreur {response.status_code}: "
            f"{response.text[:500]}"
        )

    try:
        data = response.json()
    except ValueError:
        raise RuntimeError(
            "Cloudflare a renvoyé une réponse illisible."
        )

    image_data = data.get("result", {}).get("image")

    if not image_data:
        raise RuntimeError(
            "Cloudflare n'a pas renvoyé d'image."
        )

    try:
        image_bytes = base64.b64decode(image_data)
    except Exception as error:
        raise RuntimeError(
            "Impossible de décoder l'image reçue."
        ) from error

    destination.parent.mkdir(exist_ok=True, parents=True)
    destination.write_bytes(image_bytes)


def get_font(size, bold=False):
    path = (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
        if bold else
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    )

    if Path(path).exists():
        return ImageFont.truetype(path, size)

    return ImageFont.load_default()


def make_scene(title, description, prompt, number, total):
    image_path = FRAMES_DIR / f"background_{number}.jpg"

    generate_image(prompt, image_path)

    image = Image.open(image_path).convert("RGB")

    # RECADRAGE VERTICAL
    image_ratio = image.width / image.height
    target_ratio = WIDTH / HEIGHT

    if image_ratio > target_ratio:
        new_width = int(image.height * target_ratio)
        left = (image.width - new_width) // 2
        image = image.crop(
            (left, 0, left + new_width, image.height)
        )
    else:
        new_height = int(image.width / target_ratio)
        top = (image.height - new_height) // 2
        image = image.crop(
            (0, top, image.width, top + new_height)
        )

    image = image.resize((WIDTH, HEIGHT))
    draw = ImageDraw.Draw(image, "RGBA")

    # BANDEAU TITRE
    draw.rectangle(
        (0, 0, WIDTH, 220),
        fill=(10, 10, 20, 155)
    )

    # BANDEAU TEXTE
    draw.rectangle(
        (0, 900, WIDTH, HEIGHT),
        fill=(10, 10, 20, 190)
    )

    draw.text(
        (35, 75),
        title.upper()[:28],
        font=get_font(43, True),
        fill="white",
        stroke_width=2,
        stroke_fill="#202030",
    )

    lines = textwrap.wrap(description, width=34)

    for i, line in enumerate(lines[:5]):
        draw.text(
            (35, 965 + i * 48),
            line,
            font=get_font(27, True),
            fill="white",
        )

    draw.text(
        (35, 1205),
        f"TOUCHLINE STUDIO  •  {number}/{total}",
        font=get_font(19, True),
        fill="#d9d9ff",
    )

    return image


def generate_video(subject, output="data/touchline_video.mp4"):
    DATA_DIR.mkdir(exist_ok=True)
    FRAMES_DIR.mkdir(exist_ok=True)

    scenes = build_script(subject)
    frame_files = []

    topic = extract_section(subject, "Sujet") or subject.strip()

    for index, (title, description) in enumerate(scenes, start=1):

        prompt = (
            "Vertical cinematic 3D animated scene. "
            "A colorful blocky video game avatar, square head, "
            "simple geometric face, non-human stylized proportions, "
            "modern streetwear, expressive pose. "
            "Not photorealistic, not a real human. "
            "Vibrant colors, detailed environment, cinematic lighting. "
            f"Scene about: {topic}. "
            f"Visual scene: {description}. "
            "Keep the main character clearly visible."
        )

        image = make_scene(
            title,
            description,
            prompt,
            index,
            len(scenes),
        )

        path = FRAMES_DIR / f"scene_{index}.jpg"
        image.save(path, quality=95)
        frame_files.append(path)

    # PREPARATION DU MONTAGE
    output_path = Path(output)
    output_path.parent.mkdir(exist_ok=True, parents=True)

    concat_file = FRAMES_DIR / "scenes.txt"

    with concat_file.open("w", encoding="utf-8") as file:
        for path in frame_files:
            file.write(f"file '{path.resolve()}'\n")
            file.write(f"duration {DURATION}\n")

        file.write(f"file '{frame_files[-1].resolve()}'\n")

    # EXPORT MP4
    command = [
        "ffmpeg",
        "-y",
        "-f", "concat",
        "-safe", "0",
        "-i", str(concat_file),
        "-vf", f"fps={FPS},format=yuv420p",
        "-c:v", "libx264",
        "-preset", "ultrafast",
        "-pix_fmt", "yuv420p",
        "-movflags", "+faststart",
        str(output_path),
    ]

    subprocess.run(command, check=True)

    return str(output_path)
