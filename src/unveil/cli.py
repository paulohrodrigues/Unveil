import argparse
import json
import os
import re
import sys
import tempfile
from importlib.metadata import version
from pathlib import Path
from urllib.error import HTTPError

from . import assets, integration
from .story import fetch, slug, story


def inspect(target):
    path = Path(target).expanduser()
    if path.is_dir():
        path = path.resolve()
        name = path.name or "Projeto"
        for candidate in (
            "README.pt-BR.md",
            "README.md",
            "README.rst",
            "README",
            "readme.md",
        ):
            doc = path / candidate
            if doc.is_file() and not doc.is_symlink():
                with doc.open("rb") as f:
                    md = f.read(100000).decode(errors="replace")
                break
        else:
            md = ""
        return {"name": name, "full_name": name, "local": True}, md, None
    if re.fullmatch(r"[\w.-]+/[\w.-]+", target):
        target = "https://github.com/" + target
    info, md, sha = fetch(slug(target))
    project = slug("https://github.com/" + info["full_name"])
    return (
        {
            **{k: info.get(k) for k in ("name", "description", "language", "topics")},
            "full_name": project,
        },
        md,
        sha,
    )


def script(data, project):
    if isinstance(data, dict):
        data = data.get("scenes")
    if not isinstance(data, list) or not 2 <= len(data) <= 24:
        raise ValueError("Envie uma lista JSON de 2 a 24 cenas.")
    for i, s in enumerate(data):
        allowed = (
            ("hero",)
            if i == 0
            else ("end",)
            if i == len(data) - 1
            else ("feature", "summary", "code")
        )
        if not isinstance(s, dict) or s.get("kind") not in allowed:
            raise ValueError(f"Cena {i + 1} requer {allowed}")
        for k, n in [
            ("label", 60),
            ("body", 706 if s["kind"] == "code" else 220),
            ("speech", 360),
            ("pronunciation", 360),
        ]:
            if k == "pronunciation" and k not in s:
                continue
            v = s.get(k)
            if (
                not isinstance(v, str)
                or not v.strip()
                or len(v) > n
                or re.search(r"[\x00-\x08\x0b-\x1f\u202a-\u202e\u2066-\u2069]", v)
            ):
                raise ValueError(f"Cena {i + 1}, campo {k} inválido (máximo {n})")
        if s["kind"] == "code" and (
            len(s["body"].splitlines()) > 7
            or any(len(line) > 100 for line in s["body"].splitlines())
        ):
            raise ValueError("Máximo de 7 linhas de 100 caracteres.")
    data[-1]["body"] = project
    return data


def run():
    p = argparse.ArgumentParser(
        prog="unveil", description="Vídeos de apresentação para projetos de software"
    )
    p.add_argument(
        "--version", action="version", version="Unveil " + version("unveil-video")
    )
    sub = p.add_subparsers(dest="cmd", required=True)
    for cmd in ["setup", "remove"]:
        a = sub.add_parser(cmd, help="Instalar ou remover a skill")
        a.add_argument(
            "agent",
            nargs="?",
            choices=["auto", "codex", "claude", "both"],
            default="both" if cmd == "remove" else "auto",
        )
    sub.add_parser("doctor", help="Verificar instalação")
    for cmd in ["inspect", "create"]:
        a = sub.add_parser(
            cmd, help="Ler o projeto" if cmd == "inspect" else "Gerar vídeo"
        )
        a.add_argument(
            "target",
            nargs="?",
            default=".",
            help="Diretório local ou URL pública do GitHub",
        )
        if cmd == "create":
            a.add_argument("--script", help="Cenas em JSON ou - para stdin")
            a.add_argument("--output", "-o", type=Path, help="Diretório de saída")
    args = p.parse_args()
    if args.cmd in ("setup", "remove"):
        if args.cmd == "setup":
            assets.voice()
        integration.setup(args.agent, args.cmd == "remove")
        return
    if args.cmd == "doctor":
        import cairocffi
        import imageio_ffmpeg
        import piper_tts

        print(
            "Cairo",
            cairocffi.cairo_version_string(),
            "FFmpeg",
            imageio_ffmpeg.get_ffmpeg_version(),
            "Piper",
            piper_tts.__name__,
        )
        ok = all(
            assets.verified(assets.DATA / n, d)
            for n, (_, d) in assets.FILES.items()
            if n != "enpt.zip"
        )
        print("Faber", "OK" if ok else "ausente")
        active = False
        for name, path in integration.destinations().items():
            installed = all(
                (path / k).is_file() and (path / k).read_bytes() == v
                for k, v in integration.content(name).items()
            )
            active |= installed
            print(name, "OK" if installed else "inativo", path)
        if not ok or not active:
            raise ValueError("Execute unveil setup")
        return
    info, md, sha = inspect(args.target)
    if args.cmd == "inspect":
        print(
            json.dumps(
                {"info": info, "readme": md[:9000], "readme_sha": sha},
                ensure_ascii=False,
            )
        )
        return
    if args.script:
        raw = (
            sys.stdin.read(64000)
            if args.script == "-"
            else Path(args.script).read_text()
        )
        scenes = script(json.loads(raw), info["full_name"])
    else:
        scenes = story(info, md)
        if info.get("local"):
            scenes[-1].update(
                label="Explore o projeto",
                speech="Conheça o projeto " + info["name"] + ".",
            )
    from .film import render

    parent = args.output or Path(
        os.environ.get("UNVEIL_OUTPUT") or Path.home() / "Videos/Unveil"
    )
    parent = parent.expanduser().resolve()
    parent.mkdir(parents=True, exist_ok=True)
    prefix = re.sub("[^a-zA-Z0-9_-]", "-", info["name"])[:64]
    out = Path(tempfile.mkdtemp(prefix=prefix + "-", dir=parent))
    video = render(info, sha, scenes, out)
    print(video)
    print(video.with_suffix(".srt"))


def main():
    try:
        run()
    except HTTPError as e:
        raise SystemExit(
            f"HTTP {e.code} ao baixar {e.url.split('?')[0]}. Confira o acesso público e os limites de requisições."
        ) from None
    except (OSError, ValueError, RuntimeError) as e:
        raise SystemExit(f"Unveil — {e}") from None
