from __future__ import annotations

import os
import sys
from pathlib import Path

# Agrega backend/ al PYTHONPATH para que `app.*` resuelva en Vercel Serverless
BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

os.environ.setdefault("APP_ENV", "production")
os.environ.setdefault("ENABLE_SCHEDULER", "false")

from app.main import app  # noqa: E402, F401
