"""Monster/NPC converter: orcbrew → Foundry dnd5e npc actor."""

import math
import re
from .base import (
    SIZE_MAP, SKILL_MAP, CR_TO_PROF, CR_TO_XP,
    actor_skeleton, item_skeleton, make_id, to_html, get_xp,
)


def _cr_prof(cr: float) -> int:
    for threshold in sorted(CR_TO_PROF.keys()):
        if cr <= threshold:
            return CR_TO_PROF[threshold]
    return 9


def _parse_speed(speed_str: str, log, key: str) -> tuple[int, str]:
    """Return (walk_speed_int, special_string)."""
    s = (speed_str or "").strip()
    # Walk is usually the first number
    m = re.search(r"(\d+)\s*ft", s)
    walk = int(m.group(1)) if m else 30
    # Remove the first match to get "special"
    rest = re.sub(r"^\d+\s*ft\.?,?\s*", "", s).strip().rstrip(",")
    if not m:
        log("warning", "monsters", key, f"Speed string could not be fully parsed: {s!r}")
    return walk, rest


def _parse_senses(senses_str: str) -> dict:
    s = (senses_str or "").lower()
    result = {
        "darkvision": 0,
        "blindsight": 0,
        "tremorsense": 0,
        "truesight": 0,
        "special": "",
        "passive": 10,
    }
    for sense in ("darkvision", "blindsight", "tremorsense", "truesight"):
        m = re.search(rf"{sense}\s+(\d+)", s)
        if m:
            result[sense] = int(m.group(1))
    m = re.search(r"passive perception\s+(\d+)", s)
    if m:
        result["passive"] = int(m.group(1))
    return result


def _hp_average(hp: dict) -> int:
    die_count = int(hp.get("die-count", 1) or 1)
    die = int(hp.get("die", 8) or 8)
    modifier = int(hp.get("modifier", 0) or 0)
    return math.floor(die_count * (die / 2 + 0.5) + modifier)


def _trait_to_item(trait: dict, pack_name: str) -> dict:
    ttype = trait.get("type")
    if ttype == "action":
        category = "action"
    elif ttype == "reaction":
        category = "reaction"
    elif ttype == "legendary":
        category = "legendary"
    else:
        category = "trait"

    tname = trait.get("name", "Unnamed Trait")
    feat = item_skeleton(tname, "feat", "icons/svg/book.svg", tname, pack_name)
    feat["system"] = {
        "description": {"value": to_html(trait.get("description", "") or ""), "chat": ""},
        "source": {"book": pack_name},
        "type": {"value": category},
        "activation": {
            "type": "action" if category == "action" else
                    "reaction" if category == "reaction" else "",
            "cost": 1 if category in ("action", "reaction") else None,
            "condition": "",
        },
    }
    return feat


def convert_monster(key: str, data: dict, pack_name: str, log) -> dict | None:
    name = data.get("name")
    if not name:
        log("error", "monsters", key, "Missing required field: :name")
        return None

    size_raw = str(data.get("size", "medium") or "medium").lower()
    size = SIZE_MAP.get(size_raw, "med")

    cr_raw = data.get("challenge", 0) or 0
    try:
        cr = float(cr_raw)
    except (ValueError, TypeError):
        cr = 0.0
    prof = _cr_prof(cr)
    xp = get_xp(cr)

    hp_data = data.get("hit-points", {}) or {}
    if isinstance(hp_data, dict):
        hp_avg = _hp_average(hp_data)
        die_count = int(hp_data.get("die-count", 1) or 1)
        die = int(hp_data.get("die", 8) or 8)
        modifier = int(hp_data.get("modifier", 0) or 0)
        hp_formula = f"{die_count}d{die}" + (f"+{modifier}" if modifier > 0 else f"{modifier}" if modifier < 0 else "")
    else:
        hp_avg = int(hp_data) if hp_data else 0
        hp_formula = str(hp_avg)

    speed_raw = str(data.get("speed", "30 ft.") or "30 ft.")
    walk_speed, speed_special = _parse_speed(speed_raw, log, key)

    ac = int(data.get("armor-class", 10) or 10)
    ac_notes = str(data.get("armor-notes", "") or "")
    ac_calc = "natural" if ac_notes else "default"

    abilities = {}
    for stat in ("str", "dex", "con", "int", "wis", "cha"):
        abilities[stat] = {"value": int(data.get(stat, 10) or 10), "proficient": 0}

    skills_raw = data.get("skills", {}) or {}
    skills_out = {}
    for skill_key, bonus in (skills_raw.items() if isinstance(skills_raw, dict) else []):
        fid = SKILL_MAP.get(str(skill_key))
        if fid:
            skills_out[fid] = {"value": 1}

    senses = _parse_senses(str(data.get("senses", "") or ""))

    monster_type = str(data.get("type", "") or "").lower()

    alignment = str(data.get("alignment", "") or "")

    entity = actor_skeleton(name, "icons/svg/mystery-man.svg", key, pack_name)

    # Build trait items
    trait_items = []
    for trait in (data.get("traits", []) or []):
        if isinstance(trait, dict):
            try:
                trait_items.append(_trait_to_item(trait, pack_name))
            except Exception as e:
                log("warning", "monsters", key, f"Trait conversion failed: {e}")

    entity["items"] = trait_items
    entity["system"] = {
        "abilities": abilities,
        "attributes": {
            "ac": {"value": ac, "calc": ac_calc, "formula": ac_notes},
            "hp": {
                "value": hp_avg,
                "max": hp_avg,
                "formula": hp_formula,
                "temp": None,
            },
            "speed": {"value": walk_speed, "units": "ft", "special": speed_special},
            "prof": prof,
        },
        "details": {
            "biography": {"value": to_html(data.get("description", "") or "")},
            "alignment": alignment,
            "race": "",
            "type": {
                "value": monster_type,
                "subtype": "",
                "swarm": "",
                "custom": "",
            },
            "cr": cr,
            "source": {"book": pack_name},
            "xp": {"value": xp},
        },
        "skills": skills_out,
        "traits": {
            "size": size,
            "senses": senses,
            "languages": {"value": [], "custom": ""},
        },
    }
    return entity


def convert_monsters(pack_name: str, monsters_data: dict, log) -> list[dict]:
    results = []
    for key, data in monsters_data.items():
        try:
            entity = convert_monster(str(key), data, pack_name, log)
            if entity:
                results.append(entity)
        except Exception as e:
            log("error", "monsters", key, str(e))
    return results
