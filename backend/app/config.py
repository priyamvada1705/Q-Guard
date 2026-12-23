"""Backend settings, read from environment variables or backend/.env."""

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent


def _resolve(path_value: str) -> Path:
    """Relative paths are taken relative to the backend/ folder, not the shell's cwd."""
    path = Path(path_value)
    return path if path.is_absolute() else (BACKEND_DIR / path).resolve()


@dataclass(frozen=True)
class Settings:
    rpc_url: str
    recorder_private_key: str | None
    deployment_file: Path
    key_dir: Path
    data_dir: Path
    frontend_origin: str


def load_settings() -> Settings:
    load_dotenv(BACKEND_DIR / ".env")
    return Settings(
        rpc_url=os.getenv("RPC_URL", "http://127.0.0.1:8545"),
        recorder_private_key=os.getenv("RECORDER_PRIVATE_KEY") or None,
        deployment_file=_resolve(
            os.getenv("DEPLOYMENT_FILE", "../blockchain/deployments/localhost.json")
        ),
        key_dir=_resolve(os.getenv("KEY_DIR", "keys")),
        data_dir=_resolve(os.getenv("DATA_DIR", "data")),
        frontend_origin=os.getenv("FRONTEND_ORIGIN", "http://localhost:5173"),
    )
