"""-h or --help after any command prints that command's usage and exits 0 without doing
what the command does: asking for help must never start a run, a server or a submission."""

from unittest.mock import patch

import pytest

from snap_workflow.cli.workflow import main

ACTIONS = (
    "snap_workflow.remote.run_remote_auto",
    "snap_workflow.remote.run_remote_reserve",
    "snap_workflow.server.run_server_foreground",
    "snap_workflow.server.shutdown_server",
    "snap_workflow.cli.workflow.initialize",
    "snap_workflow.cli.workflow.zip_workflow",
)

HELP_REQUESTS = [
    ("local", ["auto", "--help"]),
    ("local", ["-h"]),
    ("auto", ["local", "--help"]),
    ("auto", ["--help"]),
    ("remote", ["auto", "torch", "--help"]),
    ("remote", ["reserve", "torch", "gpu", "-h"]),
    ("server", ["start", "--help"]),
    ("server", ["auto", "--help"]),
    ("server", ["shutdown", "-h"]),
    ("init", ["--help"]),
    ("zip", ["out.zip", "--help"]),
    ("stage", ["add", "--help"]),
    ("data", ["collect", "-h"]),
    ("params", ["--help"]),
]


@pytest.mark.parametrize("command,args", HELP_REQUESTS,
                         ids=[" ".join([c] + a) for c, a in HELP_REQUESTS])
def test_help_flag_prints_usage_and_runs_nothing(command, args, sandbox, capsys):
    """The help flag wins over the command, wherever it appears in the arguments.

    command (str): first word after ``workflow``.
    args (list of str): the remaining words, including the help flag.
    """
    patches = [patch(target) for target in ACTIONS]
    mocks = [p.start() for p in patches]
    try:
        with pytest.raises(SystemExit) as stop:
            main(command, list(args))
    finally:
        for p in patches:
            p.stop()
    assert stop.value.code in (0, None)
    assert not [t for t, m in zip(ACTIONS, mocks) if m.called]
    assert "Usage: workflow" in capsys.readouterr().out
