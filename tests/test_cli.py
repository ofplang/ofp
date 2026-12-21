"""Behavioral tests for the umbrella dispatcher.

These exercise only `ofp`-level routing; each subcommand's behavior is covered in
its own sibling repository. `validate` is used as the dispatch probe because it
is the lightest sibling (PyYAML only, no ortools/numpy).
"""

from __future__ import annotations

import importlib.util

import pytest

from ofplang.ofp.cli import main


def test_no_args_is_usage_error(capsys: pytest.CaptureFixture[str]) -> None:
    assert main([]) == 2
    assert "usage: ofp" in capsys.readouterr().err


def test_help_goes_to_stdout_and_succeeds(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--help"]) == 0
    out = capsys.readouterr().out
    assert "usage: ofp" in out
    for command in ("validate", "provenance", "schedule", "run", "export"):
        assert command in out


def test_version(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--version"]) == 0
    assert capsys.readouterr().out.startswith("ofp ")


def test_unknown_command_is_usage_error(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["frobnicate"]) == 2
    assert "unknown command" in capsys.readouterr().err


def test_unrecognized_option_is_usage_error(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--nope"]) == 2
    assert "unrecognized option" in capsys.readouterr().err


def test_dispatches_to_subcommand() -> None:
    # A missing path is the validator's own usage error (exit 2), returned as a
    # plain int; proves routing reaches the sibling and its exit code passes
    # through unchanged. (`validate --help` would instead raise SystemExit from
    # argparse, which is correct at runtime but awkward to assert on here.)
    assert main(["validate", "no-such-file.yaml"]) == 2


def test_dispatches_to_provenance() -> None:
    # `provenance` lives in the same distribution as `validate`, but in a module
    # of its own that arrived in ofplang-validate 0.6 -- which is why this
    # package floors validate there (at 0.6.1, where the two answer a missing
    # path alike). That agreement is what this asserts: the same probe as above,
    # the same exit 2.
    argv = ["provenance", "content", "no-such-file.yaml", "--from", "inputs.a", "--to", "outputs.b"]
    assert main(argv) == 2


def test_dispatches_to_export(capsys: pytest.CaptureFixture[str]) -> None:
    # ofplang-export is an optional extra. Installed, `ofp export view` reaches
    # its own CLI (a missing file is its input error, exit 2); not installed,
    # `ofp` says so and names the extra. Either way the exit code is 2.
    code = main(["export", "view", "no-such-file.yaml"])
    err = capsys.readouterr().err
    assert code == 2
    if importlib.util.find_spec("ofplang.export") is not None:
        assert "ofp-export: no-such-file.yaml: no such file" in err
    else:
        assert 'pip install "ofplang[export]"' in err
