from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
FLOW = ROOT

GIT_ENV = {
    "GIT_AUTHOR_NAME": "Humanize Test",
    "GIT_AUTHOR_EMAIL": "humanize-test@example.invalid",
    "GIT_COMMITTER_NAME": "Humanize Test",
    "GIT_COMMITTER_EMAIL": "humanize-test@example.invalid",
}


def load_module() -> Any:
    """Import the flow's root `__init__.py` as a module regardless of directory name."""
    name = "humanize_rlcr_flow"
    if name in sys.modules:
        return sys.modules[name]
    if str(FLOW) not in sys.path:
        sys.path.insert(0, str(FLOW))
    spec = importlib.util.spec_from_file_location(name, FLOW / "__init__.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def git(at: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args],
        cwd=at,
        check=True,
        capture_output=True,
        text=True,
        env={**os.environ, **GIT_ENV},
    ).stdout.strip()


def repository(at: Path, *, branch: str = "main") -> Path:
    at.mkdir(parents=True, exist_ok=True)
    git(at, "init", f"--initial-branch={branch}")
    (at / "fixture.txt").write_text("fixture\n", encoding="utf-8")
    git(at, "add", "fixture.txt")
    git(at, "commit", "-m", "fixture")
    return at
