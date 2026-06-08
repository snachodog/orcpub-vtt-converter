"""Shared helpers for all converters."""

import random
import string
from typing import Any


STAT_MAP = {
    "orcpub.dnd.e5.character/str": "str",
    "orcpub.dnd.e5.character/dex": "dex",
    "orcpub.dnd.e5.character/con": "con",
    "orcpub.dnd.e5.character/int": "int",
    "orcpub.dnd.e5.character/wis": "wis",
    "orcpub.dnd.e5.character/cha": "cha",
}

SIZE_MAP = {
    "tiny": "tiny",
    "small": "sm",
    "medium": "med",
    "large": "lg",
    "huge": "huge",
    "gargantuan": "grg",
}

SCHOOL_MAP = {
    "abjuration": "abj",
    "conjuration": "con",
    "divination": "div",
    "enchantment": "enc",
    "evocation": "evo",
    "illusion": "ill",
    "necromancy": "nec",
    "transmutation": "trs",
    "universalis": "uni",
    "universal": "uni",
}

SKILL_MAP = {
    "acrobatics": "acr",
    "animal-handling": "ani",
    "arcana": "arc",
    "athletics": "ath",
    "deception": "dec",
    "history": "his",
    "insight": "ins",
    "intimidation": "itm",
    "investigation": "inv",
    "medicine": "med",
    "nature": "nat",
    "perception": "prc",
    "performance": "prf",
    "persuasion": "per",
    "religion": "rel",
    "sleight-of-hand": "slt",
    "stealth": "ste",
    "survival": "sur",
}

CR_TO_PROF = {
    **{cr: 2 for cr in [0, 0.125, 0.25, 0.5, 1, 2, 3, 4]},
    **{cr: 3 for cr in [5, 6, 7, 8]},
    **{cr: 4 for cr in [9, 10, 11, 12]},
    **{cr: 5 for cr in [13, 14, 15, 16]},
    **{cr: 6 for cr in [17, 18, 19, 20]},
    **{cr: 7 for cr in [21, 22, 23, 24]},
    **{cr: 8 for cr in [25, 26, 27, 28]},
    **{cr: 9 for cr in [29, 30]},
}

CR_TO_XP = {
    0: 10, 0.125: 25, 0.25: 50, 0.5: 100,
    1: 200, 2: 450, 3: 700, 4: 1100, 5: 1800,
    6: 2300, 7: 2900, 8: 3900, 9: 5000, 10: 5900,
    11: 7200, 12: 8400, 13: 10000, 14: 11500, 15: 13000,
    16: 15000, 17: 18000, 18: 20000, 19: 22000, 20: 25000,
    21: 33000, 22: 41000, 23: 50000, 24: 62000, 25: 75000,
    26: 90000, 27: 105000, 28: 120000, 29: 135000, 30: 155000,
}


def make_id() -> str:
    return "".join(random.choices(string.ascii_letters + string.digits, k=16))


def to_html(text: str) -> str:
    if not text:
        return ""
    paragraphs = [p.strip() for p in str(text).strip().split("\n\n") if p.strip()]
    return "".join(f"<p>{p.replace(chr(10), '<br>')}</p>" for p in paragraphs)


def item_skeleton(name: str, item_type: str, img: str, source_key: str, pack_name: str) -> dict:
    return {
        "_id": make_id(),
        "name": name,
        "type": item_type,
        "img": img,
        "system": {},
        "effects": [],
        "flags": {
            "orcbrew-import": {
                "sourceKey": source_key,
                "optionPack": pack_name,
            }
        },
        "folder": None,
        "sort": 0,
        "ownership": {"default": 0},
        "_stats": {"systemId": "dnd5e", "systemVersion": "3.0.0"},
    }


def actor_skeleton(name: str, img: str, source_key: str, pack_name: str) -> dict:
    return {
        "_id": make_id(),
        "name": name,
        "type": "npc",
        "img": img,
        "system": {},
        "items": [],
        "effects": [],
        "flags": {
            "orcbrew-import": {
                "sourceKey": source_key,
                "optionPack": pack_name,
            }
        },
        "folder": None,
        "sort": 0,
        "ownership": {"default": 0},
        "_stats": {"systemId": "dnd5e", "systemVersion": "3.0.0"},
    }


def get_cr_prof(cr: float) -> int:
    # Find the closest CR key
    for threshold in [0, 0.125, 0.25, 0.5, 1, 4, 8, 12, 16, 20, 24, 28, 30]:
        if cr <= threshold:
            return CR_TO_PROF.get(threshold, 2)
    return 9


def get_xp(cr: float) -> int:
    # Round to nearest table key
    for key in sorted(CR_TO_XP.keys()):
        if abs(cr - key) < 0.01:
            return CR_TO_XP[key]
    return 0


def stat_abbr(keyword: str) -> str | None:
    return STAT_MAP.get(keyword)
