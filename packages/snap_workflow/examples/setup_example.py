import os
import sys
import shutil

# Make sure we can import the local snap_workflow package
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../src")))

import snap_workflow.core as wf

# Body of every stage script. Each spoint records its variable values and the upstream
# results it can see. An upstream stage appears inside the spoint directory under its own
# name: a link to one upstream spoint when the two stages share all of the upstream's
# variables, or a directory holding one link per combination of the upstream variables
# this stage lacks (a reduction over those variables).
STAGE_SCRIPT = """\
import json
from pathlib import Path

from snap_workflow import SPoint_Manager

with SPoint_Manager() as sm:
    here = Path(sm.main_dir)
    variables = sm.load_params().variables
    inputs = sorted(str(p.parent.relative_to(here))
                    for pattern in ("*/result.json", "*/*/result.json")
                    for p in here.glob(pattern))
    record = {{"stage": "{stage}", "variables": variables, "inputs": inputs}}
    (here / "result.json").write_text(json.dumps(record, indent=2, default=str))
"""


def main():
    # Define and clean the target directory
    target_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "example_A"))
    if os.path.exists(target_dir):
        print(f"Cleaning existing directory: {target_dir}")
        shutil.rmtree(target_dir)
        
    os.makedirs(target_dir, exist_ok=True)
    os.chdir(target_dir)
    print(f"Initializing workflow inside: {target_dir}")

    # Initialize the workflow; its stage scripts run with the interpreter running this setup.
    wf.initialize(sys.executable)

    # 1. Add variables
    print("Registering variables...")
    wf.add_variable("mesh_size", ["int"])
    wf.add_variable("reynolds_number", ["float"])
    wf.add_variable("time_step", ["float"])

    # 2. Add 4 linearly dependent stages
    # - domain_discretizer (Pre-processing: generates geometry grid), one per mesh_size
    # - navier_stokes_solver (Solver: simulates flow dynamics); each run uses the grid of
    #   its mesh_size
    # - vortex_detector (Post-processing: filters vortex cores), one per reynolds_number,
    #   reducing over the solver runs at every mesh_size and time_step
    # - render_engine (Visualization: renders outputs), one per mesh_size, reducing over
    #   the vortex detections at every reynolds_number
    # A downstream point becomes runnable once every upstream point it uses is complete.
    print("Creating stages...")
    wf.add_stage(
        stage_name="domain_discretizer",
        sbatch_details=None,
        stage_variables=["mesh_size"],
        stage_dependencies=[]
    )
    wf.add_stage(
        stage_name="navier_stokes_solver",
        sbatch_details=None,
        stage_variables=["mesh_size", "reynolds_number", "time_step"],
        stage_dependencies=["domain_discretizer"]
    )
    wf.add_stage(
        stage_name="vortex_detector",
        sbatch_details=None,
        stage_variables=["reynolds_number"],
        stage_dependencies=["navier_stokes_solver"]
    )
    wf.add_stage(
        stage_name="render_engine",
        sbatch_details=None,
        stage_variables=["mesh_size"],
        stage_dependencies=["vortex_detector"]
    )

    for stage in ["domain_discretizer", "navier_stokes_solver", "vortex_detector", "render_engine"]:
        with open(os.path.join(stage, f"{stage}.py"), "w") as f:
            f.write(STAGE_SCRIPT.format(stage=stage))

    # 3. Add two different matrix sweeps
    print("Setting up sweeps...")
    # Sweep A: Laminar flow configurations (lower Reynolds numbers)
    wf.add_sweep(
        sweep_name="laminar_flow_sweep",
        include_stages=["domain_discretizer", "navier_stokes_solver", "vortex_detector", "render_engine"],
        variable_values={
            "mesh_size": [64, 128],
            "reynolds_number": [10.0, 100.0],
            "time_step": [0.01]
        }
    )

    # Sweep B: Turbulent flow configurations (higher Reynolds numbers, finer meshes)
    wf.add_sweep(
        sweep_name="turbulent_flow_sweep",
        include_stages=["domain_discretizer", "navier_stokes_solver", "vortex_detector", "render_engine"],
        variable_values={
            "mesh_size": [256],
            "reynolds_number": [2000.0, 5000.0],
            "time_step": [0.001, 0.005]
        }
    )

    print("\nWorkflow setup successfully completed in stage-oriented layout!")
    print(f"Root: {target_dir}")
    print("Run every point, stage by stage, from that directory:")
    print("  workflow spoint submit -s domain_discretizer")
    print("  workflow spoint submit -s navier_stokes_solver")
    print("  workflow spoint submit -s vortex_detector")
    print("  workflow spoint submit -s render_engine")
    print("Each spoint writes result.json with its variables and the upstream results it used.")

if __name__ == "__main__":
    main()
