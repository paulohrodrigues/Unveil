import hashlib
import os
import shutil
import tempfile
import urllib.request
import zipfile
from pathlib import Path

BASE = "https://huggingface.co/rhasspy/piper-voices/resolve/main/pt/pt_BR/faber/medium/pt_BR-faber-medium.onnx"
DATA = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share") / "unveil"
FILES = {
    "faber.onnx": (
        BASE,
        "75e913eb463db0b6ac7ddf68d3e4c9ac19ace36dc3b710a81039b448352b8ffc",
    ),
    "faber.onnx.json": (
        BASE + ".json",
        "6b6801319e5a70aa4d75c63343515f55d1cd671ecd1ac511586bc16216812261",
    ),
    "enpt.zip": (
        "https://argos-net.com/v1/translate-en_pt-1_9.argosmodel",
        "0c5350a2fa5b923de1346edc0d42e08e38bab2e33cede3a0b9a48eb4281ad8a9",
    ),
}


def verified(path, expected):
    if not path.is_file():
        return False
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest() == expected


def asset(name):
    url, digest = FILES[name]
    path = DATA / name
    if not verified(path, digest):
        DATA.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=DATA) as work:
            target = Path(work) / name
            with (
                urllib.request.urlopen(url, timeout=90) as src,
                target.open("wb") as dst,
            ):
                shutil.copyfileobj(src, dst)
            if not verified(target, digest):
                raise ValueError(f"Checksum inválido para {name}")
            target.replace(path)
    return path


def voice():
    asset("faber.onnx.json")
    return asset("faber.onnx")


def translation():
    archive = asset("enpt.zip")
    folder = DATA / "translate-en_pt-1_9"
    if not folder.is_dir():
        with (
            tempfile.TemporaryDirectory(dir=DATA) as work,
            zipfile.ZipFile(archive) as z,
        ):
            z.extractall(work)
            (Path(work) / folder.name).rename(folder)
    return folder
