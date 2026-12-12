"""The bundled examples must report failures truthfully: a missing dependency is named
and the process exits non-zero, so neither a reader nor a script mistakes a failed run
for a finished one."""

import importlib.util
import os
import subprocess
import sys

import pytest

EXAMPLE = os.path.join(os.path.dirname(__file__), "..", "examples", "example_polypatch.py")


def _run_example_blocking(module, cwd):
    """Run the polypatch example in a fresh interpreter with one module unimportable.

    module (str): dotted name to block through sys.modules.
    cwd (str): working directory, where the example writes its files.
    Returns:
        subprocess.CompletedProcess: the finished run, with text stdout and stderr.
    """
    code = (
        f"import runpy, sys; sys.modules[{module!r}] = None; "
        f"runpy.run_path({os.path.abspath(EXAMPLE)!r}, run_name='__main__')"
    )
    return subprocess.run([sys.executable, "-c", code], cwd=cwd,
                          capture_output=True, text=True, timeout=600)


def test_polypatch_without_hoomd_says_so_and_fails(tmp_path):
    """Without HOOMD-blue the example generates the system, says the simulation needs
    HOOMD-blue, and exits non-zero because the simulation did not run."""
    result = _run_example_blocking("hoomd", tmp_path)
    assert result.returncode != 0
    assert "HOOMD-blue" in result.stdout + result.stderr


@pytest.mark.skipif(importlib.util.find_spec("hoomd") is None, reason="needs HOOMD-blue")
def test_polypatch_without_dybond_reports_dybond(tmp_path):
    """With HOOMD-blue present but its DyBond plugin missing, the error names the plugin
    instead of claiming HOOMD-blue is not installed."""
    result = _run_example_blocking("hoomd.dybond", tmp_path)
    assert result.returncode != 0
    assert "dybond" in result.stderr
    assert "not installed in the current environment" not in result.stdout
