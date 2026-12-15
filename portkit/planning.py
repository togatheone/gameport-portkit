"""Risk, decision, and scope-change records for a port project."""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Any
import json
from .localization import tr


LIKELIHOODS = {"low", "medium", "high"}
STATUSES = {"open", "mitigated", "accepted", "closed"}
CHANGE_TYPES = {"add", "remove", "reweight", "split", "merge", "other"}


def new_plan(project: str) -> dict[str, Any]:
    return {"schema_version": 1, "project": project,
            "risks": [], "decisions": [], "scope_changes": []}


def load(path: str | Path) -> dict[str, Any]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("Planning file root must be a JSON object.")
    return data


def save(path: str | Path, data: dict[str, Any]) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(target.name + ".tmp")
    temporary.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    temporary.replace(target)


def validate(data: dict[str, Any]) -> list[str]:
    errors = []
    if data.get("schema_version") != 1:
        errors.append("schema_version must be 1.")
    if not str(data.get("project", "")).strip():
        errors.append("project is required.")
    for section in ("risks", "decisions", "scope_changes"):
        if not isinstance(data.get(section), list):
            errors.append(f"{section} must be an array.")
    if errors:
        return errors
    for section, required in {
        "risks": ("id", "title", "likelihood", "impact", "status", "mitigation", "created_at"),
        "decisions": ("id", "title", "decision", "rationale", "decided_at"),
        "scope_changes": ("id", "change_type", "requirement_id", "description", "rationale", "changed_at"),
    }.items():
        ids = set()
        for index, item in enumerate(data[section]):
            label = f"{section}[{index}]"
            if not isinstance(item, dict):
                errors.append(f"{label} must be an object.")
                continue
            item_id = str(item.get("id", "")).strip()
            if not item_id or item_id in ids:
                errors.append(f"{label} has a missing or duplicate id.")
            ids.add(item_id)
            for field in required:
                if item.get(field) is None or not str(item.get(field, "")).strip():
                    errors.append(f"{label}.{field} is required.")
        if section == "risks":
            for index, item in enumerate(data[section]):
                if not isinstance(item, dict):
                    continue
                if item.get("likelihood") not in LIKELIHOODS or item.get("impact") not in LIKELIHOODS:
                    errors.append(f"risks[{index}] likelihood and impact must be low, medium, or high.")
                if item.get("status") not in STATUSES:
                    errors.append(f"risks[{index}].status must be open, mitigated, accepted, or closed.")
                if not isinstance(item.get("history", []), list):
                    errors.append(f"risks[{index}].history must be an array.")
        if section == "scope_changes":
            for index, item in enumerate(data[section]):
                if isinstance(item, dict) and item.get("change_type") not in CHANGE_TYPES:
                    errors.append(f"scope_changes[{index}].change_type is invalid.")
                if isinstance(item, dict):
                    for field in ("weight_before", "weight_after"):
                        value = item.get(field)
                        if value is not None and (not isinstance(value, (int, float)) or value < 0):
                            errors.append(f"scope_changes[{index}].{field} must be a non-negative number.")
    return errors


def add_risk(data: dict[str, Any], *, item_id: str, title: str, likelihood: str,
             impact: str, mitigation: str, owner: str = "", due: str = "") -> None:
    if any(item.get("id") == item_id for item in data["risks"]):
        raise ValueError(f"Risk id already exists: {item_id}")
    data["risks"].append({"id": item_id, "title": title, "likelihood": likelihood,
                          "impact": impact, "status": "open", "mitigation": mitigation,
                          "owner": owner, "due": due, "created_at": date.today().isoformat(),
                          "history": [{"date": date.today().isoformat(), "status": "open",
                                       "mitigation": mitigation}]})


def update_risk(data: dict[str, Any], item_id: str, status: str,
                mitigation: str | None = None) -> None:
    matches = [item for item in data["risks"] if item.get("id") == item_id]
    if not matches:
        raise ValueError(f"Unknown risk id: {item_id}")
    risk = matches[0]
    risk["status"] = status
    if mitigation is not None:
        risk["mitigation"] = mitigation
    risk["updated_at"] = date.today().isoformat()
    risk.setdefault("history", []).append({"date": risk["updated_at"],
                                           "status": risk["status"],
                                           "mitigation": risk["mitigation"]})


def add_decision(data: dict[str, Any], *, item_id: str, title: str, decision: str,
                 rationale: str, alternatives: list[str]) -> None:
    if any(item.get("id") == item_id for item in data["decisions"]):
        raise ValueError(f"Decision id already exists: {item_id}")
    data["decisions"].append({"id": item_id, "title": title, "decision": decision,
                              "rationale": rationale, "alternatives": alternatives,
                              "decided_at": date.today().isoformat()})


def add_scope_change(data: dict[str, Any], *, item_id: str, change_type: str,
                     requirement_id: str, description: str, rationale: str,
                     weight_before: float | None, weight_after: float | None,
                     approved_by: str = "") -> None:
    if any(item.get("id") == item_id for item in data["scope_changes"]):
        raise ValueError(f"Scope change id already exists: {item_id}")
    data["scope_changes"].append({"id": item_id, "change_type": change_type,
                                  "requirement_id": requirement_id, "description": description,
                                  "rationale": rationale, "weight_before": weight_before,
                                  "weight_after": weight_after, "approved_by": approved_by,
                                  "changed_at": date.today().isoformat()})


def render_markdown(data: dict[str, Any], language: str = "en-US") -> str:
    lines = [f"# {tr(language, 'planning.title', name=data['project'])}", ""]
    lines.extend([f"## {tr(language, 'planning.risks')}", "", f"| ID | {tr(language, 'planning.risk')} | {tr(language, 'planning.likelihood')} | {tr(language, 'planning.impact')} | {tr(language, 'planning.status')} | {tr(language, 'planning.owner')} | {tr(language, 'planning.due')} | {tr(language, 'planning.mitigation')} |",
                  "|---|---|---|---|---|---|---|---|"])
    rank = {"low": 1, "medium": 2, "high": 3}
    risks = sorted(data["risks"], key=lambda r: (r.get("status") != "open",
                                                  -(rank.get(r.get("impact"), 0) * rank.get(r.get("likelihood"), 0))))
    for risk in risks:
        likelihood = tr(language, f"planning.likelihood.{risk['likelihood']}")
        impact = tr(language, f"planning.impact.{risk['impact']}")
        status = tr(language, f"planning.status.{risk['status']}")
        lines.append(f"| {risk['id']} | {risk['title']} | {likelihood} | {impact} | {status} | {risk.get('owner', '')} | {risk.get('due', '')} | {risk['mitigation']} |")
    if not risks:
        lines.append(f"| — | {tr(language, 'planning.no_risks')} | — | — | — | — | — | — |")
    lines.extend(["", f"## {tr(language, 'planning.decisions')}", ""])
    for decision in data["decisions"]:
        lines.extend([f"### {decision['id']} — {decision['title']}", "",
                      f"- **{tr(language, 'planning.date')}:** {decision['decided_at']}",
                      f"- **{tr(language, 'planning.decision')}:** {decision['decision']}",
                      f"- **{tr(language, 'planning.rationale')}:** {decision['rationale']}"])
        if decision.get("alternatives"):
            lines.append(f"- **{tr(language, 'planning.alternatives')}:** {'; '.join(decision['alternatives'])}")
        lines.append("")
    if not data["decisions"]:
        lines.append(tr(language, "planning.no_decisions") + "\n")
    lines.extend([f"## {tr(language, 'planning.scope')}", "", f"| ID | {tr(language, 'planning.date')} | {tr(language, 'planning.change')} | {tr(language, 'planning.requirement')} | {tr(language, 'planning.description')} | {tr(language, 'planning.rationale')} | {tr(language, 'planning.weight')} |",
                  "|---|---|---|---|---|---|---|"])
    for change in data["scope_changes"]:
        before, after = change.get("weight_before"), change.get("weight_after")
        weight = f"{before if before is not None else '—'} → {after if after is not None else '—'}"
        change_type = tr(language, f"scope.{change['change_type']}")
        lines.append(f"| {change['id']} | {change['changed_at']} | {change_type} | {change['requirement_id']} | {change['description']} | {change['rationale']} | {weight} |")
    if not data["scope_changes"]:
        lines.append(f"| — | — | {tr(language, 'planning.no_scope')} | — | — | — | — |")
    lines.append("")
    return "\n".join(lines)
