"""Evaluation-set manifests (docs/eval-protocol.md). The fixtures are made-up examples."""

import copy
import json

import pytest
from pydantic import ValidationError

from aumrie.cli import main
from aumrie.interaction.manifest import Manifest, check_manifests, load_manifest, split_overlaps


@pytest.fixture
def dev(fixtures):
    return json.loads((fixtures / "evalset" / "example.dev.json").read_text())


@pytest.fixture
def sealed(fixtures):
    return json.loads((fixtures / "evalset" / "example.sealed.json").read_text())


def test_examples_are_valid_and_disjoint(fixtures):
    d = load_manifest(fixtures / "evalset" / "example.dev.json")
    s = load_manifest(fixtures / "evalset" / "example.sealed.json")
    assert d.split == "dev" and len(d.sessions[0].events) == 2
    assert s.split == "sealed" and not s.sessions[0].has_labels
    assert split_overlaps(d, s) == []


def _bad(data, match):
    with pytest.raises(ValidationError, match=match):
        Manifest.model_validate(data)


def test_sealed_manifest_must_not_carry_labels(sealed):
    sealed["sessions"][0]["events"] = []
    _bad(sealed, "must not carry labels")


def test_sealed_needs_two_labellers_and_sealed_licence(sealed):
    s = copy.deepcopy(sealed)
    s["sessions"][0]["labelled_by"] = ["l03"]
    _bad(s, "two labellers")
    s = copy.deepcopy(sealed)
    s["sessions"][0]["licence"] = "CC-BY-4.0"
    _bad(s, "not allowed in sealed")


def test_dev_rules(dev):
    d = copy.deepcopy(dev)
    d["sessions"][1]["sha256"] = d["sessions"][0]["sha256"]
    _bad(d, "duplicate sha256")
    d = copy.deepcopy(dev)
    d["sessions"][1]["events"] = copy.deepcopy(dev["sessions"][0]["events"])
    _bad(d, "control session has no take/put events")
    d = copy.deepcopy(dev)
    d["sessions"][0]["events"][0]["end_s"] = 99
    _bad(d, "after the session ends")
    d = copy.deepcopy(dev)
    d["sessions"][0]["events"][0]["action"] = "none"
    _bad(d, "action")
    d = copy.deepcopy(dev)
    del d["sessions"][0]["events"]
    _bad(d, "needs `events`")
    d = copy.deepcopy(dev)
    d["sessions"][0]["sha256"] = "abc"
    _bad(d, "sha256")
    d = copy.deepcopy(dev)
    d["sessions"][0]["location"] = "https://github.com/x/y/raw/main/clip.mp4"
    _bad(d, "never go in git")


def test_cross_split_leaks_and_cli(tmp_path, dev, sealed, capsys):
    sealed["sessions"][0]["household"] = "hh01"
    sealed["sessions"][0]["participants"] = ["p01"]
    (tmp_path / "dev.json").write_text(json.dumps(dev))
    (tmp_path / "sealed.json").write_text(json.dumps(sealed))
    problems = check_manifests([tmp_path / "dev.json", tmp_path / "sealed.json"])
    assert "household hh01 is in both splits" in problems
    assert "participant p01 is in both splits" in problems
    assert main(["manifest-check", str(tmp_path / "dev.json"), str(tmp_path / "sealed.json")]) == 1
    assert "household hh01" in capsys.readouterr().err
    assert main(["manifest-check", str(tmp_path / "dev.json")]) == 0
    assert "OK: 1 manifest" in capsys.readouterr().out
