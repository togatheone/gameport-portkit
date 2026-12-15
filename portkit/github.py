"""Optional GitHub publishing through the official GitHub CLI."""

from __future__ import annotations

import shutil
import subprocess


def publish_gist(content: str, filename: str, description: str, public: bool = False,
                 confirmed: bool = False) -> str:
    if not confirmed:
        raise ValueError("Upload requires --confirm-upload. Review the report before publishing.")
    gh = shutil.which("gh")
    if not gh:
        raise RuntimeError("GitHub CLI `gh` was not found. Install and authenticate it, then retry.")
    command = [gh, "gist", "create", "-", "--filename", filename, "--desc", description]
    if public:
        command.append("--public")
    result = subprocess.run(command, input=content, text=True, capture_output=True, check=False)
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or "GitHub CLI failed to create the gist.")
    return result.stdout.strip()
