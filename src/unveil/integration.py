import hashlib
import json
import os
import shutil
from pathlib import Path

SOURCE = Path(__file__).parent / "skills/unveil"


def destinations():
    home = Path.home()
    return {
        "codex": home / ".agents/skills/unveil",
        "claude": Path(os.environ.get("CLAUDE_CONFIG_DIR") or home / ".claude")
        / "skills/unveil",
    }


def selected(agent):
    if agent == "both":
        return list(destinations())
    if agent != "auto":
        return [agent]
    return [app for app in destinations() if shutil.which(app)] or list(destinations())


def content(agent):
    names = ["SKILL.md"]
    if agent == "codex":
        names.append("agents/openai.yaml")
    return {n: (SOURCE / n).read_bytes() for n in names}


def hashes(data):
    return {k: hashlib.sha256(v).hexdigest() for k, v in data.items()}


def setup(agent, remove=False):
    plans = []
    for name in selected(agent):
        path = destinations()[name]
        files = content(name)
        marker = path / ".unveil.json"
        if path.is_symlink() or (
            path.exists()
            and (
                not marker.is_file()
                or marker.is_symlink()
                or any(
                    (path / k).is_symlink() or not (path / k).is_file() for k in files
                )
                or (path / "agents").is_symlink()
                or hashes({k: (path / k).read_bytes() for k in files})
                != json.loads(marker.read_text())
            )
        ):
            raise ValueError(f"Integração existente ou modificada preservada em {path}")
        plans.append((name, path, files, marker))
    for name, path, files, marker in plans:
        if remove:
            if not path.exists():
                continue
            for k in files:
                (path / k).unlink()
            marker.unlink()
            for folder in (path / "agents", path):
                if folder.is_dir() and not any(folder.iterdir()):
                    folder.rmdir()
            print(f"{name} removido")
        else:
            for k, v in files.items():
                dest = path / k
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(v)
            marker.write_text(json.dumps(hashes(files)))
            print(f"{name} → {path}")
