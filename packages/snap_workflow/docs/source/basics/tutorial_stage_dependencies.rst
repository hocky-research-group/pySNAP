Upstream Stage Dependencies
===========================

When a stage depends on upstream stages, ``snap_workflow`` automatically creates soft links to the parent SPoint output directory inside the child runner directory.

For example, if your stage ``stage_B`` depends on ``stage_A``, you can load files directly using the stage name as the directory path:

.. code-block:: python

   from snap_workflow import SPoint_Manager
   import numpy as np

   with SPoint_Manager() as sm:
       # Load parent data from the automatically linked directory
       parent_output = np.load("stage_A/state.npy")

       # Run B's computation using A's output
       output = parent_output * 2.0
       np.save("output_B.npy", output)

How variables carry across a dependency
---------------------------------------

Each spoint of ``stage_B`` uses the ``stage_A`` spoints that agree with it on every variable
the two stages share:

* **Same variables, or more in** ``stage_B``: one ``stage_A`` spoint matches, and
  ``stage_A`` inside the ``stage_B`` spoint is a link to it. Several ``stage_B`` spoints may
  share one ``stage_A`` spoint, for example a solver run at each Reynolds number using the
  one mesh generated for its mesh size.
* **Variables in** ``stage_A`` **that** ``stage_B`` **lacks**: ``stage_B`` reduces over them.
  ``stage_A`` inside the ``stage_B`` spoint is a directory with one link per combination of
  those variables' values in the sweep, named like a spoint (``mesh_size_64_time_step_0.01``).

A ``stage_B`` spoint becomes runnable once every ``stage_A`` spoint it uses is complete.

.. code-block:: python

   # stage_B (variable: reynolds_number) reduces stage_A (mesh_size, reynolds_number)
   from pathlib import Path
   import numpy as np
   from snap_workflow import SPoint_Manager

   with SPoint_Manager() as sm:
       runs = sorted(Path("stage_A").iterdir())   # one link per mesh_size
       results = [np.load(run / "state.npy") for run in runs]
