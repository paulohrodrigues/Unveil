import json
import math
import subprocess
import wave

import cairocffi as cairo
import imageio_ffmpeg
import qrcode
from piper_tts import PiperVoice, SynthesisConfig

from . import assets

FPS = 24
W, H = 1920, 1080
MINT = "60f3c1"
WHITE = "f6f5ed"
GRAY = "b3c3d8"


def color(c, h, a=1):
    c.set_source_rgba(*(int(h[i : i + 2], 16) / 255 for i in (0, 2, 4)), a)


def box(c, x, y, w, h, col, a=1, r=0):
    color(c, col, a)
    if r:
        for i, (cx, cy) in enumerate(
            [
                (x + w - r, y + r),
                (x + w - r, y + h - r),
                (x + r, y + h - r),
                (x + r, y + r),
            ]
        ):
            c.arc(cx, cy, r, (i - 1) * math.pi / 2, i * math.pi / 2)
        c.close_path()
    else:
        c.rectangle(x, y, w, h)
    c.fill()


def label(c, text, x, y, size, width, col=WHITE, mono=False, lines=1):
    c.select_font_face("DejaVu Sans Mono" if mono else "Lato", 0, 0 if mono else 1)
    while True:
        c.set_font_size(size)
        rows = [""]
        for word in text.split() if lines > 1 else [text]:
            part = (rows[-1] + " " + word).strip() if lines > 1 else word
            if rows[-1] and c.text_extents(part)[2] > width:
                rows.append(word)
            else:
                rows[-1] = part
        if len(rows) <= lines and all(c.text_extents(s)[2] <= width for s in rows):
            break
        size *= 0.93
    color(c, col)
    for i, s in enumerate(rows):
        c.move_to(x, y + (i - (len(rows) - 1) / 2) * size * 1.2)
        c.show_text(s)


def frame(surface, info, scene, i, n, t, progress, qr):
    c = cairo.Context(surface)
    c.set_antialias(cairo.ANTIALIAS_GOOD)
    box(c, 0, 0, W, H, "0a1120")
    for j in range(24):
        box(c, 80 * j, 0, 1, H, "24364e", 0.28)
    for j in range(14):
        box(c, 0, 80 * j, W, 1, "24364e", 0.28)
    label(c, "/  " + info["full_name"], 112, 110, 32, 1120, MINT, True)
    label(
        c,
        (info.get("language") or "GitHub") + f"    •    {i + 1:02} / {n:02}",
        1390,
        110,
        29,
        410,
        GRAY,
        True,
    )
    box(c, 112, 160, 1696, 2, "31425a")
    box(c, 112, 982, 1696, 5, "31425a")
    box(c, 112, 982, 1696 * progress, 5, MINT)
    k = scene["kind"]
    body = scene["body"]
    reveal = 1 - max(0, 1 - t / 0.5) ** 3
    c.translate(0, 55 * (1 - reveal))
    if k == "code":
        box(c, 118, 231, 1680, 657, "16253b", 1, 28)
        for j, col in enumerate(["ff8976", "ffd577", MINT]):
            box(c, 177 + 40 * j, 279, 19, 19, col, 1, 9)
        label(c, scene["label"], 320, 298, 26, 1270, GRAY, True)
        for j, line in enumerate(body.splitlines()):
            if t > 0.25 + j * 0.27:
                label(
                    c, line, 186, 413 + 66 * j, 42, 1535, MINT if not j else WHITE, True
                )
    elif k == "end":
        label(c, scene["label"], 125, 406, 53, 1000, MINT)
        label(c, body, 125, 565, 103, 1040)
        if not qr:
            label(c, "</>", 1300, 585, 145, 410, MINT, True)
            return
        label(c, "github.com/" + body, 125, 705, 38, 1050, GRAY, True)
        scale = 548 // len(qr)
        for y, row in enumerate(qr):
            for x, pixel in enumerate(row):
                box(
                    c,
                    1240 + x * scale,
                    300 + y * scale,
                    scale,
                    scale,
                    "0a1120" if pixel else WHITE,
                )
    else:
        cx, cy = 1470, 560
        for j in range(3):
            radius = 145 + j * 76
            c.set_line_width(2)
            color(c, "405879")
            c.arc(cx, cy, radius, 0, math.tau)
            c.stroke()
            angle = t * (0.55 + j * 0.1) + j * 2 + i
            for a in (angle, angle + math.pi):
                color(c, [MINT, "b7a5ff", "ffa684"][j])
                c.arc(
                    cx + radius * math.cos(a),
                    cy + radius * math.sin(a),
                    12,
                    0,
                    math.tau,
                )
                c.fill()
        label(
            c,
            (f"{i:02}" if k == "feature" else "</>"),
            cx - 100,
            cy + 38,
            104,
            200,
            MINT,
            True,
        )
        label(
            c,
            scene["label"] if k == "hero" else scene["label"].upper(),
            120,
            322,
            104 if k == "hero" else 36,
            985,
            MINT,
        )
        label(c, body, 120, 576, 83, 985, WHITE, False, 4)
        label(
            c, "   /   ".join(info.get("topics", [])[:4]), 125, 866, 28, 980, GRAY, True
        )
    if reveal < 1:
        box(c, 0, -60, W, H + 60, "0a1120", 1 - reveal)


def stamp(f):
    m, ms = divmod(round(f * 1000 / FPS), 60000)
    return f"00:{m:02}:{ms // 1000:02},{ms % 1000:03}"


def render(info, sha, scenes, out, report=print):
    project = info["full_name"]
    (out / "story.json").write_text(
        json.dumps(
            {"project": project, "readme_sha": sha, "scenes": scenes},
            ensure_ascii=False,
            indent=2,
        )
    )
    matrix = None
    if not info.get("local"):
        qr = qrcode.QRCode(border=4)
        qr.add_data("https://github.com/" + project)
        qr.make()
        matrix = qr.get_matrix()
    report("Narrando em português com Faber")
    voice = PiperVoice.load(str(assets.voice()))
    audio = bytearray()
    subs = []
    counts = []
    for i, s in enumerate(scenes):
        path = out / f"{i}.wav"
        line = (
            s.get("pronunciation", s["speech"])
            .replace("GitHub", "Guít Râb")
            .replace("Python", "Páiton")
            .replace("Codex", "Códex")
            .replace("Markdown", "márc daun")
        )
        with wave.open(str(path), "wb") as w:
            voice.synthesize_wav(
                line,
                w,
                syn_config=SynthesisConfig(
                    length_scale=1, noise_scale=0.5, noise_w_scale=0.333
                ),
            )
        with wave.open(str(path)) as w:
            rate = w.getframerate()
            length = w.getnframes()
            start = sum(counts)
            audio.extend(
                bytes(2 * (round(start * rate / FPS) + rate // 4) - len(audio))
            )
            audio.extend(w.readframes(length))
        count = max(
            math.ceil((length / rate + 1) * FPS),
            FPS * ({"code": 6, "end": 5}.get(s["kind"], 3)),
        )
        counts.append(count)
        subs.append(
            f"{i + 1}\n{stamp(start + 6)} --> {stamp(start + 6 + math.ceil(length * FPS / rate))}\n{s['speech']}\n\n"
        )
    total = sum(counts)
    audio.extend(bytes(2 * round(total * rate / FPS) - len(audio)))
    with wave.open(str(out / "voice.wav"), "wb") as w:
        w.setparams((1, 2, rate, 0, "NONE", "none"))
        w.writeframes(audio)
    (out / "video.srt").write_text("".join(subs))
    report(f"Renderizando {total / FPS:.1f} s em Full HD")
    surface = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
    cmd = [
        imageio_ffmpeg.get_ffmpeg_exe(),
        "-v",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "bgr0",
        "-s",
        "1920x1080",
        "-r",
        str(FPS),
        "-i",
        "-",
        "-i",
        "voice.wav",
        "-af",
        "highpass=f=70,loudnorm=I=-16:TP=-1.6:LRA=8,aresample=48000",
        "-c:a",
        "aac",
        "-b:a",
        "160k",
        "-c:v",
        "libx264",
        "-threads",
        "6",
        "-preset",
        "veryfast",
        "-crf",
        "16",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        "draft.mp4",
    ]

    with subprocess.Popen(cmd, cwd=out, stdin=subprocess.PIPE) as proc:
        tick = 0
        for i, s in enumerate(scenes):
            for f in range(counts[i]):
                frame(
                    surface,
                    info,
                    s,
                    i,
                    len(scenes),
                    f / FPS,
                    (tick + 1) / total,
                    matrix,
                )
                if f == FPS:
                    surface.write_to_png(str(out / f"scene-{i}.png"))
                proc.stdin.write(surface.get_data())
                tick += 1
    if proc.returncode:
        raise RuntimeError("Erro no FFmpeg")
    dest = out / "video.mp4"
    (out / "draft.mp4").replace(dest)
    return dest.resolve()
