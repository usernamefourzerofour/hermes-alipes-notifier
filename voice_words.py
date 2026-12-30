"""The words of a voice message, on a Hermes without ``speech.voice.mode``.

``words_for`` asks whichever transcriber this Hermes has.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Optional

logger = logging.getLogger(__name__)


def _transcriber() -> Optional[Any]:
    try:
        from speech.transcription.transcriber import transcribe_audio

        return transcribe_audio
    except Exception:  # noqa: BLE001 — an older Hermes keeps it in tools/
        pass
    try:
        from tools.transcription_tools import transcribe_audio

        return transcribe_audio
    except Exception:  # noqa: BLE001 — no transcriber here
        return None


def words_for(path: Path) -> Optional[str]:
    """The words of the audio at ``path``, or None when they can't be made out. Never raises."""
    transcribe = _transcriber()
    if transcribe is None:
        return None
    try:
        result = transcribe(str(path), source="gateway")
    except TypeError:
        try:
            result = transcribe(str(path))
        except Exception as exc:  # noqa: BLE001
            logger.info("A voice message wasn't transcribed (%s)", type(exc).__name__)
            return None
    except Exception as exc:  # noqa: BLE001
        logger.info("A voice message wasn't transcribed (%s)", type(exc).__name__)
        return None
    if not isinstance(result, dict) or not result.get("success"):
        return None
    words = result.get("transcript")
    return words.strip() if isinstance(words, str) and words.strip() else None
