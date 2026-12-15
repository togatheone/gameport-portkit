"""Dependency-free game asset inventory and version comparison."""

from __future__ import annotations

from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import struct
import wave
from .localization import tr


def _image_info(path: Path) -> dict:
    info: dict = {}
    try:
        with path.open("rb") as handle:
            header = handle.read(32)
        if header.startswith(b"\x89PNG\r\n\x1a\n") and len(header) >= 24:
            info["width"], info["height"] = struct.unpack(">II", header[16:24])
            info["format"] = "png"
        elif header[:6] in {b"GIF87a", b"GIF89a"} and len(header) >= 10:
            info["width"], info["height"] = struct.unpack("<HH", header[6:10])
            info["format"] = "gif"
        elif header.startswith(b"BM") and len(header) >= 26:
            dib_size = struct.unpack("<I", header[14:18])[0]
            if dib_size >= 40 and len(header) >= 26:
                info["width"], info["height"] = struct.unpack("<ii", header[18:26])
                info["width"], info["height"] = abs(info["width"]), abs(info["height"])
                info["format"] = "bmp"
    except OSError:
        pass
    return info


def _audio_info(path: Path) -> dict:
    try:
        with wave.open(str(path), "rb") as handle:
            return {"format": "wav", "channels": handle.getnchannels(),
                    "sample_rate": handle.getframerate(), "bits_per_sample": handle.getsampwidth() * 8,
                    "frames": handle.getnframes()}
    except (wave.Error, OSError, EOFError):
        return {}


def scan(root: str | Path, hash_files: bool = False) -> dict:
    root_path = Path(root).expanduser().resolve()
    if not root_path.is_dir():
        raise ValueError(f"Asset root is not a directory: {root_path}")
    files = []
    hashes: dict[str, list[str]] = {}
    extensions: dict[str, dict[str, int]] = {}
    for path in sorted(root_path.rglob("*")):
        if not path.is_file() or path.is_symlink():
            continue
        relative = path.relative_to(root_path).as_posix()
        size = path.stat().st_size
        ext = path.suffix.lower() or "[no extension]"
        record = {"path": relative, "size_bytes": size, "extension": ext}
        if ext in {".png", ".bmp", ".gif"}:
            record.update(_image_info(path))
        elif ext == ".wav":
            record.update(_audio_info(path))
        if hash_files:
            digest = hashlib.sha256()
            with path.open("rb") as handle:
                for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                    digest.update(chunk)
            record["sha256"] = digest.hexdigest()
            hashes.setdefault(record["sha256"], []).append(relative)
        files.append(record)
        bucket = extensions.setdefault(ext, {"count": 0, "size_bytes": 0})
        bucket["count"] += 1
        bucket["size_bytes"] += size
    duplicate_groups = [paths for paths in hashes.values() if len(paths) > 1]
    return {
        "schema_version": 1,
        "root_label": root_path.name,
        "scanned_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "hashed": hash_files,
        "summary": {"file_count": len(files), "total_bytes": sum(f["size_bytes"] for f in files),
                    "extension_groups": extensions, "duplicate_groups": duplicate_groups},
        "files": files,
    }


def compare(baseline: dict, candidate: dict) -> dict:
    before = {record["path"]: record for record in baseline.get("files", [])}
    after = {record["path"]: record for record in candidate.get("files", [])}
    added = sorted(set(after) - set(before))
    removed = sorted(set(before) - set(after))
    changed = []
    for path in sorted(set(before) & set(after)):
        old, new = before[path], after[path]
        updates = {}
        for key in ("sha256", "width", "height", "sample_rate", "channels", "bits_per_sample"):
            if key in old or key in new:
                if old.get(key) != new.get(key):
                    updates[key] = {"before": old.get(key), "after": new.get(key)}
        if old.get("size_bytes") != new.get("size_bytes"):
            updates["size_bytes"] = {"before": old.get("size_bytes"), "after": new.get("size_bytes")}
        if updates:
            changed.append({"path": path, "changes": updates})
    return {"baseline": baseline.get("root_label", "baseline"),
            "candidate": candidate.get("root_label", "candidate"),
            "added": added, "removed": removed, "changed": changed,
            "summary": {"added": len(added), "removed": len(removed), "changed": len(changed)}}


def render_comparison(result: dict, language: str = "en-US") -> str:
    lines = [f"# {tr(language, 'assets.title', before=result['baseline'], after=result['candidate'])}", "",
             f"{tr(language, 'assets.added')}: **{result['summary']['added']}** · {tr(language, 'assets.removed')}: **{result['summary']['removed']}** · {tr(language, 'assets.changed')}: **{result['summary']['changed']}**", ""]
    for key, items in (("assets.added", result["added"]), ("assets.removed", result["removed"])):
        title = tr(language, key)
        lines.extend([f"## {title}", ""])
        lines.extend(f"- `{path}`" for path in items) if items else lines.append(f"- {tr(language, 'assets.none')}")
        lines.append("")
    lines.extend([f"## {tr(language, 'assets.changed')}", ""])
    for item in result["changed"]:
        lines.append(f"- `{item['path']}`")
        for key, values in item["changes"].items():
            lines.append(f"  - {key}: {values['before']} → {values['after']}")
    if not result["changed"]:
        lines.append(f"- {tr(language, 'assets.none')}")
    lines.append("")
    return "\n".join(lines)
