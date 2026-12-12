"""pySNAP and its packages are released together, so every place that states a version
states the same one: the root and package pyproject files, each package's documentation,
and the version snap_workflow records in a workflow directory."""

import re
import tomllib
from pathlib import Path

import snap_workflow

ROOT = Path(__file__).resolve().parents[1]
PACKAGES = ("snap_workflow", "snap_simulate", "snap_analyze")


def _project_version(pyproject):
    """Version declared in a pyproject.toml.

    pyproject (Path): the file to read.
    Returns:
        str: its [project] version.
    """
    with open(pyproject, "rb") as f:
        return tomllib.load(f)["project"]["version"]


def _docs_release(conf):
    """Release string set in a Sphinx conf.py, or None if it sets none.

    conf (Path): the conf.py to read.
    Returns:
        str or None: the value assigned to ``release``.
    """
    match = re.search(r"^release\s*=\s*['\"]([^'\"]+)['\"]", conf.read_text(), re.M)
    return match.group(1) if match else None


def test_every_stated_version_is_the_release_version():
    """Root, packages, docs and snap_workflow.__version__ all state one version."""
    release = _project_version(ROOT / "pyproject.toml")
    stated = {"snap_workflow.__version__": snap_workflow.__version__}
    for name in PACKAGES:
        pkg = ROOT / "packages" / name
        stated[f"{name}/pyproject.toml"] = _project_version(pkg / "pyproject.toml")
        docs = _docs_release(pkg / "docs" / "source" / "conf.py")
        if docs is not None:
            stated[f"{name}/docs conf.py"] = docs
    assert {k: v for k, v in stated.items() if v != release} == {}, f"release is {release}"


def _requires_python(pyproject):
    """requires-python declared in a pyproject.toml, or None.

    pyproject (Path): the file to read.
    Returns:
        str or None: its [project] requires-python.
    """
    with open(pyproject, "rb") as f:
        return tomllib.load(f)["project"].get("requires-python")


def test_every_package_requires_the_same_python():
    """The suite installs together, so root and packages state one Python floor."""
    floor = _requires_python(ROOT / "pyproject.toml")
    assert floor is not None and floor.startswith(">=")
    stated = {name: _requires_python(ROOT / "packages" / name / "pyproject.toml")
              for name in PACKAGES}
    assert {k: v for k, v in stated.items() if v != floor} == {}, f"root requires {floor}"


def test_ci_tests_the_oldest_supported_python():
    """The pip-install CI matrix includes the declared minimum Python version."""
    floor = _requires_python(ROOT / "pyproject.toml")[2:]
    ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text()
    matrix = re.search(r"python:\s*\[([^\]]*)\]", ci).group(1)
    versions = [v.strip().strip("'\"") for v in matrix.split(",")]
    assert min(versions, key=lambda v: tuple(map(int, v.split(".")))) == floor
