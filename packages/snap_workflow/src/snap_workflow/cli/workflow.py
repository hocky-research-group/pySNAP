import sys
from snap_workflow.utils import io
from snap_workflow.utils.logging import setup_logging
from snap_workflow.core.workflow import initialize, zip_workflow
from snap_workflow.cli.utils import parse_remaining, get_data_format, get_completions, get_shell_completion_script
from snap_workflow.cli.prompts import get_existing_stage_name, get_existing_sweep_name

from snap_workflow.cli.stage import main_stage
from snap_workflow.cli.sweep import main_sweep
from snap_workflow.cli.variable import main_variable
from snap_workflow.cli.status import main_status
from snap_workflow.cli.spoint import main_spoint
from snap_workflow.cli.params import main_params
from snap_workflow.cli.data import main_data
from snap_workflow.cli.python import main_python
from snap_workflow.cli.remote import main_remote
from snap_workflow.cli.server import main_server


def main_init(parsed_command, args):
    args, kwargs = parse_remaining(args)
    prompt = "Should a workflow environment be initialized here? "
    collector = io.make_yes_no_collector(prompt)
    if not io.is_yes(collector.collect()):
        print("Initialization cancelled.")
        sys.exit(0)

    data_format = get_data_format(kwargs)
    if data_format is None:
        format_collector = io.InputCollector("Format: ", "Default parameter format (json/yaml)",
                                             valid_options=["json", "yaml", "yml"],
                                             default="json")
        data_format = format_collector.collect()

    if data_format in ["yaml", "yml"]:
        io.save_global_config({"default_format": "yaml"})
    else:
        io.save_global_config({"default_format": "json"})

    io.warn_unused_kwargs(kwargs)
    initialize()
    sys.exit(0)


def main_zip(parsed_command, args):
    args, kwargs = parse_remaining(args)
    if len(args) != 1:
        raise ValueError("Usage: 'workflow zip filename'")
    zip_name = args.pop(0)
    stages = get_existing_stage_name(kwargs, include_all=True, is_list=True, get_input=False, default=['all'])
    sweeps = get_existing_sweep_name(kwargs, include_all=True, get_input=False, default='all')
    io.warn_unused_kwargs(kwargs)
    zip_workflow(zip_name, sweeps, stages)


def main_autocomplete(parsed_command, args):
    shell = args[0] if args else "bash"
    if shell not in ["bash", "zsh"]:
        raise ValueError(f"Supported shells: bash, zsh. Received '{shell}'")
    print(f"Run the following command in your shell or add it to your ~/.{shell}rc:\n")
    print(f'  eval "$(_WORKFLOW_COMPLETE={shell}_source workflow)"\n')
    sys.exit(0)


def main_complete(parsed_command, args):
    prefix = ""
    prior_args = []
    if args:
        if "--prefix" in args:
            idx = args.index("--prefix")
            if idx + 1 < len(args):
                prefix = args[idx + 1]
            prior_args = args[:idx]
        else:
            prefix = args[-1]
            prior_args = args[:-1]

    completions = get_completions(args=prior_args, prefix=prefix)
    for c in completions:
        print(c)
    sys.exit(0)


def main_local(parsed_command, args):
    from snap_workflow.cli.remote import remote_auto_cmd
    if not args or args[0] in ("auto", "autoschedule"):
        subargs = args[1:] if args and args[0] in ("auto", "autoschedule") else args
        return remote_auto_cmd("workflow local auto", ["local"] + subargs)
    raise ValueError(f"Unknown command for 'workflow local': '{args[0]}'. Did you mean 'workflow local auto'?")


def main_auto(parsed_command, args):
    from snap_workflow.cli.remote import remote_auto_cmd
    return remote_auto_cmd(parsed_command, args)


def help_workflow_cmd():
    print("Usage: workflow <command> [options]\n")
    print("Commands:")
    print("  init              Initialize a new workflow project in the current directory")
    print("  status [print]    Display status table of all simulation points")
    print("  stage             Manage workflow simulation stages and dependencies")
    print("  sweep             Manage parameter sweeps")
    print("  variable          Manage sweep variables")
    print("  spoint            Reset or submit simulation points")
    print("  python            Configure Python interpreter environments")
    print("  data              Aggregate and collect simulation results")
    print("  params            Convert parameter file formats")
    print("  remote            Configure and manage remote compute clusters")
    print("  server            Start or control local orchestration server")
    print("  local auto        Run automated scheduler/dispatcher on local machine")
    print("  auto <target>     Run automated scheduler/dispatcher (local or remote)")
    print("  zip <filename>    Package workflow data into an archive")
    print("  help              Show this help message")


HELP_FLAGS = ("-h", "--help")

# Usage for commands that have no 'help' subcommand of their own.
COMMAND_USAGE = {
    "init": "Usage: workflow init [--format json|yaml]\n\n"
            "Initialize a new workflow project in the current directory.",
    "zip": "Usage: workflow zip <filename> [--stage S,...] [--sweep W]\n\n"
           "Package workflow data into an archive.",
    "local": "Usage: workflow local auto [--stage S,...] [--sweep W,...] [--exclude-stage XS,...] [--exclude-sweep XW,...]\n\n"
             "Run the automated scheduler and dispatcher on this machine.",
    "auto": "Usage: workflow auto [target] [--stage S,...] [--sweep W,...] [--exclude-stage XS,...] [--exclude-sweep XW,...]\n\n"
            "Run the automated scheduler and dispatcher on target: 'local' (the default)\n"
            "or a remote registered with 'workflow remote add'.",
    "server": "Usage: workflow server <command> [options]\n\n"
              "Commands:\n"
              "  start [--port P] [--host H] [--debug]   Run the manager server in the foreground\n"
              "  status                                  Print the manager server's status\n"
              "  auto [target] [--stage S,...] [--sweep W,...] [--exclude-stage XS,...] [--exclude-sweep XW,...]\n"
              "                                          Run the scheduler and dispatcher\n"
              "  reserve <remote> <profile> [options]    Submit a Slurm worker reservation\n"
              "  shutdown                                Stop the manager server",
    "data": "Usage: workflow data collect [--stage S,...] [--sweep W]\n\n"
            "Aggregate simulation results.",
    "params": "Usage: workflow params <set|convert> [--format json|yaml]\n\n"
              "  set       Set the default parameter file format\n"
              "  convert   Convert existing parameter files to the format",
}


def print_command_help(command_name, cmd_map):
    """Print usage for one command without running it.

    command_name (str): the word after ``workflow``.
    cmd_map (dict): command name to handler, for commands with a 'help' subcommand.
    """
    if command_name in COMMAND_USAGE:
        print(COMMAND_USAGE[command_name])
    elif command_name in cmd_map:
        print(f"Usage: workflow {command_name} <subcommand> [options]\n")
        cmd_map[command_name](f"workflow {command_name}", ["help"])
    else:
        help_workflow_cmd()


def main(command_name=None, args=None):
    setup_logging()
    import os
    env_complete = os.getenv("_WORKFLOW_COMPLETE")
    if env_complete in ["bash_source", "zsh_source"]:
        shell = "zsh" if "zsh" in env_complete else "bash"
        print(get_shell_completion_script(shell))
        sys.exit(0)

    if command_name is None:
        sys_args = sys.argv
        if len(sys_args) < 2:
            help_workflow_cmd()
            sys.exit(0)
        command_name = sys_args[1]
        args = sys_args[2:]

    cmd_map = {
        # Workflow-as-object lifecycle commands
        "init": main_init,
        "zip": main_zip,
        "autocomplete": main_autocomplete,
        "completions": main_autocomplete,
        "_complete": main_complete,
        "help": lambda p, a: (help_workflow_cmd(), sys.exit(0)),
        "--help": lambda p, a: (help_workflow_cmd(), sys.exit(0)),
        "-h": lambda p, a: (help_workflow_cmd(), sys.exit(0)),

        # Object-first routes
        "stage": main_stage,
        "sweep": main_sweep,
        "variable": main_variable,
        "status": main_status,
        "params": main_params,
        "data": main_data,
        "python": main_python,
        "spoint": main_spoint,
        "remote": main_remote,
        "server": main_server,
        "local": main_local,
        "auto": main_auto,
    }

    if command_name in cmd_map and command_name != "_complete" and any(
            a in HELP_FLAGS for a in (args or [])):
        print_command_help(command_name, cmd_map)
        sys.exit(0)
    if command_name in cmd_map:
        cmd_map[command_name](f"workflow {command_name}", args)
    else:
        print(f"Error: Unknown command '{command_name}'. Run 'workflow --help' for a list of available commands.", file=sys.stderr)
        sys.exit(1)


def command_line_tool():
    main()
