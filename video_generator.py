
import os
import re
import base64
import asyncio
import subprocess
import logging
from pathlib import Path

import requests
from PIL import Image, ImageDraw, ImageFont

# ==========================================
# TOUCHLINE STUDIO
# ==========================================

WIDTH = 720
HEIGHT = 1280
FPS = 30

DATA = Path("data")
FRAMES = DATA / "video_frames"
AUDIO = DATA / "audio"

ACCOUNT_ID = os.getenv("CLOUDFLARE_ACCOUNT_ID", "").strip()
API_TOKEN = os.getenv("CLOUDFLARE_API_TOKEN", "").strip()

MODEL = "@cf/black-forest-labs/flux-1-schnell"
VOICE = "fr-FR-HenriNeural"

VISUAL_STYLE = (
    "Roblox-style blocky 3D animation, "
    "square geometric faces, non-human game avatars, "
    "colorful modern streetwear, cinematic lighting"
)

logging.basicConfig(level=logging.INFO)


# ==========================================
# OUTILS
# ==========================================

def run(command):
    subprocess.run(
        command,
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
    )


def duration_of(path):
    result = subprocess.run(
        [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(path),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    return max(float(result.stdout.strip()), 2.0)


def extract_section(text, label):
    pattern = (
        rf"{label}\s*:\s*"
        rf"(.*?)(?=\n\S[^:\n]*\s*:|$)"
    )
    match = re.search(pattern, text, re.I | re.S)
    return match.group(1).strip() if match else ""


# ==========================================
# SCRIPT VIDEO
# ==========================================

def build_script(subject):
    topic = extract_section(subject, "Sujet") or subject.strip()

    hook = extract_section(subject, "Accroche")
    story = extract_section(subject, "Développement")
    ending = extract_section(subject, "Conclusion")

    return [
        ("ATTENDS !", hook or f"Imagine ce qui pourrait arriver avec {topic}."),
        ("L'HISTOIRE", story or f"Découvrons ensemble l'histoire de {topic}."),
        ("LE MOMENT FORT", f"Voici ce qu'il faut retenir sur {topic}."),
        ("ET TOI ?", ending or "Et toi, qu'en penses-tu ?"),
    ]


# ==========================================
# GENERATION IMAGE CLOUDFLARE
# ==========================================

def generate_image(prompt, destination):
    if not ACCOUNT_ID or not API_TOKEN:
        raise RuntimeError("Secrets Cloudflare manquants.")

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
            f"{response.text[:400]}"
        )

    content_type = response.headers.get("content-type", "")

    if "image/" in content_type:
        image_bytes = response.content
    else:
        data = response.json()
        image_data = (
            data.get("result", {}).get("image")
            or data.get("image")
        )

        if not image_data:
            raise RuntimeError("Aucune image reçue de Cloudflare.")

        image_bytes = base64.b64decode(image_data)

    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(image_bytes)

    with Image.open(destination) as image:
        image.verify()


# ==========================================
# STYLE VISUEL
# ==========================================

def make_prompt(topic, description, number):
    scenes = [
        (
            "Wide French Haussmann street at night, "
            "town hall in the distance, colorful lanterns, "
            "balloons and party lights."
        ),
        (
            "Close view of cheerful blocky game characters "
            "dancing in colorful streetwear and party hats."
        ),
        (
            "Central blocky character wearing a green shirt "
            "with black circle patterns and blue trousers, "
            "pink cheeks, smiling, surrounded by colorful avatars."
        ),
        (
            "Wide cinematic view of a festive French town, "
            "confetti, golden coins, glowing lights and cheering avatars."
        ),
    ]

    detail = scenes[(number - 1) % len(scenes)]

    return (
        f"{VISUAL_STYLE}. "
        "Nighttime French town party. "
        "Beige and white Haussmann buildings, iron balconies, "
        "warm yellow windows, colorful paper lanterns, "
        "red green blue and yellow string lights, "
        "large floating balloons, French town hall with columns "
        "and French flag, blue-grey stone street, confetti. "
        f"{detail} "
        f"Story subject: {topic}. "
        f"Scene action: {description}. "
        "Vertical 9:16 composition, detailed environment, "
        "vibrant colors, no text, no watermark."
    )


def prepare_image(source, destination):
    image = Image.open(source).convert("RGB")

    ratio = max(
        WIDTH / image.width,
        HEIGHT / image.height,
    )

    image = image.resize((
        int(image.width * ratio),
        int(image.height * ratio),
    ))

    left = (image.width - WIDTH) // 2
    top = (image.height - HEIGHT) // 2

    image = image.crop((
        left,
        top,
        left + WIDTH,
        top + HEIGHT,
    ))

    image.save(destination, quality=95)


# ==========================================
# VOIX OFF FRANCAISE
# ==========================================

async def create_voice(text, destination):
    import edge_tts

    communicator = edge_tts.Communicate(
        text=text,
        voice=VOICE,
        rate="+5%",
        pitch="+0Hz",
    )

    await communicator.save(str(destination))


def generate_voice(text, destination):
    asyncio.run(create_voice(text, destination))


# ==========================================
# SOUS-TITRES ANIMES
# ==========================================

def ass_time(seconds):
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = seconds % 60

    return f"{hours}:{minutes:02d}:{secs:05.2f}"


def create_subtitles(scenes, destination):
    header = r"""[Script Info]
ScriptType: v4.00+
PlayResX: 720
PlayResY: 1280
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,DejaVu Sans,48,&H0000D7FF,&H00FFFFFF,&H00101020,&H80000000,-1,0,0,0,100,100,0,0,1,4,2,2,45,45,175,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

    events = []
    offset = 0.0

    for scene in scenes:
        words = scene["description"].split()
        duration = scene["duration"]

        total_chars = max(sum(len(word) for word in words), 1)
        karaoke = []

        for word in words:
            word_duration = max(
                8,
                int(duration * len(word) / total_chars * 100),
            )
            clean_word = word.replace("{", "").replace("}", "")
            karaoke.append(r"{\k" + str(word_duration) + "}" + clean_word)

        events.append(
            "Dialogue: 0,"
            + ass_time(offset)
            + ","
            + ass_time(offset + duration)
            + ",Default,,0,0,0,,"
            + " ".join(karaoke)
        )

        offset += duration

    destination.write_text(
        header + "\n".join(events),
        encoding="utf-8",
    )


# ==========================================
# MUSIQUE SYNTHETIQUE ORIGINALE
# ==========================================

def generate_music(duration, destination):
    frequencies = [261.63, 329.63, 392.00, 523.25]
    inputs = []

    for frequency in frequencies:
        inputs.extend([
            "-f", "lavfi",
            "-i",
            f"sine=frequency={frequency}:sample_rate=44100:duration={duration}",
        ])

    filters = []

    for index in range(len(frequencies)):
        filters.append(
            f"[{index}:a]volume=0.045[a{index}]"
        )

    audio_inputs = "".join(
        f"[a{index}]"
        for index in range(len(frequencies))
    )

    filters.append(
        audio_inputs
        + f"amix=inputs={len(frequencies)}:normalize=0,"
        + "lowpass=f=1500,"
        + f"afade=t=out:st={max(duration - 1, 0)}:d=1[out]"
    )

    run([
        "ffmpeg", "-y",
        *inputs,
        "-filter_complex", ";".join(filters),
        "-map", "[out]",
        "-c:a", "pcm_s16le",
        str(destination),
    ])


# ==========================================
# ZOOM ET TRANSITIONS
# ==========================================

def create_scene_video(image_path, duration, destination):
    frames = max(60, int(duration * FPS))
    fade_out_start = max(duration - 0.35, 0)

    video_filter = (
        f"zoompan="
        f"z='min(zoom+0.0007,1.08)':"
        f"d={frames}:"
        f"s={WIDTH}x{HEIGHT}:"
        f"fps={FPS},"
        f"fade=t=in:st=0:d=0.35,"
        f"fade=t=out:st={fade_out_start}:d=0.35,"
        f"format=yuv420p"
    )

    run([
        "ffmpeg", "-y",
        "-loop", "1",
        "-i", str(image_path),
        "-t", str(duration),
        "-vf", video_filter,
        "-an",
        "-c:v", "libx264",
        "-preset", "ultrafast",
        "-pix_fmt", "yuv420p",
        str(destination),
    ])


# ==========================================
# GENERATEUR PRINCIPAL
# ==========================================

def generate_video(subject, output="data/touchline_video.mp4"):
    DATA.mkdir(exist_ok=True)
    FRAMES.mkdir(exist_ok=True)
    AUDIO.mkdir(exist_ok=True)

    script = build_script(subject)

    scenes = []
    clips = []
    voices = []

    topic = extract_section(subject, "Sujet") or subject.strip()

    logging.info("Generation des images et des voix...")

    for index, (title, description) in enumerate(script, start=1):
        raw_image = FRAMES / f"raw_{index}.png"
        final_image = FRAMES / f"scene_{index}.jpg"
        voice_file = AUDIO / f"voice_{index}.mp3"

        prompt = make_prompt(topic, description, index)

        generate_image(prompt, raw_image)
        prepare_image(raw_image, final_image)
        generate_voice(description, voice_file)

        duration = duration_of(voice_file)

        scenes.append({
            "title": title,
            "description": description,
            "image": final_image,
            "voice": voice_file,
            "duration": duration,
        })

        voices.append(voice_file)

    logging.info("Creation des clips...")

    for index, scene in enumerate(scenes, start=1):
        clip = FRAMES / f"clip_{index}.mp4"

        create_scene_video(
            scene["image"],
            scene["duration"],
            clip,
        )

        clips.append(clip)

    # Assemblage des images video.
    video_list = FRAMES / "videos.txt"

    with video_list.open("w", encoding="utf-8") as file:
        for clip in clips:
            file.write(f"file '{clip.resolve()}'\n")

    silent_video = DATA / "silent_video.mp4"

    run([
        "ffmpeg", "-y",
        "-f", "concat",
        "-safe", "0",
        "-i", str(video_list),
        "-c", "copy",
        str(silent_video),
    ])

    # Assemblage de la narration.
    audio_list = AUDIO / "voices.txt"

    with audio_list.open("w", encoding="utf-8") as file:
        for voice in voices:
            file.write(f"file '{voice.resolve()}'\n")

    narration = AUDIO / "narration.mp3"

    run([
        "ffmpeg", "-y",
        "-f", "concat",
        "-safe", "0",
        "-i", str(audio_list),
        "-c:a", "libmp3lame",
        str(narration),
    ])

    total_duration = sum(
        scene["duration"] for scene in scenes
    )

    music = AUDIO / "music.wav"
    generate_music(total_duration, music)

    subtitles = DATA / "subtitles.ass"
    create_subtitles(scenes, subtitles)

    output_path = Path(output)
    output_path.parent.mkdir(exist_ok=True, parents=True)

    subtitle_filter = (
        "subtitles="
        + str(subtitles.resolve()).replace("\\", "/")
    )

    run([
        "ffmpeg", "-y",
        "-i", str(silent_video),
        "-i", str(narration),
        "-i", str(music),
        "-filter_complex",
        (
            f"[0:v]{subtitle_filter}[v];"
            "[1:a]volume=1.0[voice];"
            "[2:a]volume=0.18[music];"
            "[voice][music]"
            "amix=inputs=2:duration=first:dropout_transition=2[a]"
        ),
        "-map", "[v]",
        "-map", "[a]",
        "-c:v", "libx264",
        "-preset", "ultrafast",
        "-c:a", "aac",
        "-b:a", "192k",
        "-pix_fmt", "yuv420p",
        "-shortest",
        "-movflags", "+faststart",
        str(output_path),
    ])

    logging.info("Video terminee : %s", output_path)

    return str(output_path)
