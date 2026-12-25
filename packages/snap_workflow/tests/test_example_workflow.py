"""The bundled example runs as distributed: every point of every stage completes, and the
stages that reduce over upstream variables receive every upstream result they reduce over."""

import json
import os
import shutil
import subprocess
import sys

EXAMPLE = os.path.join(os.path.dirname(__file__), "..", "examples", "setup_example.py")
STAGES = ["domain_discretizer", "navier_stokes_solver", "vortex_detector", "render_engine"]


def _workflow(args, cwd):
    """Run the workflow command line in a fresh interpreter.

    args (list of str): arguments after ``workflow``.
    cwd (str): directory to run in.
    Returns:
        subprocess.CompletedProcess: the finished run, with text output.
    """
    code = "import sys; from snap_workflow.cli import main; sys.exit(main())"
    return subprocess.run([sys.executable, "-c", code] + args, cwd=cwd, capture_output=True,
                          text=True, timeout=600)


def _result(root, stage, spoint):
    """result.json written by one spoint of the example.

    root (str): example workflow root. stage (str): stage name. spoint (str): spoint
    directory name.
    Returns:
        dict: the stage script's record.
    """
    with open(os.path.join(root, stage, "spoints", spoint, "result.json")) as f:
        return json.load(f)


def test_example_runs_to_completion_with_reductions(tmp_path):
    """All 18 points complete; vortex_detector Re=10 sees both solver runs at Re=10."""
    shutil.copy(EXAMPLE, tmp_path)
    setup = subprocess.run([sys.executable, "setup_example.py"], cwd=tmp_path,
                           capture_output=True, text=True, timeout=300)
    assert setup.returncode == 0, setup.stderr
    root = str(tmp_path / "example_A")
    for stage in STAGES:
        run = _workflow(["spoint", "submit", "-s", stage], root)
        assert run.returncode == 0, run.stderr

    statuses = []
    for stage in STAGES:
        for spoint in os.listdir(os.path.join(root, stage, "spoints")):
            with open(os.path.join(root, stage, "spoints", spoint, ".spoint_info", "status")) as f:
                statuses.append(f.read().strip())
    assert len(statuses) == 18 and set(statuses) == {"complete"}

    vortex = _result(root, "vortex_detector", "reynolds_number_10.0")
    assert vortex["inputs"] == [
        "navier_stokes_solver/mesh_size_128_time_step_0.01",
        "navier_stokes_solver/mesh_size_64_time_step_0.01",
    ]
    solver = _result(root, "navier_stokes_solver",
                     "mesh_size_64_reynolds_number_10.0_time_step_0.01")
    assert solver["inputs"] == ["domain_discretizer"]
