"""Parsing helpers for structured agent responses."""

from __future__ import annotations

import json
import re


def extract_json(text: str):
    """Pull the last valid JSON array/object out of an agent reply."""
    if not text:
        return None
    blocks = re.findall(r"```(?:json\s*|\s*)(.*?)```", text, re.S)
    for block in reversed(blocks):
        try:
            value = json.loads(block.strip())
        except json.JSONDecodeError:
            continue
        if isinstance(value, (dict, list)):
            return value
    decoder = json.JSONDecoder()
    last = None
    index = 0
    length = len(text)
    while index < length:
        if text[index] not in "[{":
            index += 1
            continue
        try:
            value, end = decoder.raw_decode(text, index)
        except (ValueError, RecursionError):
            close = "}" if text[index] == "{" else "]"
            found = text.find(close, index + 1)
            if found == -1:
                break
            index = found + 1
            continue
        if isinstance(value, (dict, list)):
            last = value
        index = end
    return last


def parse_json_stream(text: str) -> dict | None:
    """Return terminal metadata from a Codex/Cursor JSON or JSONL stream."""
    stripped = text.strip()
    if not stripped:
        return None
    try:
        value = json.loads(stripped)
        return value if isinstance(value, dict) else None
    except json.JSONDecodeError:
        pass
    events = []
    for line in stripped.splitlines():
        try:
            value = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(value, dict):
            events.append(value)
    return events[-1] if events else None
