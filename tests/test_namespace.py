import pySNAP
import snap_simulate
import snap_workflow
import snap_analyze

def test_pysnap_namespace_exports():
    # Verify imports from snap_simulate
    assert pySNAP.gen_mixture is snap_simulate.system.gen_mixture
    assert pySNAP.build_simulation is snap_simulate.hoomd.build_simulation
    assert pySNAP.shrink_box is snap_simulate.hoomd.shrink_box

    # Verify imports from snap_workflow
    assert pySNAP.Data_Manager is snap_workflow.Data_Manager
    assert pySNAP.SPoint_Manager is snap_workflow.SPoint_Manager
    assert pySNAP.System_Params is snap_workflow.System_Params
    assert snap_workflow.System_Params is snap_workflow.core.params.system_params.System_Params

    # Verify imports from snap_analyze
    assert pySNAP.analyze is snap_analyze

    # Verify __all__ contains the expected attributes
    expected_exports = {
        "workflow",
        "simulate",
        "analyze",
        "gen_mixture",
        "build_simulation",
        "shrink_box",
        "Data_Manager",
        "SPoint_Manager",
        "System_Params",
    }
    assert set(pySNAP.__all__) == expected_exports


def test_pysnap_imports_without_hoomd():
    """The workflow and analysis tools must import where HOOMD-blue is absent.

    HOOMD-blue comes only from conda-forge, and users of snap_workflow or snap_analyze
    need not install it; the HOOMD-backed functions fail only when called. Run in a fresh
    interpreter with hoomd made unimportable, since this one may already have imported it.
    """
    import subprocess
    import sys

    code = (
        "import sys; sys.modules['hoomd'] = None\n"
        "import pySNAP\n"
        "assert pySNAP.Data_Manager is not None and pySNAP.analyze is not None\n"
        "try:\n"
        "    pySNAP.shrink_box(None, None)\n"
        "except ImportError as e:\n"
        "    assert 'hoomd' in str(e)\n"
        "else:\n"
        "    raise AssertionError('shrink_box ran without HOOMD-blue')\n"
    )
    result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
