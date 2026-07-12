#!/usr/bin/env python
"""
PROMPT STORE — editable overrides for the pipeline's prompts.

The prompts that steer generation (the writer CAGE rules, the photo GUARD, each photo
prompt) live as defaults IN CODE. This store lets the Pipeline UI override any of them
without touching Python: an override is saved to prompts/overrides.json keyed by a prompt id,
and the scripts call get(id, default) -> the override if present, else the in-code default.

Fail-safe by design: a missing or malformed overrides file just returns the default, so the
factory never breaks because someone was editing a prompt. Reset (delete the override) always
returns to the code default, which is the source of truth.
"""
import json, os

_DIR = os.path.dirname(os.path.abspath(__file__))          # repo root (this file lives there)
PATH = os.path.join(_DIR, "prompts", "overrides.json")


def load():
    try:
        with open(PATH, encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def get(key, default):
    """Override for `key` if it is a non-empty string, else the code default."""
    v = load().get(key)
    return v if isinstance(v, str) and v.strip() else default


def set_(key, value):
    d = load()
    d[key] = value
    os.makedirs(os.path.dirname(PATH), exist_ok=True)
    with open(PATH, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)


def reset(key):
    d = load()
    if key in d:
        d.pop(key)
        with open(PATH, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, indent=2)
    return True
