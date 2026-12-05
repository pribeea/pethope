from pathlib import Path

UPLOAD_ROOT = Path("uploads")

UPLOAD_DIR = UPLOAD_ROOT / "animais"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

PERFIL_UPLOAD_DIR = UPLOAD_ROOT / "perfis"
PERFIL_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
