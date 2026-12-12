"""A stage without its own interpreter follows the project's, including changes made after
the stage was created; a stage that sets one keeps it, and changing the project default
names the stages that keep their own."""

import json
import os
import subprocess
from unittest.mock import patch

from snap_workflow.cli.python import main_python
from snap_workflow.core.domain.stages import add_stage
from snap_workflow.core.workflow import initialize
from snap_workflow.dispatcher.slurm import SlurmDispatcher
from snap_workflow.utils import path


def _stage_python(stage):
    """python_path recorded in a stage's env.json.

    stage (str): stage name.
    Returns:
        str: the recorded value, "" meaning the stage inherits.
    """
    with open(os.path.join(stage, "env.json")) as f:
        return json.load(f)["python_path"]


def test_project_interpreter_set_after_a_stage_applies_to_it(sandbox, env_dir):
    """A new stage records no interpreter, so a later project setting reaches it."""
    initialize(env_dir)
    add_stage("stage1", sbatch_details=None, stage_variables=[], stage_dependencies=[])
    assert _stage_python("stage1") == ""
    main_python("workflow python", ["set", "/opt/new/bin/python"])
    assert path.load_python_path(stage="stage1") == "/opt/new/bin/python"


def test_stage_interpreter_survives_a_project_change_and_is_named(sandbox, env_dir, capsys):
    """An explicit stage interpreter wins, and the project change says which stages keep theirs."""
    initialize(env_dir)
    add_stage("stage1", sbatch_details=None, stage_variables=[], stage_dependencies=[])
    add_stage("stage2", sbatch_details=None, stage_variables=[], stage_dependencies=[])
    main_python("workflow python", ["set", "/opt/stage/bin/python", "-s", "stage1"])
    capsys.readouterr()
    main_python("workflow python", ["set", "/opt/new/bin/python"])
    out = capsys.readouterr().out
    assert path.load_python_path(stage="stage1") == "/opt/stage/bin/python"
    assert path.load_python_path(stage="stage2") == "/opt/new/bin/python"
    assert "stage1" in out and "stage2" not in out


def test_slurm_job_runs_the_inherited_interpreter(sandbox, env_dir):
    """The batch script starts the runner with the project interpreter, not bare python3."""
    initialize(env_dir)
    add_stage("stage1", sbatch_details=None, stage_variables=["x"], stage_dependencies=[])
    main_python("workflow python", ["set", "/opt/new/bin/python"])
    spoint_dir = os.path.join("stage1", "spoints", "x_5")
    os.makedirs(spoint_dir, exist_ok=True)
    d = SlurmDispatcher(server_url="http://localhost:8000", token="token", max_queued_jobs=10)
    task = {"sweep": "sweep1", "stage": "stage1", "spoint_dict": {"x": 5},
            "spoint_path": spoint_dir}
    done = subprocess.CompletedProcess(args=["sbatch"], returncode=0,
                                       stdout="Submitted batch job 1\n")
    with patch("subprocess.run", return_value=done) as run, \
         patch.object(d, "send_request", return_value={"status": "ok"}):
        d.dispatch_task(task)
    with open(run.call_args[0][0][-1]) as f:
        assert "exec /opt/new/bin/python -m snap_workflow.dispatcher.runner" in f.read()


def test_remote_slurm_job_does_not_carry_a_local_interpreter(sandbox, env_dir):
    """A job written here for another host runs the remote python3, not a local path."""
    initialize(env_dir)
    add_stage("stage1", sbatch_details=None, stage_variables=["x"], stage_dependencies=[])
    main_python("workflow python", ["set", "/local/only/bin/python"])
    d = SlurmDispatcher(server_url="http://localhost:8000", token="token", max_queued_jobs=10,
                        host="cluster", remote_path="~/project")
    task = {"sweep": "sweep1", "stage": "stage1", "spoint_dict": {"x": 5},
            "spoint_path": os.path.join("stage1", "spoints", "x_5")}
    script = d._build_sbatch_script(task, {"python_path": ""})
    assert "/local/only/bin/python" not in script
    assert "exec python3 -m snap_workflow.dispatcher.runner" in script
    explicit = d._build_sbatch_script(task, {"python_path": "/remote/env/bin/python"})
    assert "exec /remote/env/bin/python -m snap_workflow.dispatcher.runner" in explicit
