"""Recursive descent EDN parser for .orcbrew files."""

import re


class ParseError(Exception):
    def __init__(self, msg, pos, text):
        context_start = max(0, pos - 40)
        context_end = min(len(text), pos + 40)
        snippet = repr(text[context_start:context_end])
        super().__init__(f"{msg} at offset {pos}: ...{snippet}...")
        self.pos = pos


class Parser:
    def __init__(self, text: str):
        # Strip BOM
        self.text = text.lstrip("﻿")
        self.pos = 0
        self.length = len(self.text)

    def peek(self) -> str | None:
        return self.text[self.pos] if self.pos < self.length else None

    def advance(self) -> str:
        ch = self.text[self.pos]
        self.pos += 1
        return ch

    def expect(self, ch: str):
        if self.pos >= self.length or self.text[self.pos] != ch:
            got = repr(self.text[self.pos]) if self.pos < self.length else "EOF"
            raise ParseError(f"Expected {ch!r}, got {got}", self.pos, self.text)
        self.pos += 1

    def skip_whitespace_and_comments(self):
        while self.pos < self.length:
            ch = self.text[self.pos]
            if ch in " \t\r\n,":
                self.pos += 1
            elif ch == ";":
                while self.pos < self.length and self.text[self.pos] != "\n":
                    self.pos += 1
            else:
                break

    def parse_value(self):
        self.skip_whitespace_and_comments()
        if self.pos >= self.length:
            raise ParseError("Unexpected EOF", self.pos, self.text)

        ch = self.text[self.pos]

        if ch == "{":
            return self.parse_map()
        if ch == "[":
            return self.parse_vector()
        if ch == "#" and self.pos + 1 < self.length and self.text[self.pos + 1] == "{":
            return self.parse_set()
        if ch == '"':
            return self.parse_string()
        if ch == ":":
            return self.parse_keyword()
        if ch == "-" or ch.isdigit():
            return self.parse_number()
        # Symbols: true, false, nil, or bare keywords used as values
        return self.parse_symbol()

    def parse_map(self) -> dict:
        self.expect("{")
        result = {}
        while True:
            self.skip_whitespace_and_comments()
            if self.pos >= self.length:
                raise ParseError("Unterminated map", self.pos, self.text)
            if self.text[self.pos] == "}":
                self.pos += 1
                break
            key = self.parse_value()
            self.skip_whitespace_and_comments()
            val = self.parse_value()
            result[key] = val
        return result

    def parse_vector(self) -> list:
        self.expect("[")
        result = []
        while True:
            self.skip_whitespace_and_comments()
            if self.pos >= self.length:
                raise ParseError("Unterminated vector", self.pos, self.text)
            if self.text[self.pos] == "]":
                self.pos += 1
                break
            result.append(self.parse_value())
        return result

    def parse_set(self) -> list:
        self.expect("#")
        self.expect("{")
        result = []
        while True:
            self.skip_whitespace_and_comments()
            if self.pos >= self.length:
                raise ParseError("Unterminated set", self.pos, self.text)
            if self.text[self.pos] == "}":
                self.pos += 1
                break
            result.append(self.parse_value())
        return result

    def parse_string(self) -> str:
        self.expect('"')
        buf = []
        while self.pos < self.length:
            ch = self.text[self.pos]
            if ch == '"':
                self.pos += 1
                return "".join(buf)
            if ch == "\\":
                self.pos += 1
                if self.pos >= self.length:
                    raise ParseError("Unterminated escape", self.pos, self.text)
                esc = self.text[self.pos]
                self.pos += 1
                buf.append({
                    "n": "\n", "t": "\t", "r": "\r",
                    '"': '"', "\\": "\\", "/": "/"
                }.get(esc, esc))
            else:
                buf.append(ch)
                self.pos += 1
        raise ParseError("Unterminated string", self.pos, self.text)

    def parse_keyword(self) -> str:
        # Consume leading ':'
        self.pos += 1
        start = self.pos
        while self.pos < self.length and self.text[self.pos] not in " \t\r\n,{}[]()\";\\":
            self.pos += 1
        return self.text[start:self.pos]

    def parse_number(self):
        start = self.pos
        if self.text[self.pos] == "-":
            self.pos += 1
        while self.pos < self.length and (self.text[self.pos].isdigit()):
            self.pos += 1
        if self.pos < self.length and self.text[self.pos] == ".":
            self.pos += 1
            while self.pos < self.length and self.text[self.pos].isdigit():
                self.pos += 1
            return float(self.text[start:self.pos])
        # check for ratio like 1/2
        if self.pos < self.length and self.text[self.pos] == "/":
            # could be ratio
            ratio_start = self.pos
            self.pos += 1
            den_start = self.pos
            while self.pos < self.length and self.text[self.pos].isdigit():
                self.pos += 1
            if self.pos > den_start:
                num = int(self.text[start:ratio_start])
                den = int(self.text[den_start:self.pos])
                return num / den
            # not a ratio — backtrack
            self.pos = ratio_start
        return int(self.text[start:self.pos])

    def parse_symbol(self) -> bool | None | str:
        start = self.pos
        while self.pos < self.length and self.text[self.pos] not in " \t\r\n,{}[]()\";\\":
            self.pos += 1
        token = self.text[start:self.pos]
        if token == "true":
            return True
        if token == "false":
            return False
        if token == "nil":
            return None
        # bare symbol — return as string (handles things like unquoted values)
        return token


def parse(text: str):
    """Parse an EDN string and return the Python object tree."""
    parser = Parser(text)
    result = parser.parse_value()
    parser.skip_whitespace_and_comments()
    return result


def parse_file(path: str):
    """Read and parse an EDN file."""
    with open(path, encoding="utf-8-sig") as f:
        text = f.read()
    return parse(text)
