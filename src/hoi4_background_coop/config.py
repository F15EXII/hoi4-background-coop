"""Portable configuration; never reads a chat application's private settings."""
import json
import os
from pathlib import Path


def config_path():
    return Path(os.environ.get("HOI4_COOP_CONFIG", "~/.hoi4-background-coop/config.json")).expanduser().resolve()


def validate(data, base=None):
    if not isinstance(data, dict):
        raise ValueError("Configuration must be a JSON object")
    exe = data.get("client_exe")
    if not isinstance(exe, str) or not exe.strip():
        raise ValueError("Set client_exe to the agent's separate hoi4.exe")
    exe = Path(os.path.expandvars(exe)).expanduser()
    if not exe.is_absolute():
        exe = Path(base or Path.cwd()) / exe
    exe = exe.resolve()
    if exe.name.lower() != "hoi4.exe":
        raise ValueError("client_exe must name hoi4.exe")
    desktop = data.get("desktop", "HOI4BackgroundCoop")
    if not isinstance(desktop, str) or not desktop.isascii() or not desktop.replace("_", "").replace("-", "").isalnum():
        raise ValueError("desktop must contain ASCII letters, digits, '-' or '_'")
    if desktop.lower() in {"default", "winlogon", "disconnect"}:
        raise ValueError("Use a dedicated desktop, not a Windows system desktop")
    minimum = data.get("min_free_commit_gb", 2)
    if type(minimum) not in (int, float) or not 0 <= minimum <= 128:
        raise ValueError("min_free_commit_gb must be between 0 and 128")
    return {"client_exe": str(exe), "desktop": desktop, "min_free_commit_gb": minimum}


def load_config():
    file = config_path()
    if not file.is_file():
        raise ValueError(f"Create a configuration with 'hoi4-background-coop init-config'; expected {file}")
    return validate(json.loads(file.read_text(encoding="utf-8-sig")), file.parent)
