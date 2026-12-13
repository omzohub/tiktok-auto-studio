
import re
import subprocess
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

WIDTH = 720
HEIGHT = 1280
DURATION = 3
FPS = 30

DATA_DIR = Path("data")
FRAMES_DIR = DATA_DIR / "video_frames"


def get_font(size, bold=False):
    paths = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
        if bold else
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf"
        if bold else
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
    ]

    for path in paths:
        if Path(path).exists():
            return ImageFont.truetype(path, size)

    return ImageFont.load_default()


def extract_section(text, label):
    pattern = rf"{label}\s*:\s*(.*?)(?=\n\S[^:\n]*\s*:|$)"
    match = re.search(pattern, text, re.IGNORECASE | re.DOTALL)

    if match:
        return match.group(1).strip()

    return ""


def build_script(subject):
    topic = extract_section(subject, "Sujet") or subject.strip()
    hook = extract_section(subject, "Accroche")
    development = extract_section(subject, "Développement")
    conclusion = extract_section(subject, "Conclusion")

    if not hook:
        hook = "Attends, tu savais ça ?"

    if "luxe" in topic.lower():
        scenes = [
            ("ET SI...", topic),
            ("LOUIS VUITTON", "Le personnage élégant qui veut toujours montrer son statut."),
            ("CHANEL", "Le personnage chic, mystérieux et toujours sûr de lui."),
            ("GUCCI", "Le personnage extravagant qui adore attirer les regards."),
            ("ET TOI ?", "Quelle marque représente le mieux ta personnalité ?"),
        ]
    else:
        scenes = [
            ("ET SI...", topic),
            ("LE DÉBUT", hook),
            ("L'HISTOIRE", development or "Imagine cette idée comme une histoire."),
            ("LE MOMENT FORT", "Chaque personnage a son propre caractère et sa propre histoire."),
            ("ET TOI ?", conclusion or "Qu'en penses-tu ?"),
        ]

    if hook and "luxe" in topic.lower():
        scenes[1] = ("ACCROCHE", hook)

    if development and "luxe" in topic.lower():
        scenes[2] = ("L'HISTOIRE", development)

    if conclusion:
        scenes[-1] = ("ET TOI ?", conclusion)

    return scenes


def draw_centered(draw, text, y, font, fill):
    box = draw.textbbox((0, 0), text, font=font)
    x = (WIDTH - (box[2] - box[0])) // 2
    draw.text((x, y), text, font=font, fill=fill)


def make_scene(title, description, number, total):
    image = Image.new("RGB", (WIDTH, HEIGHT), "#111111")
    draw = ImageDraw.Draw(image)

    for y in range(HEIGHT):
        ratio = y / HEIGHT
        shade = int(15 + ratio * 35)
        draw.line((0, y, WIDTH, y), fill=(shade, shade, shade + 5))

    # Décor urbain
    for i in range(8):
        x = i * 100 - 20
        height = 150 + (i % 3) * 55
        draw.rectangle(
            (x, 850 - height, x + 85, 850),
            fill="#292936"
        )

    # Personnage cartoon
    draw.ellipse(
        (210, 390, 510, 690),
        fill="#eeeeee",
        outline="#ffffff",
        width=8
    )
    draw.ellipse((285, 500, 325, 545), fill="#111111")
    draw.ellipse((395, 500, 435, 545), fill="#111111")
    draw.arc(
        (310, 540, 410, 640),
        start=0,
        end=180,
        fill="#111111",
        width=9
    )

    draw_centered(
        draw,
        title.upper()[:25],
        130,
        get_font(48, True),
        "#ffffff"
    )

    lines = textwrap.wrap(description, width=29)

    for index, line in enumerate(lines[:6]):
        draw_centered(
            draw,
            line,
            900 + index * 55,
            get_font(29, True),
            "#ffffff"
        )

    draw_centered(
        draw,
        f"TOUCHLINE STUDIO  |  {number}/{total}",
        1190,
        get_font(20, True),
        "#aaaaaa"
    )

    return image


def generate_video(subject, output="data/touchline_video.mp4"):
    DATA_DIR.mkdir(exist_ok=True)
    FRAMES_DIR.mkdir(exist_ok=True)

    scenes = build_script(subject)
    frame_files = []

    for index, (title, description) in enumerate(scenes, start=1):
        image = make_scene(
            title,
            description,
            index,
            len(scenes)
        )

        path = FRAMES_DIR / f"scene_{index}.png"
        image.save(path)
        frame_files.append(path)

    output_path = Path(output)
    output_path.parent.mkdir(exist_ok=True, parents=True)

    concat_file = FRAMES_DIR / "scenes.txt"

    with concat_file.open("w", encoding="utf-8") as file:
        for path in frame_files:
            file.write(f"file '{path.resolve()}'\n")
            file.write(f"duration {DURATION}\n")

        file.write(f"file '{frame_files[-1].resolve()}'\n")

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


if __name__ == "__main__":
    video = generate_video(
        "Sujet : Et si les marques de luxe étaient des personnages ?\n"
        "Accroche : Attends, tu savais ça ?\n"
        "Développement : Chaque marque a son propre caractère.\n"
        "Conclusion : Quelle marque préfères-tu ?"
    )

    print("Vidéo créée :", video)
