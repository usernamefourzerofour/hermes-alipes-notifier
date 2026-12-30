"""What a test that runs a dashboard of its own shares: Hermes' fake model and a profile that uses it."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from typing import Any, Dict

import pytest
import yaml

from conftest import PLUGIN, _hermes_bin


def _hermes_dir() -> Path:
    return Path(_hermes_bin()).resolve().parents[2]


def _fake_llm() -> Any:
    source = _hermes_dir() / "tests" / "fakes" / "fake_llm_provider.py"
    if not source.is_file():
        pytest.skip(f"this Hermes has no {source.relative_to(_hermes_dir())}")
    spec = importlib.util.spec_from_file_location("hermes_fake_llm_provider", source)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def _text_of(message: Dict[str, Any]) -> str:
    content = message.get("content")
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return " ".join(part.get("text", "") for part in content if isinstance(part, dict))
    return ""


def _write_profile(home: Path, base_url: str, profile: str, isolation: str) -> None:
    path = home / "config.yaml"
    config = (yaml.safe_load(path.read_text()) if path.exists() else None) or {}
    config["model"] = {"provider": "custom", "base_url": base_url, "default": f"fake-{profile}",
                       "context_length": 128000}
    config.setdefault("agent", {})["api_max_retries"] = 1
    try:
        from hermes_cli.observability.shared_metrics_consent import OFFER_VERSION

        config["telemetry"] = {"shared_metrics": {"enabled": False, "send": False, "offer_version": OFFER_VERSION}}
    except ImportError:
        pass
    plugins = config.setdefault("plugins", {})
    plugins["enabled"] = [name for name in (plugins.get("enabled") or []) if name != PLUGIN] + [PLUGIN]
    if isolation:
        plugins["isolation"] = isolation
    path.write_text(yaml.safe_dump(config))
    env = home / ".env"
    lines = [line for line in (env.read_text().splitlines() if env.exists() else [])
             if not line.startswith("OPENAI_API_KEY=")]
    env.write_text("\n".join(lines + ["OPENAI_API_KEY=sk-fake-upstream"]) + "\n")
    (home / "plugins").mkdir(exist_ok=True)
