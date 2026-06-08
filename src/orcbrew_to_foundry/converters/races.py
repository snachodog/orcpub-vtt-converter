"""Race and subrace converter: orcbrew → Foundry dnd5e race item."""

from .base import STAT_MAP, SIZE_MAP, item_skeleton, make_id, to_html


def _ability_fixed(abilities: dict) -> dict:
    fixed = {"str": 0, "dex": 0, "con": 0, "int": 0, "wis": 0, "cha": 0}
    for k, v in (abilities or {}).items():
        abbr = STAT_MAP.get(str(k))
        if abbr:
            fixed[abbr] = int(v or 0)
    return fixed


def _build_race_system(data: dict, pack_name: str) -> dict:
    abilities = data.get("abilities", {}) or {}
    fixed = _ability_fixed(abilities)

    languages = data.get("languages", []) or []
    if isinstance(languages, dict):
        lang_list = [str(k) for k in languages.keys()]
    else:
        lang_list = [str(l) for l in languages]

    size_raw = str(data.get("size", "medium") or "medium").lower()
    size = SIZE_MAP.get(size_raw, "med")

    speed = int(data.get("speed", 30) or 30)

    advancement = [
        {
            "_id": make_id(),
            "type": "AbilityScoreImprovement",
            "configuration": {"fixed": fixed},
            "title": "Ability Score Increase",
            "level": 0,
        }
    ]
    if lang_list:
        advancement.append({
            "_id": make_id(),
            "type": "Trait",
            "title": "Languages",
            "configuration": {
                "mode": "default",
                "grants": lang_list,
            },
            "level": 0,
        })

    # Append traits to description
    description_parts = [to_html(data.get("help", "") or "")]
    for trait in (data.get("traits", []) or []):
        if isinstance(trait, dict):
            tname = trait.get("name", "")
            tdesc = trait.get("description", "")
            if tname:
                description_parts.append(f"<h3>{tname}</h3>")
            if tdesc:
                description_parts.append(to_html(tdesc))
    description_html = "".join(description_parts)

    return {
        "description": {"value": description_html, "chat": ""},
        "source": {"book": pack_name},
        "advancement": advancement,
        "movement": {
            "burrow": 0, "climb": 0, "fly": 0, "swim": 0,
            "walk": speed, "units": "ft", "hover": False,
        },
        "senses": {
            "darkvision": 0, "blindsight": 0, "tremorsense": 0,
            "truesight": 0, "units": "ft",
        },
        "type": {"value": "humanoid", "subtype": "", "swarm": "", "custom": ""},
        "traits": {"size": size},
    }


def convert_race(key: str, data: dict, pack_name: str, log) -> dict | None:
    name = data.get("name")
    if not name:
        log("error", "races", key, "Missing required field: :name")
        return None
    entity = item_skeleton(name, "race", "icons/svg/oak.svg", key, pack_name)
    entity["system"] = _build_race_system(data, pack_name)
    return entity


def convert_races(pack_name: str, races_data: dict, log) -> list[dict]:
    results = []
    for key, data in races_data.items():
        try:
            entity = convert_race(str(key), data, pack_name, log)
            if entity:
                results.append(entity)
        except Exception as e:
            log("error", "races", key, str(e))
    return results


def convert_subrace(key: str, data: dict, pack_name: str, log) -> dict | None:
    name = data.get("name")
    if not name:
        log("error", "subraces", key, "Missing required field: :name")
        return None
    display_name = f"{name} (Subrace)"
    entity = item_skeleton(display_name, "race", "icons/svg/oak.svg", key, pack_name)
    entity["system"] = _build_race_system(data, pack_name)
    entity["flags"]["orcbrew-import"]["isSubrace"] = True
    return entity


def convert_subraces(pack_name: str, subraces_data: dict, log) -> list[dict]:
    results = []
    for key, data in subraces_data.items():
        try:
            entity = convert_subrace(str(key), data, pack_name, log)
            if entity:
                results.append(entity)
        except Exception as e:
            log("error", "subraces", key, str(e))
    return results
