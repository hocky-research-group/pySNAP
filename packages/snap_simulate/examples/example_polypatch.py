import importlib.util
import os
import sys
from snap_workflow.core.params.system_params import System_Params
from snap_simulate.system import gen_mixture

def main():
    # Load parameters from the modular subdirectory
    param_path = os.path.join(os.path.dirname(__file__), "params_polypatch")
    params = System_Params(param_path)

    outfile = "example_polypatch.gsd"
    print(f"Generating polypatch system GSD file at {outfile}...")
    gen_mixture(params, outfile)
    print("System generation complete!")

    # The simulation needs HOOMD-blue (conda-forge) and its DyBond-v2 plugin. Only a
    # missing HOOMD-blue is reported here; any other error propagates with its traceback.
    if importlib.util.find_spec("hoomd") is None:
        print("\nHOOMD-blue is not installed, so the simulation was not run.")
        print("Install it from conda-forge, then DyBond-v2, and run this script again.")
        sys.exit(1)
    from snap_simulate.hoomd import build_simulation
    print("\nBuilding HOOMD simulation...")
    sim, hoomd_objs = build_simulation(params)
    # Build and run Langevin MD simulation directly
    print("Running Langevin MD simulation for 100,000 steps...")
    sim.run(100000)
    print("Simulation complete! Trajectory saved to example_polypatch_trajectory.gsd")

if __name__ == "__main__":
    main()
