"""Tests for the EDN parser."""

import pytest
from orcbrew_to_foundry.parser.edn import parse, ParseError


def test_simple_keyword_map():
    result = parse('{:name "Fireball" :level 3}')
    assert result == {"name": "Fireball", "level": 3}


def test_nested_maps():
    result = parse('{:outer {:inner "value"}}')
    assert result == {"outer": {"inner": "value"}}


def test_vector():
    result = parse('["a" "b" "c"]')
    assert result == ["a", "b", "c"]


def test_set():
    result = parse('#{"a" "b"}')
    assert isinstance(result, list)
    assert set(result) == {"a", "b"}


def test_namespaced_keyword():
    result = parse('{:orcpub.dnd.e5.character/str 2}')
    assert result == {"orcpub.dnd.e5.character/str": 2}


def test_boolean_and_nil():
    result = parse('{:a true :b false :c nil}')
    assert result == {"a": True, "b": False, "c": None}


def test_bom_stripping():
    result = parse('﻿{:name "Test"}')
    assert result == {"name": "Test"}


def test_comment_skipping():
    result = parse('; this is a comment\n{:name "Test" ; inline comment\n:level 1}')
    assert result == {"name": "Test", "level": 1}


def test_commas_as_whitespace():
    result = parse('{:a 1, :b 2, :c 3}')
    assert result == {"a": 1, "b": 2, "c": 3}


def test_string_key_map():
    result = parse('{"Pack Name" {:orcpub.dnd.e5/spells {}}}')
    assert "Pack Name" in result


def test_ratio():
    result = parse('{:challenge 1/4}')
    assert abs(result["challenge"] - 0.25) < 0.001


def test_float():
    result = parse('{:value 3.14}')
    assert abs(result["value"] - 3.14) < 0.001


def test_negative_number():
    result = parse('{:modifier -3}')
    assert result["modifier"] == -3


def test_keyword_value():
    result = parse('{:size :medium}')
    assert result["size"] == "medium"
