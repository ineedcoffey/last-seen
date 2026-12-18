"""Shared test helpers."""

from __future__ import annotations

import textwrap
from pathlib import Path

from last_seen.core.mapfile import Level, load_level, parse_level

MAPS = Path(__file__).parent / "maps"


def level_from(text: str) -> Level:
    """Parse a level written inline in a test (indentation is removed)."""
    return parse_level(textwrap.dedent(text).strip("\n"), name="test")


def test_map(name: str) -> Level:
    """Load a map from tests/maps/."""
    return load_level(MAPS / name)


test_map.__test__ = False  # not a test, despite the name
