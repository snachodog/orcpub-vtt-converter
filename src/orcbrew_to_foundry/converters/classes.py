"""Class and subclass converter: orcbrew → Foundry dnd5e class/subclass items."""

import re
from .base import STAT_MAP, item_skeleton, make_id, to_html


_SPELLCASTING_PROGRESSION = {1: "full", 2: "half", 3: "third"}


def _identifier(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def convert_class(key: str, data: dict, pack_name: str, log) -> dict | None:
    name = data.get("name")
    if not name:
        log("error", "classes", key, "Missing required field: :name")
        return None

    sc = data.get("spellcasting", {}) or {}
    level_factor = sc.get("level-factor") if sc else None
    progression = _SPELLCASTING_PROGRESSION.get(level_factor, "none")
    spell_ability_raw = sc.get("ability") if sc else None
    spell_ability = STAT_MAP.get(str(spell_ability_raw), "") if spell_ability_raw else ""

    description = (
        "<p><em>This class was imported from OrcPub/Dungeon Master's Vault. "
        "Hit dice, proficiencies, class features, and equipment require manual "
        "completion in Foundry VTT.</em></p>"
    )

    entity = item_skeleton(name, "class", "icons/svg/book.svg", key, pack_name)
    entity["system"] = {
        "description": {"value": description, "chat": ""},
        "source": {"book": pack_name},
        "identifier": _identifier(name),
        "levels": 1,
        "hitDice": "d8",
        "hitDiceUsed": 0,
        "advancement": [],
        "spellcasting": {
            "progression": progression,
            "ability": spell_ability,
        },
        "primaryAbility": {"value": []},
    }
    return entity


def convert_classes(pack_name: str, classes_data: dict, log) -> list[dict]:
    results = []
    for key, data in classes_data.items():
        try:
            entity = convert_class(str(key), data, pack_name, log)
            if entity:
                results.append(entity)
        except Exception as e:
            log("error", "classes", key, str(e))
    return results


def convert_subclass(key: str, data: dict, pack_name: str, log) -> dict | None:
    name = data.get("name")
    if not name:
        log("error", "subclasses", key, "Missing required field: :name")
        return None

    parent_class = str(data.get("class", "") or "").replace("-", " ").strip()

    traits = data.get("traits", []) or []
    first_desc = ""
    if traits and isinstance(traits[0], dict):
        first_desc = to_html(traits[0].get("description", "") or "")

    advancement = []
    for trait in traits:
        if not isinstance(trait, dict):
            continue
        level = int(trait.get("level", 1) or 1)
        tname = trait.get("name", "")
        if tname:
            advancement.append({
                "_id": make_id(),
                "type": "ItemGrant",
                "title": tname,
                "level": level,
                "configuration": {"items": []},
            })

    entity = item_skeleton(name, "subclass", "icons/svg/book.svg", key, pack_name)
    entity["system"] = {
        "description": {"value": first_desc, "chat": ""},
        "source": {"book": pack_name},
        "identifier": _identifier(name),
        "classIdentifier": _identifier(parent_class) if parent_class else str(data.get("class", "")),
        "advancement": advancement,
    }
    return entity


def convert_subclasses(pack_name: str, subclasses_data: dict, log) -> list[dict]:
    results = []
    for key, data in subclasses_data.items():
        try:
            entity = convert_subclass(str(key), data, pack_name, log)
            if entity:
                results.append(entity)
        except Exception as e:
            log("error", "subclasses", key, str(e))
    return results
