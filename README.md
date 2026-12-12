# pySNAP

[![Documentation](https://img.shields.io/badge/docs-GitHub_Pages-blue.svg)](https://hocky-research-group.github.io/pySNAP/)

**pySNAP** is a cohesive suite of Python tools designed to orchestrate large-scale scientific computational experiments and automate molecular dynamics (MD) simulations in HOOMD-blue. Comprehensive documentation for the suite is available in the [pySNAP documentation](https://hocky-research-group.github.io/pySNAP/).

The suite is comprised of three components:
1. **`snap_workflow`**: A general-purpose parametric workflow manager.
2. **`snap_simulate`**: A declarative HOOMD-blue simulation compiler.
3. **`snap_analyze`**: Structure, dynamics and bond-network analysis of trajectories.

Reversible (dynamic) bonds come from [DyBond-v2](https://github.com/hocky-research-group/DyBond-v2),
a HOOMD-blue plugin that `snap_simulate` configures from the `dybond` section of a simulation's
parameters.

These components can be installed and used together as a single unified package (`pySNAP`), or utilized as standalone packages depending on your computational needs.

---

## pySNAP Utilities

Additionally, pySNAP registers the general-purpose `workflow` command line interface (CLI) tool. See the [workflow CLI documentation](https://hocky-research-group.github.io/pySNAP/workflow/cli/cli.html) for usage details.

The following table lists all key classes and functions exposed directly in the `pySNAP` namespace along with links to their respective detailed documentation in each package:

| Direct Import Shortcut | Original Location | Documentation Reference |
| :--- | :--- | :--- |
| `pySNAP.gen_mixture` | `snap_simulate.system.gen_mixture` | [gen_mixture](https://hocky-research-group.github.io/pySNAP/simulate/system/gen_mixture.html) |
| `pySNAP.build_simulation` | `snap_simulate.hoomd.build_simulation` | [build_simulation](https://hocky-research-group.github.io/pySNAP/simulate/hoomd/build_simulation.html) |
| `pySNAP.shrink_box` | `snap_simulate.hoomd.shrink_box` | [shrink_box](https://hocky-research-group.github.io/pySNAP/simulate/hoomd/shrink_box.html) |
| `pySNAP.Data_Manager` | `snap_workflow.Data_Manager` | [Data_Manager](https://hocky-research-group.github.io/pySNAP/workflow/py_tools/Data_Manager.html) |
| `pySNAP.SPoint_Manager` | `snap_workflow.SPoint_Manager` | [SPoint_Manager](https://hocky-research-group.github.io/pySNAP/workflow/py_tools/SPoint_Manager.html) |
| `pySNAP.System_Params` | `snap_workflow.core.params.system_params` | [System_Params](https://hocky-research-group.github.io/pySNAP/workflow/py_tools/System_Params.html) |

---

## Installation

### 1. Unified Suite (pySNAP)
To install the complete suite (`snap_workflow`, `snap_analyze`, `snap_simulate`, and the
`pySNAP` namespace):
```bash
git clone https://github.com/hocky-research-group/pySNAP.git
cd pySNAP
pip install ./packages/snap_workflow ./packages/snap_analyze ./packages/snap_simulate .
```
The three packages are not on PyPI, so they are installed from this checkout in the same
command as the `pySNAP` namespace that depends on them.

`snap_simulate` drives HOOMD-blue, which is distributed through conda-forge rather than
PyPI; install it first (`conda install -c conda-forge hoomd`) in the environment pySNAP
goes into. `snap_workflow` and `snap_analyze` work without it.


### 2. Standalone Installations
If you only need specific components, you can install them separately:

* **General Workflow Manager (`snap_workflow`)**:
  ```bash
  pip install ./packages/snap_workflow
  ```
  *(Exposes `import snap_workflow` and the `workflow` CLI).*

* **Declarative HOOMD Wrappers (`snap_simulate`)**:
  ```bash
  pip install ./packages/snap_workflow ./packages/snap_analyze ./packages/snap_simulate
  ```
  *(Exposes `import snap_simulate`. Its dependencies `snap_workflow` and `snap_analyze` are
  not on PyPI, so they are installed from this checkout in the same command; HOOMD-blue
  comes from conda-forge, as above).*

### 3. Dynamic bonds (DyBond-v2)
Simulations whose parameters contain a `dybond` section also need the DyBond-v2 plugin, which
is compiled against the installed HOOMD-blue and imported as `hoomd.dybond`. Build it in the
same environment by following the CPU or GPU instructions in the
[DyBond-v2 README](https://github.com/hocky-research-group/DyBond-v2#installation), then check:
```bash
python -c "import hoomd.dybond"
```
Without it everything else works, and building a simulation with a `dybond` section raises
`ModuleNotFoundError` for `hoomd.dybond`.

---

## Component Details

### snap_workflow
`snap_workflow` is a general-purpose parametric manager for running massive computational sweeps on local workstations and HPC clusters.

* **General-Purpose Sweeps**: Define simulation stages, sweep parameter combinations, and link stage dependencies (where stage $N$ uses inputs of stage $N-1$).
* **Resource Optimization**: Dynamically packs multiple parallel runs onto a workstation based on CPU, GPU, and memory limits, ensuring high utilization without crashes.
* **HPC & SLURM Support**: Exposes worker profiles to submit jobs automatically to cluster partitions, manages SSH connections, and controls remote job deployment.
* **State Tracking**: Monitors sweep points (SPoints) through lifecycle states (Pending, Submitted, Active, Complete, Error) and handles process signals to checkpoint and resume runs.

### snap_simulate
`snap_simulate` reads structured configurations (YAML or JSON) to automate the generation, builder compiling, running, and runtime-monitoring of HOOMD-blue MD runs.

* **Geometry Placement**: Cell list-based spatial partitioner to place multi-bead molecules and rigid bodies without overlap.
* **HOOMD Declarative Builder**: Automates creation of integrators, pair/bond/angle/dihedral potentials, loggers, and GSD recorders based on input configurations.
* **Autocorrelation Runtimes**: Runs MD simulations dynamically until target quantities (like potential energy or scattering factors) decorrelate, preventing unnecessary compute usage.
* **Box Compression**: Implements automated box shrinking algorithms to compress systems to target volume fractions dynamically.
* **Flexible System Generation (`gen_mixture`)**: Generates coordinates and molecular topologies in-memory (returning a `gsd.hoomd.Frame` object) or writes them natively to `.gsd` files, allowing easy extension to custom file formats.

## Component Relationship
* **`snap_workflow` is fully independent**: It has no dependency on `snap_simulate` or HOOMD-blue. It acts as a general-purpose runner that can sweep variables, track state, pack resources, and manage remote/SLURM jobs for *any* console application or script.
* **`snap_simulate` depends on `snap_workflow`**: It is built to parse the nested parameter models (`System_Params`) defined by `snap_workflow` to construct system topologies and execute declarative simulation integrators.



## License

pySNAP is released under the MIT License; see [LICENSE](LICENSE).
