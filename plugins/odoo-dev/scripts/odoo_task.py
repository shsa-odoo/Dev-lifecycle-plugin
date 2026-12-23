#!/usr/bin/env python3
"""Task state for the odoo-dev plugin.

One active task per project directory. Its notes folder lives OUTSIDE the
git checkouts (default: odoo-notes/<task> beside the checkouts, in the folder
Claude was started from), so nothing in it is ever committed.

Phases, in order:
    spec -> plan -> build -> verify -> review -> done

`spec` and `plan` end at a gate. Claude may only *request* approval
(`request-approval`). The phase moves on when the developer types a message
that starts with "approve": the UserPromptSubmit hook (hook.py) does that, so
the approval always comes from a person. There is deliberately no CLI command
that approves.

Used two ways:
  * by Claude, through the Bash tool, as a CLI (see main());
  * by hook.py, as a library.
"""

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

PHASES = ["spec", "plan", "build", "verify", "review", "done"]
GATED = {"spec": "plan", "plan": "build"}  # phase that needs approval -> phase it opens
CODE_PHASES = {"build", "verify", "review"}  # phases in which repository files may change
SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{0,79}$")


def _clean(value):
    """Ignore empty values and template text that was not substituted."""
    if not value:
        return None
    value = str(value)
    if "${" in value:
        return None
    return value


def data_dir(explicit=None):
    root = _clean(explicit) or _clean(os.environ.get("CLAUDE_PLUGIN_DATA"))
    if not root:
        root = os.path.join(os.path.expanduser("~"), ".claude", "odoo-dev-data")
    path = Path(os.path.expanduser(root))
    path.mkdir(parents=True, exist_ok=True)
    return path


def git_toplevel(path):
    """The root of the git checkout that contains `path`, or None."""
    folder = Path(path)
    while not folder.exists() and folder != folder.parent:
        folder = folder.parent
    try:
        result = subprocess.run(
            ["git", "-C", str(folder), "rev-parse", "--show-toplevel"],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, timeout=5,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return Path(result.stdout.strip()) if result.returncode == 0 else None


def notes_root(explicit=None, project=None):
    root = _clean(explicit) or _clean(os.environ.get("CLAUDE_PLUGIN_OPTION_NOTES_DIR"))
    if root:
        return Path(os.path.expanduser(root)).resolve()
    # Default: odoo-notes beside the checkouts (e.g. ~/odoo/odoo-notes), so the notes
    # live on the developer's own disk, next to the code, and never inside a checkout.
    base = project_dir(project)
    top = git_toplevel(base)
    return ((top.parent if top else base) / "odoo-notes").resolve()


def project_dir(explicit=None):
    root = _clean(explicit) or _clean(os.environ.get("CLAUDE_PROJECT_DIR")) or os.getcwd()
    return Path(os.path.expanduser(root)).resolve()


def _pointer(project, data=None):
    key = hashlib.sha1(str(project).encode("utf-8")).hexdigest()[:16]
    folder = data_dir(data) / "active"
    folder.mkdir(parents=True, exist_ok=True)
    return folder / f"{key}.json"


def _now():
    return time.strftime("%Y-%m-%dT%H:%M:%S")


def read_state(notes):
    path = Path(notes) / "state.json"
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def write_state(notes, state):
    path = Path(notes) / "state.json"
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def active(project=None, data=None):
    """Return (notes_path, state) of the project's active task, or (None, None)."""
    pointer = _pointer(project_dir(project), data)
    if not pointer.is_file():
        return None, None
    try:
        notes = Path(json.loads(pointer.read_text(encoding="utf-8"))["notes"])
    except (OSError, ValueError, KeyError):
        return None, None
    state = read_state(notes)
    if state is None:
        return None, None
    return notes, state


def set_active(notes, project=None, data=None):
    _pointer(project_dir(project), data).write_text(
        json.dumps({"notes": str(notes)}) + "\n", encoding="utf-8"
    )


def clear_active(project=None, data=None):
    pointer = _pointer(project_dir(project), data)
    if pointer.exists():
        pointer.unlink()


def approve(notes, state):
    """Advance a gated phase. Only hook.py calls this, on the developer's own message."""
    gated = state.get("awaiting")
    if gated not in GATED:
        return None
    state["phase"] = GATED[gated]
    state["awaiting"] = None
    state.setdefault("approved", {})[gated] = _now()
    state.setdefault("history", []).append({"at": _now(), "event": f"{gated} approved by developer"})
    write_state(notes, state)
    return state["phase"]


def reopen(notes, state, what):
    """Send a task back to its spec or plan. Only hook.py calls this, on the developer's own message."""
    phase = state.get("phase")
    if what not in GATED or phase not in PHASES or PHASES.index(phase) <= PHASES.index(what):
        return None
    state["phase"] = what
    state["awaiting"] = None
    state.setdefault("history", []).append({"at": _now(), "event": f"{what} reopened by developer"})
    write_state(notes, state)
    return what


def open_blocking_questions(notes):
    """Headings of questions.md entries marked `Blocks: yes` and `Status: open`."""
    path = Path(notes) / "questions.md"
    if not path.is_file():
        return []
    found = []
    for block in re.split(r"^### ", path.read_text(encoding="utf-8"), flags=re.M)[1:]:
        if re.search(r"^Blocks:\s*yes\b", block, re.M | re.I) and re.search(r"^Status:\s*open\b", block, re.M | re.I):
            found.append(block.splitlines()[0].strip())
    return found


def describe(notes, state):
    lines = [
        f"Task: {state.get('task')}",
        f"Notes: {notes}",
        f"Project: {state.get('project')}",
        f"Phase: {state.get('phase')}",
    ]
    if state.get("awaiting"):
        lines.append(
            f"Waiting for the developer to approve the {state['awaiting']} "
            "(they reply with a message starting with: approve)"
        )
    if state.get("phase") in ("spec", "plan"):
        lines.append("Odoo checkouts are read-only until the plan is approved.")
    return "\n".join(lines)


# ---------------------------------------------------------------- CLI


def cmd_start(args):
    slug = args.slug.lower()
    if not SLUG_RE.match(slug):
        sys.exit(f"Task name must match {SLUG_RE.pattern}, for example 'sale-priority-stars'.")
    project = project_dir(args.project)
    notes = notes_root(args.notes_root, project) / slug
    if git_toplevel(notes):
        sys.exit("The notes folder must be outside every git checkout, so it is never committed.")
    current, state = active(project, args.data)
    if current and current != notes and state.get("phase") != "done":
        sys.exit(
            f"Another task is active in this project: {state.get('task')} ({current}).\n"
            "Finish it, or run `close` first, or `resume` this one."
        )
    notes.mkdir(parents=True, exist_ok=True)
    state = read_state(notes)
    if state is None:
        state = {
            "task": slug,
            "project": str(project),
            "phase": "spec",
            "awaiting": None,
            "created": _now(),
            "approved": {},
            "history": [{"at": _now(), "event": "started"}],
        }
        write_state(notes, state)
    set_active(notes, project, args.data)
    print(describe(notes, state))


def cmd_resume(args):
    notes = Path(os.path.expanduser(args.notes)).resolve()
    state = read_state(notes)
    if state is None:
        sys.exit(f"No task state in {notes}.")
    set_active(notes, args.project, args.data)
    print(describe(notes, state))


def cmd_status(args):
    notes, state = active(args.project, args.data)
    if not notes:
        print(f"No active task for project {project_dir(args.project)}.")
        return
    print(describe(notes, state))


def cmd_request_approval(args):
    notes, state = active(args.project, args.data)
    if not notes:
        sys.exit("No active task.")
    if state["phase"] != args.what:
        sys.exit(f"The task is in phase '{state['phase']}', not '{args.what}'.")
    missing = [name for name in REQUIRED_FILES[args.what] if not (notes / name).is_file()]
    if missing:
        sys.exit(f"Write {', '.join(missing)} in {notes} before asking for approval.")
    blocking = open_blocking_questions(notes)
    if blocking:
        sys.exit("Blocking questions are still open in questions.md: " + "; ".join(blocking)
                 + ". Tell the developer what waits on whom; approval comes once they are answered.")
    state["awaiting"] = args.what
    state.setdefault("history", []).append({"at": _now(), "event": f"{args.what} approval requested"})
    write_state(notes, state)
    print(
        f"Approval of the {args.what} requested. Tell the developer to reply with a message "
        "that starts with 'approve' to go on, or to correct anything first."
    )


def cmd_next(args):
    notes, state = active(args.project, args.data)
    if not notes:
        sys.exit("No active task.")
    phase = state["phase"]
    if phase in GATED:
        sys.exit(f"'{phase}' ends at a gate: use request-approval {phase}; the developer approves.")
    if phase == "done":
        sys.exit("The task is already done.")
    missing = [name for name in REQUIRED_FILES.get(phase, []) if not (notes / name).is_file()]
    if missing:
        sys.exit(f"Write {', '.join(missing)} in {notes} before leaving '{phase}'.")
    state["phase"] = PHASES[PHASES.index(phase) + 1]
    state.setdefault("history", []).append({"at": _now(), "event": f"{phase} finished"})
    write_state(notes, state)
    if state["phase"] == "done":
        clear_active(args.project, args.data)
        print(f"Task {state.get('task')} is done; it is no longer the active task. Notes kept in {notes}.")
        return
    print(describe(notes, state))


def cmd_close(args):
    notes, state = active(args.project, args.data)
    clear_active(args.project, args.data)
    print(f"Closed {state.get('task') if state else 'nothing'}; notes kept in {notes}." if notes else "No active task.")


REQUIRED_FILES = {
    "spec": ["spec.md"],
    "plan": ["plan.md"],
    "build": ["build.md"],
    "verify": ["verify.md"],
    "review": ["review.md", "summary.md"],
}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--project", help="project directory (default: $CLAUDE_PROJECT_DIR or cwd)")
    parser.add_argument("--data", help="plugin data directory (default: $CLAUDE_PLUGIN_DATA)")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("start", help="start a task, or reopen it if its notes exist")
    p.add_argument("slug")
    p.add_argument("--notes-root", help="where task folders go (default: odoo-notes beside the checkouts)")
    p.set_defaults(func=cmd_start)

    p = sub.add_parser("resume", help="make an existing notes folder the active task")
    p.add_argument("notes")
    p.set_defaults(func=cmd_resume)

    sub.add_parser("status").set_defaults(func=cmd_status)

    p = sub.add_parser("request-approval", help="ask the developer to approve the spec or the plan")
    p.add_argument("what", choices=sorted(GATED))
    p.set_defaults(func=cmd_request_approval)

    sub.add_parser("next", help="finish build, verify or review and move on").set_defaults(func=cmd_next)
    sub.add_parser("close", help="stop tracking the active task (notes are kept)").set_defaults(func=cmd_close)

    args = parser.parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
