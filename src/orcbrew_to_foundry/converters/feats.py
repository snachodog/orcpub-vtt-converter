"""Feat and invocation converter: orcbrew → Foundry dnd5e feat item."""

from .base import item_skeleton, to_html


def _build_prereq_string(data: dict) -> str:
    parts = []
    prereqs = data.get("prereqs", []) or []
    if isinstance(prereqs, list):
        parts.extend(str(p) for p in prereqs if p)
    elif isinstance(prereqs, dict):
        parts.extend(str(k) for k in prereqs.keys())

    path_prereqs = data.get("path-prereqs", {}) or {}
    race_prereqs = path_prereqs.get("race", {}) or {}
    if isinstance(race_prereqs, dict):
        parts.extend(str(k).replace("-", " ").title() for k in race_prereqs.keys())

    return "; ".join(parts)


def convert_feat(key: str, data: dict, pack_name: str, log) -> dict | None:
    name = data.get("name")
    if not name:
        log("error", "feats", key, "Missing required field: :name")
        return None

    prereq_text = _build_prereq_string(data)

    entity = item_skeleton(name, "feat", "icons/svg/book.svg", key, pack_name)
    entity["system"] = {
        "description": {"value": to_html(data.get("description", "") or ""), "chat": ""},
        "source": {"book": pack_name},
        "prerequisites": {"level": None, "items": [], "other": prereq_text},
        "type": {"value": "feat"},
    }
    return entity


def convert_feats(pack_name: str, feats_data: dict, log) -> list[dict]:
    results = []
    for key, data in feats_data.items():
        try:
            entity = convert_feat(str(key), data, pack_name, log)
            if entity:
                results.append(entity)
        except Exception as e:
            log("error", "feats", key, str(e))
    return results


def convert_invocation(key: str, data: dict, pack_name: str, log) -> dict | None:
    name = data.get("name")
    if not name:
        log("error", "invocations", key, "Missing required field: :name")
        return None

    display_name = f"{name} (Eldritch Invocation)"
    entity = item_skeleton(display_name, "feat", "icons/svg/book.svg", key, pack_name)
    entity["system"] = {
        "description": {"value": to_html(data.get("description", "") or ""), "chat": ""},
        "source": {"book": pack_name},
        "prerequisites": {"level": None, "items": [], "other": ""},
        "type": {"value": "class"},
    }
    return entity


def convert_invocations(pack_name: str, inv_data: dict, log) -> list[dict]:
    results = []
    for key, data in inv_data.items():
        try:
            entity = convert_invocation(str(key), data, pack_name, log)
            if entity:
                results.append(entity)
        except Exception as e:
            log("error", "invocations", key, str(e))
    return results
