"""Tests for the `aumrie prompt` subcommand."""

from __future__ import annotations

import json

import pytest

from aumrie.cli import main
from aumrie.inventory.schema import snapshot_json_schema
from aumrie.inventory.snapshot import SYSTEM, build_prompt


@pytest.mark.parametrize("mode", ["auto", "storage", "dish"])
def test_prompt_text_output_matches_build_prompt(mode: str, capsys) -> None:
    rc = main(["prompt", "--mode", mode])
    assert rc == 0
    out = capsys.readouterr().out
    assert "# System prompt" in out
    assert SYSTEM in out
    assert "# User prompt" in out
    assert build_prompt(mode, currency="GBP", grounding=True) in out


@pytest.mark.parametrize("mode", ["auto", "storage", "dish"])
def test_prompt_json_output_includes_system_user_and_schema(mode: str, capsys) -> None:
    rc = main(
        [
            "prompt",
            "--mode",
            mode,
            "--currency",
            "EUR",
            "--no-grounding",
            "--note",
            "check door shelf",
            "--json",
        ]
    )
    assert rc == 0
    data = json.loads(capsys.readouterr().out)
    assert data["mode"] == mode
    assert data["system"] == SYSTEM
    assert data["user"] == build_prompt(
        mode,
        currency="EUR",
        grounding=False,
        note="check door shelf",
    )
    assert data["schema"] == snapshot_json_schema(mode, grounding=False)
