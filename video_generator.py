
import subprocess
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

WIDTH = 720
HEIGHT = 1280
FPS = 30
DURATION = 3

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


def draw_centered(draw, text, y, font, fill):
    box = draw.textbbox((0, 0), text, font=font)
    x = (WIDTH - (box[2] - box[0])) // 2
    draw.text((x, y), text, font=font, fill=fill)


def make_scene(title, description, number):
    image = Image.new("RGB", (WIDTH, HEIGHT), "#111111")
    draw = ImageDraw.Draw(image)

    # Fond dégradé
    top = (12, 12, 18)
    bottom = (45, 45, 55)

    for y in range(HEIGHT):
        ratio = y / HEIGHT
        color = tuple(
            int(top[i] * (1 - ratio) + bottom[i] * ratio)
            for i in range(3)
        )
        draw.line((0, y, WIDTH, y), fill=color)

    # Décor urbain
    for i in range(8):
        x = i * 100 - 20
        h = 150 + (i % 3) * 55
        draw.rectangle(
            (x, 850 - h, x + 85, 850),
            fill="#292936"
        )

    # Personnage cartoon
    draw.rounded_rectangle(
        (210, 390, 510, 760),
        radius=110,
        fill="#eeeeee",
        outline="#ffffff",
        width=8
    )

    draw.ellipse((275, 500, 315, 545), fill="#111111")
    draw.ellipse((405, 500, 445, 545), fill="#111111")

    draw.arc(
        (315, 555, 405, 635),
        start=0,
        end=180,
        fill="#111111",
        width=9
    )

    # Titre
    draw_centered(
        draw,
        title.upper(),
        130,
        get_font(54, True),
        "#ffffff"
    )

    # Description
    lines = textwrap.wrap(description, width=28)

    for index, line in enumerate(lines[:5]):
        draw_centered(
            draw,
            line,
            900 + index * 65,
            get_font(34, True),
            "#ffffff"
        )

    draw_centered(
        draw,
        f"TOUCHLINE STUDIO  |  {number}/5",
        1190,
        get_font(22, True),
        "#aaaaaa"
    )

    return image


def generate_video(subject, output="data/touchline_video.mp4"):
    DATA_DIR.mkdir(exist_ok=True)
    FRAMES_DIR.mkdir(exist_ok=True)

    scenes = [
        ("ET SI...", subject),
        ("PARIS", "Le riche arrogant qui veut toujours être le numéro 1."),
        ("MARSEILLE", "Le personnage énergique qui ne se laisse jamais faire."),
        ("LYON", "Le stratège qui réfléchit avant chaque décision."),
        ("ET TOI ?", "Quelle ville mérite la première place ?"),
    ]

    frame_files = []

    for index, (title, description) in enumerate(scenes, start=1):
        image = make_scene(title, description, index)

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
    result = generate_video(
        "Et si les villes françaises étaient des personnages ?"
    )
    print("Vidéo créée :", result)
