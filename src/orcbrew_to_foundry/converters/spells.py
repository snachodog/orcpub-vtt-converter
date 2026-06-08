"""Spell converter: orcbrew → Foundry dnd5e spell item."""

import re
from .base import SCHOOL_MAP, item_skeleton, make_id, to_html


def _parse_activation(casting_time: str) -> tuple[str, int]:
    s = (casting_time or "").lower()
    if "bonus action" in s:
        return "bonus", 1
    if "reaction" in s:
        return "reaction", 1
    if "action" in s:
        return "action", 1
    if "minute" in s:
        m = re.search(r"(\d+)", s)
        return "minute", int(m.group(1)) if m else 1
    if "hour" in s:
        m = re.search(r"(\d+)", s)
        return "hour", int(m.group(1)) if m else 1
    return "special", 1


def _parse_duration(duration: str) -> tuple[str, str, bool]:
    """Return (value, units, is_concentration)."""
    s = (duration or "").strip()
    concentration = "concentration" in s.lower()
    # Strip concentration prefix
    s = re.sub(r"(?i)concentration,?\s*up to\s*", "", s).strip()

    sl = s.lower()
    if "instantaneous" in sl:
        return s, "inst", concentration
    if "round" in sl:
        m = re.search(r"(\d+)", s)
        return m.group(1) if m else "1", "round", concentration
    if "minute" in sl:
        m = re.search(r"(\d+)", s)
        return m.group(1) if m else "1", "minute", concentration
    if "hour" in sl:
        m = re.search(r"(\d+)", s)
        return m.group(1) if m else "1", "hour", concentration
    if "day" in sl:
        m = re.search(r"(\d+)", s)
        return m.group(1) if m else "1", "day", concentration
    if "until dispelled" in sl:
        return s, "disp", concentration
    if "permanent" in sl:
        return s, "perm", concentration
    if "special" in sl:
        return s, "spec", concentration
    return s, "inst", concentration


def _parse_range(range_str: str) -> tuple[int | None, str]:
    """Return (value, units)."""
    s = (range_str or "").strip()
    sl = s.lower()
    if "self" in sl:
        return None, "self"
    if "touch" in sl:
        return None, "touch"
    if "sight" in sl:
        return None, "spec"
    if "unlimited" in sl:
        return None, "spec"
    m = re.search(r"(\d+)\s*(feet|ft|miles?|mi)", sl)
    if m:
        val = int(m.group(1))
        unit = "ft" if m.group(2) in ("feet", "ft") else "mi"
        return val, unit
    return None, "ft"


def convert_spell(key: str, data: dict, pack_name: str, log) -> dict | None:
    name = data.get("name")
    if not name:
        log("error", "spells", key, "Missing required field: :name")
        return None

    school_raw = str(data.get("school", "")).lower()
    school = SCHOOL_MAP.get(school_raw, "unk")
    if school == "unk" and school_raw:
        log("warning", "spells", key, f"Unrecognized school: {school_raw!r}")

    casting_time = data.get("casting-time", "")
    act_type, act_cost = _parse_activation(str(casting_time))

    duration_raw = data.get("duration", "")
    dur_val, dur_units, concentration = _parse_duration(str(duration_raw))

    range_raw = data.get("range", "")
    range_val, range_units = _parse_range(str(range_raw))

    components = data.get("components", {}) or {}
    mat_component = components.get("material-component", "") or ""

    entity = item_skeleton(name, "spell", "icons/svg/explosion.svg", key, pack_name)
    entity["system"] = {
        "description": {"value": to_html(data.get("description", "")), "chat": ""},
        "source": {"book": pack_name, "page": ""},
        "level": int(data.get("level", 0) or 0),
        "school": school,
        "components": {
            "vocal": bool(components.get("verbal", False)),
            "somatic": bool(components.get("somatic", False)),
            "material": bool(components.get("material", False)),
            "ritual": False,
            "concentration": concentration,
        },
        "materials": {
            "value": str(mat_component) if mat_component else "",
            "consumed": False,
            "cost": 0,
            "supply": 0,
        },
        "activation": {"type": act_type, "cost": act_cost, "condition": ""},
        "duration": {"value": dur_val, "units": dur_units, "special": ""},
        "range": {"value": range_val, "long": None, "units": range_units},
        "target": {"value": None, "width": None, "units": "", "type": "", "prompt": True},
        "preparation": {"mode": "prepared", "prepared": False},
        "scaling": {"mode": "none", "formula": ""},
    }
    return entity


def convert_spells(pack_name: str, spells_data: dict, log) -> list[dict]:
    results = []
    for key, data in spells_data.items():
        try:
            entity = convert_spell(str(key), data, pack_name, log)
            if entity:
                results.append(entity)
        except Exception as e:
            log("error", "spells", key, str(e))
    return results
