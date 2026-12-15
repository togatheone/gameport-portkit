"""Structured catalog for observed game mechanics."""

from __future__ import annotations

from typing import Any
from .localization import tr


MECHANIC_CATEGORIES = {"movement", "combat", "stealth", "interaction", "inventory", "vehicle",
                       "mission", "environment", "ui", "audio", "ai", "other"}


def validate_catalog(data: dict[str, Any], known_test_ids: set[str] | None = None) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    if data.get("schema_version") != 1:
        errors.append("schema_version must be 1.")
    if not isinstance(data.get("game"), dict) or not str(data.get("game", {}).get("name", "")).strip():
        errors.append("game.name is required.")
    mechanics = data.get("mechanics")
    if not isinstance(mechanics, list):
        errors.append("mechanics must be an array.")
        return errors, warnings
    ids: set[str] = set()
    for index, item in enumerate(mechanics):
        label = f"mechanics[{index}]"
        if not isinstance(item, dict):
            errors.append(f"{label} must be an object.")
            continue
        mechanic_id = str(item.get("id", "")).strip()
        if not mechanic_id or mechanic_id in ids:
            errors.append(f"{label} has a missing or duplicate id.")
        ids.add(mechanic_id)
        for field in ("name", "summary", "trigger", "rules", "feedback", "status"):
            if not item.get(field):
                errors.append(f"{label}.{field} is required.")
        if item.get("category") not in MECHANIC_CATEGORIES:
            errors.append(f"{label}.category must be one of: {', '.join(sorted(MECHANIC_CATEGORIES))}.")
        if item.get("status") not in {"observed", "reproduced", "implemented", "verified"}:
            errors.append(f"{label}.status must be observed, reproduced, implemented, or verified.")
        for field in ("rules", "inputs", "outputs", "dependencies", "sources", "tests", "test_ids"):
            if field in item and not isinstance(item[field], list):
                errors.append(f"{label}.{field} must be an array.")
        if known_test_ids is not None:
            for test_id in item.get("test_ids", []):
                if test_id not in known_test_ids:
                    errors.append(f"{label} references unknown test id `{test_id}`.")
        sources = item.get("sources", [])
        if not sources:
            warnings.append(f"{mechanic_id}: no observation source is recorded.")
        for dependency in item.get("dependencies", []):
            if dependency not in ids and dependency not in {m.get("id") for m in mechanics if isinstance(m, dict)}:
                warnings.append(f"{mechanic_id}: dependency `{dependency}` is not in this catalog.")
    return errors, warnings


def render_markdown(data: dict[str, Any], language: str = "en-US") -> str:
    game = data.get("game", {})
    lines = [f"# {tr(language, 'mechanics.title', name=game.get('name', 'Unnamed game'))}", "",
             f"{tr(language, 'mechanics.version', version=game.get('version', 'unspecified'))}", "",
             f"> {tr(language, 'mechanics.note')}", "",
             f"{tr(language, 'mechanics.count')}: **{len(data.get('mechanics', []))}**", ""]
    for category in sorted(MECHANIC_CATEGORIES):
        group = [m for m in data.get("mechanics", []) if m.get("category") == category]
        if not group:
            continue
        category_label = tr(language, f"category.{category}")
        lines.extend([f"## {category_label}", ""])
        for item in group:
            status = tr(language, f"mechanics.state.{item['status']}")
            lines.extend([f"### {item['id']} — {item['name']}", "", item["summary"], "",
                          f"- **{tr(language, 'mechanics.status')}:** {status}",
                          f"- **{tr(language, 'mechanics.trigger')}:** {item['trigger']}",
                          f"- **{tr(language, 'mechanics.rules')}:** {'; '.join(item.get('rules', []))}",
                          f"- **{tr(language, 'mechanics.feedback')}:** {item['feedback']}"])
            labels = {"inputs": "mechanics.inputs", "outputs": "mechanics.outputs",
                      "dependencies": "mechanics.dependencies", "sources": "mechanics.sources",
                      "tests": "mechanics.tests", "test_ids": "mechanics.test_ids"}
            for field, key in labels.items():
                values = item.get(field, [])
                if values:
                    lines.append(f"- **{tr(language, key)}:** {'; '.join(str(v) for v in values)}")
            lines.append("")
    return "\n".join(lines)


def render_mermaid(data: dict[str, Any]) -> str:
    lines = ["flowchart LR"]
    ids = {m.get("id") for m in data.get("mechanics", [])}
    for item in data.get("mechanics", []):
        node = str(item["id"]).replace("-", "_")
        label = str(item["name"]).replace('"', "'")
        lines.append(f'  {node}["{label}"]')
        for dependency in item.get("dependencies", []):
            if dependency in ids:
                lines.append(f"  {str(dependency).replace('-', '_')} --> {node}")
    return "\n".join(lines) + "\n"
