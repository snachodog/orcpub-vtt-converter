"""Background converter: orcbrew → Foundry dnd5e background item."""

from .base import SKILL_MAP, item_skeleton, make_id, to_html


def convert_background(key: str, data: dict, pack_name: str, log) -> dict | None:
    name = data.get("name")
    if not name:
        log("error", "backgrounds", key, "Missing required field: :name")
        return None

    # Build description: help text + traits as HTML blocks
    parts = [to_html(data.get("help", "") or "")]
    for trait in (data.get("traits", []) or []):
        if isinstance(trait, dict):
            tname = trait.get("name", "")
            tdesc = trait.get("description", "")
            if tname:
                parts.append(f"<h3>{tname}</h3>")
            if tdesc:
                parts.append(to_html(tdesc))
    description_html = "".join(parts)

    # Skill proficiency advancement
    profs = data.get("profs", {}) or {}
    skill_profs = profs.get("skill", {}) or {}
    skill_grants = []
    for skill_key, val in skill_profs.items():
        if val:
            foundry_id = SKILL_MAP.get(str(skill_key))
            if foundry_id:
                skill_grants.append(f"skills:{foundry_id}")
            else:
                log("warning", "backgrounds", key, f"Unknown skill: {skill_key!r}")

    advancement = []
    if skill_grants:
        advancement.append({
            "_id": make_id(),
            "type": "Trait",
            "title": "Skill Proficiencies",
            "configuration": {
                "mode": "default",
                "grants": skill_grants,
            },
            "level": 0,
        })

    entity = item_skeleton(name, "background", "icons/svg/book.svg", key, pack_name)
    entity["system"] = {
        "description": {"value": description_html, "chat": ""},
        "source": {"book": pack_name},
        "startingEquipment": [],
        "advancement": advancement,
    }
    return entity


def convert_backgrounds(pack_name: str, bgs_data: dict, log) -> list[dict]:
    results = []
    for key, data in bgs_data.items():
        try:
            entity = convert_background(str(key), data, pack_name, log)
            if entity:
                results.append(entity)
        except Exception as e:
            log("error", "backgrounds", key, str(e))
    return results
