"""Test cases and results tracked across target configurations."""

from __future__ import annotations

from datetime import date
from typing import Any
from .localization import tr


RESULTS = {"pass", "fail", "inconclusive"}
PRIORITIES = {"low", "medium", "high"}
ENVIRONMENT_FIELDS = ("platform", "device", "controller", "resolution", "locale")


def new_matrix(project: str) -> dict[str, Any]:
    return {"schema_version": 1, "project": project, "stale_after_days": 90, "tests": []}


def validate(data: dict[str, Any], progress: dict[str, Any] | None = None,
             mechanics: dict[str, Any] | None = None) -> list[str]:
    errors = []
    if data.get("schema_version") != 1:
        errors.append("schema_version must be 1.")
    if not str(data.get("project", "")).strip():
        errors.append("project is required.")
    stale = data.get("stale_after_days", 90)
    if not isinstance(stale, int) or stale < 1:
        errors.append("stale_after_days must be a positive integer.")
    tests = data.get("tests")
    if not isinstance(tests, list):
        errors.append("tests must be an array.")
        return errors
    test_ids: set[str] = set()
    run_ids: set[str] = set()
    req_ids = {r.get("id") for r in (progress or {}).get("requirements", []) if isinstance(r, dict)}
    mechanic_ids = {m.get("id") for m in (mechanics or {}).get("mechanics", []) if isinstance(m, dict)}
    for index, test in enumerate(tests):
        label = f"tests[{index}]"
        if not isinstance(test, dict):
            errors.append(f"{label} must be an object.")
            continue
        test_id = str(test.get("id", "")).strip()
        if not test_id or test_id in test_ids:
            errors.append(f"{label} has a missing or duplicate id.")
        test_ids.add(test_id)
        for field in ("title", "category", "expected_result"):
            if not str(test.get(field, "")).strip():
                errors.append(f"{label}.{field} is required.")
        if test.get("priority") not in PRIORITIES:
            errors.append(f"{label}.priority must be low, medium, or high.")
        if not isinstance(test.get("steps"), list) or not test.get("steps"):
            errors.append(f"{label}.steps must contain at least one test step.")
        for field, known, label_name in (("requirement_ids", req_ids, "requirement"),
                                         ("mechanic_ids", mechanic_ids, "mechanic")):
            refs = test.get(field, [])
            if not isinstance(refs, list):
                errors.append(f"{label}.{field} must be an array.")
                continue
            if progress is not None and field == "requirement_ids":
                for ref in refs:
                    if ref not in known:
                        errors.append(f"{label} references unknown {label_name} id `{ref}`.")
            if mechanics is not None and field == "mechanic_ids":
                for ref in refs:
                    if ref not in known:
                        errors.append(f"{label} references unknown {label_name} id `{ref}`.")
        runs = test.get("runs", [])
        if not isinstance(runs, list):
            errors.append(f"{label}.runs must be an array.")
            continue
        for rindex, run in enumerate(runs):
            rlabel = f"{label}.runs[{rindex}]"
            if not isinstance(run, dict):
                errors.append(f"{rlabel} must be an object.")
                continue
            run_id = str(run.get("run_id", "")).strip()
            if not run_id or run_id in run_ids:
                errors.append(f"{rlabel}.run_id is missing or duplicated.")
            run_ids.add(run_id)
            env = run.get("environment")
            if not isinstance(env, dict):
                errors.append(f"{rlabel}.environment must be an object.")
            else:
                for field in ("platform", "device"):
                    if not str(env.get(field, "")).strip():
                        errors.append(f"{rlabel}.environment.{field} is required.")
            if run.get("result") not in RESULTS:
                errors.append(f"{rlabel}.result must be pass, fail, or inconclusive.")
            if not str(run.get("build", "")).strip():
                errors.append(f"{rlabel}.build is required.")
            if not str(run.get("reference", "")).strip():
                errors.append(f"{rlabel}.reference is required.")
            try:
                checked = date.fromisoformat(str(run.get("checked_at", "")))
                if checked > date.today():
                    errors.append(f"{rlabel}.checked_at cannot be in the future.")
            except ValueError:
                errors.append(f"{rlabel}.checked_at must be an ISO date (YYYY-MM-DD).")
    return errors


def add_test(data: dict[str, Any], *, test_id: str, title: str, category: str,
             priority: str, steps: list[str], expected_result: str,
             requirement_ids: list[str], mechanic_ids: list[str]) -> None:
    if any(test.get("id") == test_id for test in data["tests"]):
        raise ValueError(f"Test id already exists: {test_id}")
    data["tests"].append({"id": test_id, "title": title, "category": category,
                          "priority": priority, "steps": steps,
                          "expected_result": expected_result,
                          "requirement_ids": requirement_ids,
                          "mechanic_ids": mechanic_ids, "runs": []})


def record_run(data: dict[str, Any], *, test_id: str, platform: str, device: str,
               build: str, result: str, reference: str, controller: str = "",
               resolution: str = "", locale: str = "", notes: str = "",
               checked_at: str | None = None) -> None:
    matches = [test for test in data["tests"] if test.get("id") == test_id]
    if not matches:
        raise ValueError(f"Unknown test id: {test_id}")
    test = matches[0]
    run_number = len(test["runs"]) + 1
    test["runs"].append({
        "run_id": f"{test_id}-run-{run_number:03d}",
        "environment": {"platform": platform, "device": device,
                        "controller": controller, "resolution": resolution,
                        "locale": locale},
        "build": build, "result": result,
        "checked_at": checked_at or date.today().isoformat(),
        "reference": reference, "notes": notes,
    })


def latest_by_environment(test: dict[str, Any]) -> list[dict[str, Any]]:
    newest: dict[tuple[str, ...], tuple[str, int, dict[str, Any]]] = {}
    for index, run in enumerate(test.get("runs", [])):
        env = run.get("environment", {})
        key = tuple(str(env.get(field, "")) for field in ENVIRONMENT_FIELDS)
        checked = str(run.get("checked_at", ""))
        old = newest.get(key)
        if old is None or (checked, index) >= (old[0], old[1]):
            newest[key] = (checked, index, run)
    return [item[2] for item in newest.values()]


def render_markdown(data: dict[str, Any], language: str = "en-US") -> str:
    stale_after = data.get("stale_after_days", 90)
    today = date.today()
    lines = [f"# {tr(language, 'matrix.title', name=data['project'])}", "",
             f"> {tr(language, 'matrix.note')}", ""]
    for test in data["tests"]:
        lines.extend([f"## {test['id']} — {test['title']}", "",
                      f"- **{tr(language, 'matrix.priority_area')}:** {test['priority']} / {test['category']}",
                      f"- **{tr(language, 'matrix.requirements')}:** {', '.join(test.get('requirement_ids', [])) or '—'}",
                      f"- **{tr(language, 'matrix.mechanics')}:** {', '.join(test.get('mechanic_ids', [])) or '—'}",
                      f"- **{tr(language, 'matrix.steps')}:** {'; '.join(test['steps'])}",
                      f"- **{tr(language, 'matrix.expected')}:** {test['expected_result']}", "",
                      f"| {tr(language, 'matrix.environment')} | {tr(language, 'matrix.build')} | {tr(language, 'matrix.latest')} | {tr(language, 'matrix.date')} | {tr(language, 'matrix.evidence')} | {tr(language, 'matrix.notes')} |",
                      "|---|---|---|---|---|---|"])
        runs = latest_by_environment(test)
        if not runs:
            lines.append(f"| — | — | {tr(language, 'matrix.not_run')} | — | — | — |")
        for run in runs:
            env = run["environment"]
            parts = [env.get("platform", ""), env.get("device", "")]
            parts.extend(env.get(k, "") for k in ("controller", "resolution", "locale") if env.get(k))
            label = " / ".join(parts)
            try:
                age = (today - date.fromisoformat(run["checked_at"])).days
            except ValueError:
                age = stale_after + 1
            result = tr(language, f"matrix.{run['result']}")
            if age > stale_after:
                result += tr(language, "matrix.stale")
            safe = lambda value: str(value).replace("|", "\\|").replace("\n", " ")
            lines.append(f"| {safe(label)} | {safe(run['build'])} | {result} | {run['checked_at']} | `{safe(run['reference'])}` | {safe(run.get('notes', ''))} |")
        lines.append("")
        if len(test.get("runs", [])) > 1:
            lines.extend([f"### {tr(language, 'matrix.history')}", "", f"| {tr(language, 'matrix.run')} | {tr(language, 'matrix.date')} | {tr(language, 'matrix.build')} | {tr(language, 'matrix.environment')} | {tr(language, 'matrix.result')} | {tr(language, 'matrix.evidence')} |",
                          "|---|---|---|---|---|---|"])
            for run in test["runs"]:
                env = run.get("environment", {})
                config = " / ".join(str(env.get(field, "")) for field in ENVIRONMENT_FIELDS if env.get(field))
                safe = lambda value: str(value).replace("|", "\\|").replace("\n", " ")
                run_result = tr(language, f"matrix.{run['result']}")
                lines.append(f"| {run['run_id']} | {run['checked_at']} | {safe(run['build'])} | {safe(config)} | {run_result} | `{safe(run['reference'])}` |")
            lines.append("")
    if not data["tests"]:
        lines.append(tr(language, "matrix.empty") + "\n")
    lines.append(tr(language, "matrix.method", days=stale_after) + "\n")
    return "\n".join(lines)
