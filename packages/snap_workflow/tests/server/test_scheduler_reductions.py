"""A stage that depends on a stage with more variables reduces over the extra ones: each of
its points waits for every upstream point that shares its values, across all values of the
extra variables in the sweep (the same points it finds linked under its spoint directory)."""

from snap_workflow.core.workflow import initialize
from snap_workflow.core.domain.stages import add_stage
from snap_workflow.core.domain.variables import add_variable
from snap_workflow.core.domain.sweeps import add_sweep
from snap_workflow.core.domain import status, spoints
from snap_workflow.server.scheduler import SPointScheduler


def _reduction_workflow():
    """simulate(x, y) feeds analyze(x); sweep x = 1, 2 and y = 1, 2."""
    add_variable("x", ["int"])
    add_variable("y", ["int"])
    add_stage("simulate", sbatch_details=None, stage_variables=["x", "y"], stage_dependencies=[])
    add_stage("analyze", sbatch_details=None, stage_variables=["x"],
              stage_dependencies=["simulate"])
    add_sweep("sweep1", include_stages=["simulate", "analyze"],
              variable_values={"x": [1, 2], "y": [1, 2]})


def _set(stage, values, state):
    """Write a status for one spoint.

    stage (str): stage name. values (dict): its variable values. state (str): the status.
    """
    status.write_status(state, spoints.get_spoint_path(stage, values))


def test_reducing_stage_waits_for_every_upstream_point_it_reduces_over(sandbox, env_dir):
    """analyze x=2 runs once simulate (2,1) and (2,2) are done; analyze x=1 waits for (1,2)."""
    initialize(env_dir)
    _reduction_workflow()
    for x, y in [(1, 1), (2, 1), (2, 2)]:
        _set("simulate", {"x": x, "y": y}, "complete")
    _set("simulate", {"x": 1, "y": 2}, "running")

    scheduler = SPointScheduler()
    first = scheduler.acquire_next_available(cpus_avail=1)
    assert first is not None and first[1:3] == ("analyze", {"x": 2})
    assert scheduler.acquire_next_available(cpus_avail=1) is None

    _set("simulate", {"x": 1, "y": 2}, "complete")
    second = scheduler.acquire_next_available(cpus_avail=1)
    assert second is not None and second[1:3] == ("analyze", {"x": 1})


def test_stage_sharing_no_variables_with_its_upstream_waits_for_all_of_it(sandbox, env_dir):
    """render(x) after detect(y): each render point needs every detect point, and asking
    must not fail on the variable-free upstream path."""
    initialize(env_dir)
    add_variable("x", ["int"])
    add_variable("y", ["int"])
    add_stage("detect", sbatch_details=None, stage_variables=["y"], stage_dependencies=[])
    add_stage("render", sbatch_details=None, stage_variables=["x"],
              stage_dependencies=["detect"])
    add_sweep("sweep1", include_stages=["detect", "render"],
              variable_values={"x": [1], "y": [1, 2]})
    _set("detect", {"y": 1}, "complete")
    _set("detect", {"y": 2}, "running")

    scheduler = SPointScheduler()
    assert scheduler.acquire_next_available(cpus_avail=1) is None
    _set("detect", {"y": 2}, "complete")
    ready = scheduler.acquire_next_available(cpus_avail=1)
    assert ready is not None and ready[1:3] == ("render", {"x": 1})
