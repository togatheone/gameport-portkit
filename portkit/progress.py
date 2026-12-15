"""Evidence-backed progress calculations for game ports."""

from __future__ import annotations

from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any
import json
from .localization import tr, warning as localize_warning


STATUS_SCORE = {
    "planned": 0.0,
    "in_progress": 0.25,
    "implemented": 0.60,
    "verified": 0.85,
    "accepted": 1.0,
}

EVIDENCE_DEPTH = {
    "design_review": 0.15,
    "source_reference": 0.25,
    "build": 0.35,
    "automated_test": 0.55,
    "emulator_test": 0.75,
    "device_test": 0.90,
    "release_acceptance": 1.0,
}

EVIDENCE_ORDER = {name: i for i, name in enumerate(EVIDENCE_DEPTH)}


def load_manifest(path: str | Path) -> dict[str, Any]:
    with Path(path).open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ValueError("The manifest root must be a JSON object.")
    return data


def _parse_date(value: str) -> date:
    return date.fromisoformat(value[:10])


def validate_manifest(data: dict[str, Any]) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    if data.get("schema_version") != 1:
        errors.append("schema_version must be 1.")
    project = data.get("project")
    if not isinstance(project, dict) or not str(project.get("name", "")).strip():
        errors.append("project.name is required.")
    policy = data.get("policy", {})
    stale_after = policy.get("stale_after_days", 90) if isinstance(policy, dict) else 90
    if not isinstance(stale_after, int) or stale_after < 1:
        errors.append("policy.stale_after_days must be a positive integer.")
        stale_after = 90

    items = data.get("requirements")
    if not isinstance(items, list) or not items:
        errors.append("requirements must be a non-empty array.")
        return errors, warnings

    today = datetime.now(timezone.utc).date()
    ids: set[str] = set()
    total_weight = 0.0
    valid_items: list[dict[str, Any]] = []
    for index, item in enumerate(items):
        label = f"requirements[{index}]"
        if not isinstance(item, dict):
            errors.append(f"{label} must be an object.")
            continue
        item_id = str(item.get("id", "")).strip()
        if not item_id:
            errors.append(f"{label}.id is required.")
        elif item_id in ids:
            errors.append(f"Duplicate requirement id: {item_id}.")
        ids.add(item_id)
        if not str(item.get("title", "")).strip():
            errors.append(f"{label}.title is required.")
        try:
            weight = float(item.get("weight"))
            if weight <= 0:
                raise ValueError
            total_weight += weight
        except (TypeError, ValueError):
            errors.append(f"{label}.weight must be a positive number.")
        status = item.get("status")
        if status not in STATUS_SCORE:
            errors.append(f"{label}.status must be one of: {', '.join(STATUS_SCORE)}.")
        acceptance = item.get("acceptance_criteria")
        if not isinstance(acceptance, list) or not acceptance:
            errors.append(f"{label}.acceptance_criteria must contain at least one item.")
        else:
            acceptance_ids: set[str] = set()
            for aindex, criterion in enumerate(acceptance):
                if not isinstance(criterion, dict):
                    errors.append(f"{label}.acceptance_criteria[{aindex}] must be an object.")
                    continue
                aid = str(criterion.get("id", "")).strip()
                if not aid or aid in acceptance_ids:
                    errors.append(f"{label} has a missing or duplicate acceptance criterion id.")
                acceptance_ids.add(aid)
                if not str(criterion.get("text", "")).strip():
                    errors.append(f"{label}.acceptance_criteria[{aindex}].text is required.")
                if not isinstance(criterion.get("met", False), bool):
                    errors.append(f"{label}.acceptance_criteria[{aindex}].met must be boolean.")
            if status == "accepted" and any(
                not c.get("met", False) for c in acceptance if isinstance(c, dict)
            ):
                errors.append(f"{label} is accepted but not all acceptance criteria are marked met.")

        evidence = item.get("evidence", [])
        if not isinstance(evidence, list):
            errors.append(f"{label}.evidence must be an array.")
            evidence = []
        valid_items.append(item)
        for eindex, record in enumerate(evidence):
            elabel = f"{label}.evidence[{eindex}]"
            if not isinstance(record, dict):
                errors.append(f"{elabel} must be an object.")
                continue
            if record.get("kind") not in EVIDENCE_DEPTH:
                errors.append(f"{elabel}.kind must be one of: {', '.join(EVIDENCE_DEPTH)}.")
            if record.get("result") not in {"pass", "fail", "inconclusive"}:
                errors.append(f"{elabel}.result must be pass, fail, or inconclusive.")
            if not str(record.get("reference", "")).strip():
                errors.append(f"{elabel}.reference is required (file, URL, commit, or log id).")
            if not str(record.get("scope", "")).strip():
                errors.append(f"{elabel}.scope is required (for example desktop, emulator, device).")
            try:
                checked = _parse_date(str(record.get("checked_at", "")))
                if checked > today:
                    warnings.append(f"{elabel}: future-dated evidence will be ignored.")
            except ValueError:
                errors.append(f"{elabel}.checked_at must be an ISO date (YYYY-MM-DD).")

    if abs(total_weight - 100.0) > 0.01:
        errors.append(f"Requirement weights must total 100; current total is {total_weight:g}.")

    for item in valid_items:
        label = item.get("id", "?")
        current = _current_evidence(item, stale_after, today)
        recent_pass = [record for record in current if record["result"] == "pass"]
        if item.get("status") == "accepted" and not recent_pass:
            errors.append(f"{label}: accepted status requires current passing evidence within {stale_after} days.")
        elif item.get("status") in {"implemented", "verified"} and not recent_pass:
            warnings.append(f"{label}: status is {item.get('status')} but has no passing evidence within {stale_after} days.")
        if item.get("gate", False) and item.get("status") == "accepted" and not recent_pass:
            warnings.append(f"{label}: release gate is accepted but current evidence is missing or stale.")
        if any(record["result"] == "fail" for record in current):
            warnings.append(f"{label}: latest evidence for at least one test scope failed; review before claiming readiness.")
    return errors, warnings


def _current_evidence(item: dict[str, Any], stale_after: int, today: date) -> list[dict[str, Any]]:
    """Return the newest in-date record per evidence kind and scope.

    A newer failure replaces an older pass for that same scope, while results from
    distinct test scopes (for example emulator and device) remain independently useful.
    """
    newest: dict[tuple[str, str], tuple[date, dict[str, Any]]] = {}
    for record in item.get("evidence", []):
        if not isinstance(record, dict) or record.get("kind") not in EVIDENCE_DEPTH:
            continue
        try:
            checked = _parse_date(str(record.get("checked_at", "")))
        except ValueError:
            continue
        age = (today - checked).days
        if age < 0 or age > stale_after:
            continue
        key = (record["kind"], str(record.get("scope", "")))
        previous = newest.get(key)
        if previous is None or checked >= previous[0]:
            newest[key] = (checked, record)
    return [record for _, record in newest.values()]


def analyze(data: dict[str, Any]) -> dict[str, Any]:
    errors, warnings = validate_manifest(data)
    if errors:
        raise ValueError("Invalid manifest:\n- " + "\n- ".join(errors))
    policy = data.get("policy", {})
    stale_after = int(policy.get("stale_after_days", 90))
    today = datetime.now(timezone.utc).date()
    requirements = data["requirements"]
    implementation = 0.0
    evidence_coverage = 0.0
    verification_depth = 0.0
    category_totals: dict[str, dict[str, float]] = {}
    gates: list[dict[str, Any]] = []
    rows: list[dict[str, Any]] = []

    for item in requirements:
        weight = float(item["weight"])
        state_score = STATUS_SCORE[item["status"]]
        implementation += weight * state_score
        evidence = _current_evidence(item, stale_after, today)
        max_depth = max((EVIDENCE_DEPTH[e["kind"]] for e in evidence), default=0.0)
        if any(e["result"] == "pass" for e in evidence):
            evidence_coverage += weight
        verification_depth += weight * max(
            (EVIDENCE_DEPTH[e["kind"]] for e in evidence if e["result"] == "pass"), default=0.0
        )
        category = str(item.get("category", "Uncategorized"))
        bucket = category_totals.setdefault(category, {"weight": 0.0, "implementation": 0.0, "evidence": 0.0})
        bucket["weight"] += weight
        bucket["implementation"] += weight * state_score
        bucket["evidence"] += weight if evidence else 0.0

        gate = bool(item.get("gate", False))
        minimum_kind = item.get("minimum_gate_evidence", "automated_test")
        passed_kinds = [e["kind"] for e in evidence if e["result"] == "pass"]
        meets_evidence = False
        if minimum_kind in EVIDENCE_ORDER:
            minimum_order = EVIDENCE_ORDER[minimum_kind]
            meets_evidence = any(EVIDENCE_ORDER[kind] >= minimum_order for kind in passed_kinds)
        acceptance_met = all(c.get("met", False) for c in item["acceptance_criteria"])
        gate_pass = item["status"] == "accepted" and acceptance_met and meets_evidence
        if gate:
            gates.append({"id": item["id"], "title": item["title"], "passed": gate_pass,
                          "minimum_evidence": minimum_kind, "has_evidence": meets_evidence})
        rows.append({"id": item["id"], "title": item["title"], "category": category,
                     "weight": weight, "status": item["status"], "score": state_score,
                     "evidence_depth": max((EVIDENCE_DEPTH[e["kind"]] for e in evidence if e["result"] == "pass"), default=0.0),
                     "evidence_count": sum(1 for e in evidence if e["result"] == "pass"),
                     "gate": gate, "gate_pass": gate_pass})

    total_weight = sum(float(item["weight"]) for item in requirements)
    return {
        "project": data["project"],
        "implementation_pct": implementation / total_weight * 100.0,
        "evidence_coverage_pct": evidence_coverage / total_weight * 100.0,
        "verification_depth_pct": verification_depth / total_weight * 100.0,
        "gates": gates,
        "release_ready": all(g["passed"] for g in gates) if gates else None,
        "categories": category_totals,
        "requirements": rows,
        "warnings": warnings,
        "stale_after_days": stale_after,
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }


def render_markdown(result: dict[str, Any], language: str = "en-US") -> str:
    project = result["project"]
    ready = result["release_ready"]
    readiness = tr(language, "progress.pass") if ready is True else tr(language, "progress.fail") if ready is False else tr(language, "progress.no_gates")
    lines = [
        f"# {tr(language, 'progress.title', name=project.get('name', 'Unnamed project'))}",
        "",
        tr(language, "progress.generated", date=result["generated_at"]),
        "",
        f"> {tr(language, 'progress.note')}",
        "",
        f"| {tr(language, 'progress.measure')} | {tr(language, 'progress.result')} |",
        "|---|---:|",
        f"| {tr(language, 'progress.implementation')} | **{result['implementation_pct']:.1f}%** |",
        f"| {tr(language, 'progress.coverage')} | **{result['evidence_coverage_pct']:.1f}%** |",
        f"| {tr(language, 'progress.depth')} | **{result['verification_depth_pct']:.1f}%** |",
        f"| {tr(language, 'progress.gates')} | **{readiness}** |",
        "",
        f"## {tr(language, 'progress.requirements')}",
        "",
        f"| {tr(language, 'progress.id')} | {tr(language, 'progress.area')} | {tr(language, 'progress.requirement')} | {tr(language, 'progress.weight')} | {tr(language, 'progress.state')} | {tr(language, 'progress.evidence')} | {tr(language, 'progress.gate')} |",
        "|---|---|---|---:|---|---:|---|",
    ]
    for row in result["requirements"]:
        evidence = tr(language, "progress.evidence_count", count=row["evidence_count"], depth=f"{row['evidence_depth'] * 100:.0f}")
        gate = tr(language, "progress.pass") if row["gate_pass"] else tr(language, "progress.open") if row["gate"] else "—"
        state = tr(language, f"state.{row['status']}")
        category_key = f"category.{row['category']}"
        category = tr(language, category_key)
        if category == category_key:
            category = row["category"]
        lines.append(f"| {row['id']} | {category} | {row['title']} | {row['weight']:g} | {state} | {evidence} | {gate} |")
    lines.extend(["", f"## {tr(language, 'progress.gate_section')}", ""])
    if result["gates"]:
        for gate in result["gates"]:
            mark = "[x]" if gate["passed"] else "[ ]"
            lines.append(f"- {mark} {gate['id']}: {gate['title']} ({tr(language, 'progress.minimum_evidence')}: `{gate['minimum_evidence']}`)")
    else:
        lines.append(tr(language, "progress.no_gate_message"))
    if result["warnings"]:
        lines.extend(["", f"## {tr(language, 'progress.review')}", ""])
        lines.extend(f"- {localize_warning(language, warning)}" for warning in result["warnings"])
    lines.extend(["", f"## {tr(language, 'progress.method')}", "", tr(language, "progress.method_text", days=result["stale_after_days"]), ""])
    return "\n".join(lines)
