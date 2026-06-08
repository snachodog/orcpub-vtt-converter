"""Tests for entity converters."""

import re
import pytest
from orcbrew_to_foundry.parser.edn import parse_file
from orcbrew_to_foundry.converters.spells import convert_spell
from orcbrew_to_foundry.converters.races import convert_race, convert_subrace
from orcbrew_to_foundry.converters.backgrounds import convert_background
from orcbrew_to_foundry.converters.feats import convert_feat, convert_invocation
from orcbrew_to_foundry.converters.monsters import convert_monster
from orcbrew_to_foundry.converters.classes import convert_class, convert_subclass

import pathlib

FIXTURE = pathlib.Path(__file__).parent / "fixtures" / "sample.orcbrew"
PACK = "Test Pack"

_errors = []
_warnings = []

def log(level, type_name, key, message):
    if level == "error":
        _errors.append((type_name, key, message))
    else:
        _warnings.append((type_name, key, message))

def setup_function():
    _errors.clear()
    _warnings.clear()

ID_RE = re.compile(r"^[A-Za-z0-9]{16}$")


def _load_fixture():
    data = parse_file(str(FIXTURE))
    return data[PACK]


# --- Spell ---

def test_spell_valid():
    pack = _load_fixture()
    data = pack["orcpub.dnd.e5/spells"]["fireball"]
    result = convert_spell("fireball", data, PACK, log)
    assert result is not None
    assert result["name"] == "Fireball"
    assert result["type"] == "spell"
    assert ID_RE.match(result["_id"])
    assert result["system"]["level"] == 3
    assert result["system"]["school"] == "evo"
    assert result["system"]["components"]["vocal"] is True
    assert result["system"]["components"]["concentration"] is False
    assert result["system"]["range"]["value"] == 150
    assert result["system"]["range"]["units"] == "ft"


def test_spell_missing_name():
    result = convert_spell("key", {}, PACK, log)
    assert result is None
    assert any("name" in e[2].lower() for e in _errors)


def test_spell_school_mapping():
    result = convert_spell("s", {"name": "X", "school": "necromancy"}, PACK, log)
    assert result["system"]["school"] == "nec"


def test_spell_concentration():
    result = convert_spell("s", {"name": "X", "duration": "Concentration, up to 1 minute"}, PACK, log)
    assert result["system"]["components"]["concentration"] is True
    assert result["system"]["duration"]["units"] == "minute"


def test_spell_bonus_action():
    result = convert_spell("s", {"name": "X", "casting-time": "1 bonus action"}, PACK, log)
    assert result["system"]["activation"]["type"] == "bonus"


def test_spell_touch_range():
    result = convert_spell("s", {"name": "X", "range": "Touch"}, PACK, log)
    assert result["system"]["range"]["units"] == "touch"
    assert result["system"]["range"]["value"] is None


# --- Race ---

def test_race_valid():
    pack = _load_fixture()
    data = pack["orcpub.dnd.e5/races"]["half-elf"]
    result = convert_race("half-elf", data, PACK, log)
    assert result is not None
    assert result["name"] == "Half-Elf"
    assert result["type"] == "race"
    assert ID_RE.match(result["_id"])
    assert result["system"]["movement"]["walk"] == 30
    assert result["system"]["traits"]["size"] == "med"
    adv = result["system"]["advancement"]
    asi = next(a for a in adv if a["type"] == "AbilityScoreImprovement")
    assert asi["configuration"]["fixed"]["cha"] == 2


def test_race_missing_name():
    result = convert_race("key", {}, PACK, log)
    assert result is None


def test_race_size_mapping():
    result = convert_race("r", {"name": "X", "size": "small", "speed": 25}, PACK, log)
    assert result["system"]["traits"]["size"] == "sm"


# --- Subrace ---

def test_subrace_flag():
    pack = _load_fixture()
    data = pack["orcpub.dnd.e5/subraces"]["high-elf"]
    result = convert_subrace("high-elf", data, PACK, log)
    assert result["flags"]["orcbrew-import"]["isSubrace"] is True
    assert "(Subrace)" in result["name"]


# --- Background ---

def test_background_valid():
    pack = _load_fixture()
    data = pack["orcpub.dnd.e5/backgrounds"]["acolyte"]
    result = convert_background("acolyte", data, PACK, log)
    assert result is not None
    assert result["type"] == "background"
    grants = result["system"]["advancement"][0]["configuration"]["grants"]
    assert "skills:ins" in grants
    assert "skills:rel" in grants


def test_background_missing_name():
    result = convert_background("key", {}, PACK, log)
    assert result is None


# --- Feat ---

def test_feat_valid():
    pack = _load_fixture()
    data = pack["orcpub.dnd.e5/feats"]["alert"]
    result = convert_feat("alert", data, PACK, log)
    assert result is not None
    assert result["type"] == "feat"
    assert ID_RE.match(result["_id"])


def test_feat_missing_name():
    result = convert_feat("key", {}, PACK, log)
    assert result is None


# --- Invocation ---

def test_invocation_suffix():
    pack = _load_fixture()
    data = pack["orcpub.dnd.e5/invocations"]["agonizing-blast"]
    result = convert_invocation("agonizing-blast", data, PACK, log)
    assert "(Eldritch Invocation)" in result["name"]
    assert result["system"]["type"]["value"] == "class"


# --- Monster ---

def test_monster_valid():
    pack = _load_fixture()
    data = pack["orcpub.dnd.e5/monsters"]["goblin"]
    result = convert_monster("goblin", data, PACK, log)
    assert result is not None
    assert result["type"] == "npc"
    assert ID_RE.match(result["_id"])
    assert result["system"]["abilities"]["str"]["value"] == 8
    assert result["system"]["details"]["cr"] == 0.25
    assert result["system"]["details"]["xp"]["value"] == 50


def test_monster_missing_name():
    result = convert_monster("key", {}, PACK, log)
    assert result is None


def test_monster_hp_formula():
    result = convert_monster("m", {"name": "X", "hit-points": {"die-count": 2, "die": 6, "modifier": 2}}, PACK, log)
    assert result["system"]["attributes"]["hp"]["formula"] == "2d6+2"


# --- Class ---

def test_class_valid():
    pack = _load_fixture()
    data = pack["orcpub.dnd.e5/classes"]["wizard"]
    result = convert_class("wizard", data, PACK, log)
    assert result is not None
    assert result["type"] == "class"
    assert result["system"]["spellcasting"]["progression"] == "full"
    assert result["system"]["spellcasting"]["ability"] == "int"


def test_class_missing_name():
    result = convert_class("key", {}, PACK, log)
    assert result is None


# --- Subclass ---

def test_subclass_valid():
    pack = _load_fixture()
    data = pack["orcpub.dnd.e5/subclasses"]["evocation-wizard"]
    result = convert_subclass("evocation-wizard", data, PACK, log)
    assert result is not None
    assert result["type"] == "subclass"
    assert result["system"]["classIdentifier"] == "wizard"
    assert len(result["system"]["advancement"]) == 1
