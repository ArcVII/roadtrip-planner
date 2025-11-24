import os
import sys
from typing import Any

_DEBUG_ENABLED = os.getenv("ROADTRIP_DEBUG", "").lower() in {"1", "true", "yes", "on"}


def enable_debug():
    global _DEBUG_ENABLED
    _DEBUG_ENABLED = True


def debug(*args: Any):
    if not _DEBUG_ENABLED:
        return
    message = " ".join(str(a) for a in args)
    print(f"[debug] {message}", file=sys.stderr)
