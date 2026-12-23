#!/usr/bin/env python3
"""Hooks of the odoo-dev plugin. Only rules that have no exceptions live here;
everything that is judgement stays in the skills.

    hook.py session    SessionStart: short rules, the state tool command, the active task
    hook.py prompt     UserPromptSubmit: "approve ..." / "reopen spec|plan" from the developer
    hook.py pretool    PreToolUse: the guards below

Guards (PreToolUse):
  1. No code before the gate: while the active task is in `spec` or `plan`,
     Edit/Write on files inside an Odoo checkout is denied.
  2. Existing tests are protected: an edit that removes or changes lines of a
     test file tracked by git, or adds a line that disables a test (bare
     return, skip, expectedFailure), asks the developer first.
  3. The developer commits and publishes: git commit/push, history rewrites,
     destructive git commands and gh commands that post on GitHub are denied.
  4. The task state is the developer's: Claude cannot edit state.json or call
     the approval code directly.

Every hook fails open (no decision) on unexpected input, so a bug here never
blocks a developer's session; the skills carry the same rules in words.
"""

import json
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import odoo_task  # noqa: E402

TEST_PATH_RE = re.compile(r"(^|/)(tests?|static/tests)(/|$)")
# An added line that disables an existing test rather than testing anything.
NEUTER_RE = re.compile(r"^\s*(return|pass)\s*$|\bskip(Test|If|Unless)?\b|expectedFailure|@tagged\([^)]*['\"]-")

# git's global options, dropped so that `git -c x=y commit` reads as `git commit`.
GIT_GLOBALS_RE = re.compile(
    r"^git((\s+(-C|-c|--git-dir|--work-tree|--namespace)(=|\s+)\S+)"
    r"|(\s+(--no-pager|--paginate|-p|-P|--bare|--no-replace-objects|--literal-pathspecs)))+\s+"
)
SHELL_WRAP_RE = re.compile(r"\b(?:ba|z)?sh\s+-l?c\s+(['\"])(.*?)\1|\beval\s+(['\"])(.*?)\3", re.S)

# Each entry: (regex on one simple command, reason). Matched per command after
# splitting on ; && || | and newlines, and after dropping git's global options.
BASH_DENY = [
    (r"^git\s+commit\b", "commit"),
    (r"^git\s+push\b", "push"),
    (r"^git\s+(rebase|filter-branch|filter-repo)\b", "rewrite history"),
    (r"^git\s+worktree\s+add\b", "create a separate worktree (work on a branch in the current checkout)"),
    (r"^git\s+reset\s+.*--hard\b", "discard work with reset --hard"),
    (r"^git\s+clean\s+.*-[a-zA-Z]*f", "delete untracked files with clean -f"),
    (r"^git\s+(checkout|restore)\s+(.*\s)?(--\s+)?\.\s*$", "discard all local changes"),
    (r"^git\s+branch\s+(.*\s)?(-D|--delete\s+--force|-d\s+-f)\b", "force-delete a branch"),
    (r"^git\s+stash\s+(drop|clear)\b", "drop stashed work"),
    (r"^gh\s+pr\s+(create|merge|close|reopen|comment|review|edit|ready)\b", "act on a GitHub pull request"),
    (r"^gh\s+issue\s+(create|comment|close|reopen|edit|delete|transfer|lock)\b", "act on a GitHub issue"),
    (r"^gh\s+(gist|release)\s+(create|edit|delete|upload)\b", "publish on GitHub"),
    (r"^gh\s+repo\s+(create|delete|edit|fork|rename|archive)\b", "change a GitHub repository"),
    (r"^gh\s+api\b.*(-X|--method)[\s=]*(POST|PATCH|PUT|DELETE)\b", "write through the GitHub API"),
    (r"^gh\s+api\b(?!.*(-X|--method)[\s=]*GET\b).*\s(-f|-F|--field|--raw-field|--input)\b",
     "write through the GitHub API"),
]
# Writing the task state, or calling the approval code, from a shell.
STATE_WRITE_RE = re.compile(r">>?\s*['\"]?\S*state\.json|\b(tee|sed\s+-i|rm|mv|cp|truncate|dd|python3?|perl|ruby|node)\b")
SELF_APPROVE_RE = re.compile(r"\bimport\s+odoo_task|\bfrom\s+odoo_task\b|\bodoo_task\b.*\bapprove\s*\(|runpy.*odoo_task")


def emit(obj):
    sys.stdout.write(json.dumps(obj))
    sys.exit(0)


def decide(decision, reason):
    emit({
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": decision,
            "permissionDecisionReason": reason,
        }
    })


def git_tracked(path):
    """True when `path` is tracked by the git repository that contains it."""
    folder = path.parent
    while not folder.exists() and folder != folder.parent:
        folder = folder.parent
    try:
        result = subprocess.run(
            ["git", "-C", str(folder), "ls-files", "--error-unmatch", "--", str(path)],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5,
        )
    except (OSError, subprocess.SubprocessError):
        return False
    return result.returncode == 0


def in_odoo_checkout(path):
    """True when `path` lies in a git checkout of Odoo code: one with odoo-bin, an
    upgrade repository's migrations/, or addon manifests near its root (community,
    enterprise, a custom addons repo). Other repositories and plain folders are never gated."""
    top = odoo_task.git_toplevel(path.parent)
    if not top:
        return False
    return ((top / "odoo-bin").exists() or (top / "migrations").is_dir() or any(top.glob("*/__manifest__.py"))
            or any(top.glob("*/*/__manifest__.py")))


def added_lines(old, new):
    """Lines of `new` that are not part of `old`, or None when `new` drops or
    changes a line of `old` (old lines must all survive, in order)."""
    if old is None:
        return None
    old_lines = old.splitlines()
    i = 0
    added = []
    for line in new.splitlines():
        if i < len(old_lines) and line == old_lines[i]:
            i += 1
        else:
            added.append(line)
    return added if i == len(old_lines) else None


def split_commands(command):
    # Commands inside `bash -c "..."` / `eval "..."` are checked like the rest.
    inner = [m.group(2) or m.group(4) for m in SHELL_WRAP_RE.finditer(command)]
    parts = re.split(r"\n|;|&&|\|\||\|", "\n".join([command] + inner))
    out = []
    for part in parts:
        part = part.strip()
        # drop leading env assignments and common wrappers
        while True:
            m = re.match(r"^(\w+=\S*\s+|sudo\s+|command\s+|env\s+|time\s+|exec\s+|nohup\s+|xargs\s+(-\S+\s+)*|\(\s*)", part)
            if not m:
                break
            part = part[m.end():]
        part = GIT_GLOBALS_RE.sub("git ", part)
        if part:
            out.append(part)
    return out


def state_command():
    root = os.environ.get("CLAUDE_PLUGIN_ROOT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return (f'python3 "{root}/scripts/odoo_task.py" --project "{odoo_task.project_dir()}" '
            f'--data "{odoo_task.data_dir()}"')


# ------------------------------------------------------------ handlers


def on_session(payload):
    notes, state = odoo_task.active()
    lines = [
        "odoo-dev plugin rules:",
        "- For an Odoo task to implement (spec, ticket, bug, feature), start with /odoo-dev:task. It settles "
        "the functional and technical spec before any code, then plans, builds, verifies and reviews.",
        "- The developer approves the spec and the plan by sending a message that starts with 'approve'.",
        "- Claude never commits, pushes or posts on GitHub; it drafts, the developer publishes.",
        "- A team scope skill (team-*-scope), when installed, is read before any work on that team's modules.",
        f"- State tool (TASK in the odoo-dev skills): {state_command()}",
    ]
    if notes and state.get("phase") != "done":
        lines += ["", "Active odoo-dev task:", odoo_task.describe(notes, state),
                  "Only if the developer's request is about this task, read its notes folder first; "
                  "it is the memory of the task. Otherwise ignore this task."]
    print("\n".join(lines))


def on_prompt(payload):
    prompt = (payload.get("prompt") or "").strip()
    reopen = re.match(r"^reopen\s+(spec|plan)\b", prompt, re.IGNORECASE)
    if not reopen and not re.match(r"^approved?\b(?!\s*\?)", prompt, re.IGNORECASE):
        return
    notes, state = odoo_task.active()
    if not notes:
        return
    if reopen:
        what = reopen.group(1).lower()
        if not odoo_task.reopen(notes, state, what):
            emit({"hookSpecificOutput": {
                "hookEventName": "UserPromptSubmit",
                "additionalContext": f"odoo-dev: the developer asked to reopen the {what}, but the task is in "
                                     f"phase '{state.get('phase')}'. Say so.",
            }})
        emit({"hookSpecificOutput": {
            "hookEventName": "UserPromptSubmit",
            "additionalContext": f"odoo-dev: the developer reopened the {what}. The task is back in phase "
                                 f"'{what}' and Odoo checkouts are read-only again. Update {what}.md with "
                                 f"what changed, then request approval again.",
        }})
    gated = state.get("awaiting")
    if not gated:
        emit({"hookSpecificOutput": {
            "hookEventName": "UserPromptSubmit",
            "additionalContext": f"odoo-dev: the developer wrote 'approve', but nothing is waiting "
                                 f"for approval (phase: {state.get('phase')}). Say so.",
        }})
    new_phase = odoo_task.approve(notes, state)
    nxt = {"plan": "/odoo-dev:plan", "build": "/odoo-dev:build"}.get(new_phase, "")
    emit({"hookSpecificOutput": {
        "hookEventName": "UserPromptSubmit",
        "additionalContext": f"odoo-dev: the developer approved the {gated}. The task is now in "
                             f"phase '{new_phase}'. Apply any correction in their message, then "
                             f"continue with {nxt}.",
    }})


def on_pretool(payload):
    tool = payload.get("tool_name") or ""
    tool_input = payload.get("tool_input") or {}

    if tool == "Bash":
        command = tool_input.get("command") or ""
        parts = split_commands(command)
        for part in parts:
            reading = re.match(r"^(git\s+grep|grep|rg|cat|head|tail|less)\b", part)
            if not reading and (("state.json" in part and STATE_WRITE_RE.search(part)) or SELF_APPROVE_RE.search(part)):
                decide("deny", "odoo-dev: the task state belongs to the developer. Use odoo_task.py "
                               "(request-approval, next); approval comes from the developer's own message.")
        allow_commit = os.environ.get("CLAUDE_PLUGIN_OPTION_ALLOW_GIT_COMMIT", "").lower() in ("1", "true", "yes")
        for part in parts:
            for pattern, what in BASH_DENY:
                if what == "commit" and allow_commit:
                    continue
                if re.search(pattern, part):
                    decide("deny", f"odoo-dev: Claude does not {what}. Leave the change uncommitted and "
                                   "give the developer the command and the drafted message; they run it.")
        return

    if tool not in ("Edit", "Write", "MultiEdit", "NotebookEdit"):
        return
    raw = tool_input.get("file_path") or tool_input.get("notebook_path")
    if not raw:
        return
    path = Path(os.path.expanduser(raw))
    if not path.is_absolute():
        path = Path(payload.get("cwd") or os.getcwd()) / path
    path = path.resolve()

    if path.name == "state.json" and (odoo_task.read_state(path.parent) or {}).get("phase"):
        decide("deny", "odoo-dev: the task state belongs to the developer; it changes through "
                       "odoo_task.py and the developer's 'approve'.")
    written = " ".join(str(tool_input.get(k) or "") for k in ("content", "new_string", "new_source"))
    written += " ".join(str(e.get("new_string") or "") for e in tool_input.get("edits") or [])
    plugin_source = any((d / "odoo_task.py").exists() for d in (path.parent, path.parent.parent / "scripts"))
    if SELF_APPROVE_RE.search(written) and not plugin_source:
        decide("deny", "odoo-dev: approval comes from the developer's own message, not from code.")

    notes, state = odoo_task.active()
    if notes and state.get("phase") in ("spec", "plan"):
        in_notes = path == notes or notes in path.parents
        if not in_notes and in_odoo_checkout(path):
            decide("deny", f"odoo-dev: no code before the gate. Task '{state.get('task')}' is in phase "
                           f"'{state['phase']}'; Odoo checkouts stay read-only until the developer "
                           f"approves the plan. Write notes in {notes} instead.")

    rel = str(path).replace(os.sep, "/")
    if TEST_PATH_RE.search(rel) and path.is_file() and git_tracked(path):
        if tool == "Edit":
            changes = [(tool_input.get("old_string"), tool_input.get("new_string") or "")]
        elif tool == "MultiEdit":
            changes = [(e.get("old_string"), e.get("new_string") or "") for e in tool_input.get("edits") or []]
        elif tool == "Write":
            try:
                changes = [(path.read_text(encoding="utf-8"), tool_input.get("content") or "")]
            except (OSError, UnicodeDecodeError):
                changes = [(None, "")]
        else:
            changes = [(None, "")]
        added = [added_lines(old, new) for old, new in changes]
        if changes and all(a is not None and not any(NEUTER_RE.search(line) for line in a) for a in added):
            return
        decide("ask", f"odoo-dev: this edit changes, removes or disables lines of an existing test "
                      f"({path.name}). Approve only if the behaviour that test checks changed on purpose; "
                      f"otherwise the code should change, not the test.")


def main():
    event = sys.argv[1] if len(sys.argv) > 1 else ""
    try:
        payload = json.load(sys.stdin)
    except ValueError:
        payload = {}
    handler = {"session": on_session, "prompt": on_prompt, "pretool": on_pretool}.get(event)
    if handler:
        try:
            handler(payload)
        except SystemExit:
            raise
        except Exception as exc:  # fail open, but leave a trace
            sys.stderr.write(f"odoo-dev hook error ({event}): {exc}\n")
    sys.exit(0)


if __name__ == "__main__":
    main()
