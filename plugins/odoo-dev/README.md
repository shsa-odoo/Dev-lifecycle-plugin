# odoo-dev

Spec-first Odoo development with Claude Code. One command runs a task from spec to an uncommitted, tested, reviewed diff, with the developer approving the spec and the plan before any code is written:

```
/odoo-dev:task <paste the spec>

spec ──(developer: approve)──> plan ──(developer: approve)──> build ──> verify ──> review ──> done
```

Why this shape: rework comes from decisions made too late (an unclear spec, an approach nobody agreed, a product edge case nobody tried, a big solution to a small problem). So the plugin settles both halves of the spec, functional and technical, while a change of mind still costs a sentence.

## Requirements

- Claude Code (CLI, desktop or IDE extension). The one-step install below needs version 2.1.275 or later (`claude --version`).
- `python3` on your `PATH`: the hooks that enforce the gates are Python. Without it they silently do nothing.
- Your Odoo checkouts side by side, e.g. `~/odoo/community`, `~/odoo/enterprise`, and `origin/master` fetched in community: Odoo's house rules are read from it, locally. Refresh now and then:
  `git -C ~/odoo/community fetch origin master`
- Start Claude from the folder that holds your checkouts (e.g. `~/odoo`) or from a checkout. Tasks are tracked per start folder.

## Install

```bash
claude plugin install odoo-dev --marketplace shsa-odoo/Dev-lifecycle-plugin
```

Or inside Claude Code:

```
/plugin marketplace add shsa-odoo/Dev-lifecycle-plugin
/plugin install odoo-dev@odoo-team-skills
```

If your organization publishes the plugin on claude.ai, it may already be available in your sessions: check with `/plugin`.

Then restart Claude Code and check: a new session starts with "odoo-dev plugin rules", and `/odoo-dev:task` appears when you type `/odoo`.

**Coming from odoo-spec-grill?** Remove it first: `/odoo-dev:spec` replaces it, and two skills that both say "use first" make Claude pick one at random. `/plugin` lists what you have; uninstall the `odoo-spec-grill` plugin there, or delete a personal copy in `~/.claude/skills/odoo-spec-grill`.

## Configure

Both options are optional. Set them with `claude plugin configure odoo-dev` (or `/plugin`), or at install time with `--config notes_dir=~/odoo/odoo-notes`.

- `notes_dir` (default empty = `odoo-notes/` beside your checkouts, e.g. `~/odoo/odoo-notes`): where each task's `spec.md`, `plan.md`, `questions.md`, `review.md`, `summary.md`, `commit-message.md` go. Must be outside every git checkout, and on your own disk: when Claude runs in a sandbox, use a path shared with your machine, or the notes are lost when the session ends.
- `allow_git_commit` (default off): lets Claude run `git commit`. Push and posting on GitHub stay blocked either way.

**Recommended: tell Claude how you run Odoo.** Claude never runs tests or servers; it writes the exact commands for you. Add a section to your `~/.claude/CLAUDE.md` so those commands are right the first time (python, addons path, database user, a throwaway database, the database and port it must never touch). A template is in `skills/team-setup/template/local-setup.md.tmpl`; `/odoo-dev:team-setup` can fill it with you.

## Update

```bash
claude plugin marketplace update odoo-team-skills
```

Then restart Claude Code. With organization sync, updates arrive on their own.

## Daily use

| You want to | Do |
| --- | --- |
| Start a task | `/odoo-dev:task` and paste the spec text (or a file path). A ticket id or link alone is not enough. |
| Continue later, or after `/clear` | `/odoo-dev:task` (it resumes the active task from its notes) |
| See where a task stands | `/odoo-dev:task status` |
| Answer the questions | Edit `questions.md` in the notes folder: change only the answers you disagree with, write "don't know" where you can't decide, then reply `answered` |
| Send a question to the PO or TL | Copy the message from the "For the PO" / "For the TL" section; paste the reply under `Answer:` and say so |
| Approve the spec or the plan | A message that **starts with** `approve` (you can add corrections after it) |
| Go back after approving | `reopen spec` or `reopen plan` |
| Switch to another task | Tell Claude to close the current one (its notes are kept), then start the new one |
| Review a diff outside a task | `/odoo-dev:self-review` |
| Review a colleague's PR | `/odoo-dev:plan-a-review` with the PR's `.patch` file |
| Finish | Read the diff, commit with `commit-message.md` from the notes, push yourself |

## What is inside

| Part | What it does |
| --- | --- |
| `/odoo-dev:task` | Entry point. Starts or resumes a task, keeps its memory in a notes folder outside the repositories, runs the right phase. |
| `/odoo-dev:spec` | Maps the code and product flow, asks the developer to try the product (including the weird cases), then asks in two rounds: the 1-4 shape decisions in one multiple-choice picker, everything else in one `questions.md` with the recommended answers pre-filled (the developer changes only what they disagree with and replies "answered"). Writes `spec.md` with Given/When/Then criteria and an edge-case table, and has a fresh agent check it. |
| `/odoo-dev:ask` | When the developer doesn't know: adds the question to the "For the PO" or "For the TL" section of `questions.md`, as one copy-paste message per person, and applies the answers when pasted back. A blocking question stops the spec from being approved. |
| `/odoo-dev:plan` | A short plan in plain words first: "With this change → We ensure", simpler ways considered (configuration, XML, CSS), what needs your answer, steps to check. Build details below it: slices, files, the necessary tests (with how each fails without the change), consumers to re-check, guideline sections per file, commit split. |
| `/odoo-dev:build` | On a branch in the current checkout (never a separate worktree), slice by slice: only the necessary tests, smallest change, lint only added lines, targeted test commands for the developer to run, stop when the plan is wrong. |
| `/odoo-dev:verify` | A checklist for the developer to run (test commands, every criterion and edge case, the flow around it, the server log); Claude fixes what they report and records the results. |
| `/odoo-dev:self-review` | Functional → core logic → house and team rules → translations / upgrade / consumers → nits, with an independent reviewer agent; every finding verified; summary and commit message drafted. |
| `/odoo-dev:plan-a-review` | For the reviewer of someone else's PR: reads it as one patch file, rebuilds the spec from the commit messages and checks coverage, asks for the log note decisions, reviews in the same order with `diff-reviewer`, lists the questions the developer should have asked for the reviewer to answer, offers to draft the log note for the developer, and writes `review.md` in a fixed format. Read-only; never posts. |
| `/odoo-dev:team-setup` | With a team lead: builds the `team-<name>` plugin (scope notes per area, team rules, review checklist, who decides) and each developer's local test setup. |
| Agents | `code-mapper` (read-only code map with file:line), `spec-checker` (tests the spec, not the code), `diff-reviewer` (reviews a diff it did not write). |
| Odoo's skills | `odoo-guidelines`, `odoo-web-guidelines`, `odoo-security`, `odoo-git`, `odoo-review`, read from your local community checkout, never fetched: once per task they are extracted (`git archive`) into `<notes>/odoo-skills/` from the target branch, or from `origin/master` when the target branch has no `skills/` folder (every stable branch today). On a stable target, a **stable guard** holds each checkout to its own version: process, security, git and the stable policy apply as written; every API or syntax rule is checked with `git grep` at that checkout's target branch, and the target's form wins (e.g. `_sql_constraints` on 17.0, not master's `models.Constraint`). |

## Rules the plugin enforces (hooks)

Only rules with no exceptions are hooks; everything that is judgement stays in the skills.

- **No code before the gate.** While a task is in `spec` or `plan`, edits to files in an Odoo checkout (a git checkout with `odoo-bin`, an upgrade repository's `migrations/`, or addon manifests near its root) are denied. Notes, other repositories and personal files stay writable.
- **Only the developer moves a gate.** The spec and the plan move on when the developer's own message starts with `approve` (`approve?` does not count). `reopen spec` or `reopen plan` sends the task back. Claude can request approval, never grant it, and cannot call the approval code or edit `state.json`.
- **Blocking questions block.** `request-approval` refuses while `questions.md` holds a question marked `Blocks: yes` and `Status: open`.
- **Existing tests are protected.** An edit that changes or removes lines of a test file tracked by git, or adds a line that disables a test (bare `return`, `skip`, `expectedFailure`), asks the developer. Adding tests passes.
- **The developer publishes.** `git commit`, `git push`, `git worktree add`, history rewrites, `reset --hard`, `clean -f`, `branch -D`, `stash drop|clear` and `gh` commands that post on GitHub (pr, issue, gist, release, repo, `gh api` writes) are denied, also behind git's global options (`git -c … commit`) and inside `bash -c "…"`. (`allow_git_commit` in the plugin settings re-enables `git commit` only.)
- **Finished tasks step aside.** A task that reaches `done` stops being the active one, so it no longer appears in every session.

Limits: a hook sees tool calls, not intent. A shell command that writes a file (`sed -i`, `>`) during the spec phase is not blocked; the skill forbids it. Hooks fail open if Python is missing or the input is unexpected. Requires `python3` on the developer's machine.

**Replacing odoo-spec-grill.** `/odoo-dev:spec` replaces the older `odoo-spec-grill` skill. Uninstall any separate copy (`odoo-spec-grill` plugin or a personal skill of that name): two skills that both say "use first" make Claude pick one at random.

## Troubleshooting

| Symptom | Cause and fix |
| --- | --- |
| "no code before the gate" when Claude edits | The active task is in `spec` or `plan`. Approve it, or close it if the work is unrelated. |
| A session talks about an old task | The task is still active. Tell Claude to close it; finished tasks close on their own. |
| "No active task" in a later session | Claude was started from another folder. Start it from the same folder, or `/odoo-dev:task resume <notes folder>`. |
| `approve` did nothing | The message must start with `approve`, and `approve?` does not count. Also check the task is waiting for approval (`/odoo-dev:task status`). |
| "Blocking questions are still open" | A question in `questions.md` is `Blocks: yes` and `Status: open`. Get the answer, paste it, and say so. |
| Hooks never block anything | `python3` is missing from `PATH`, or the plugin is disabled (`/plugin`). |
| The spec says house rules "unverified" | No community checkout, or `origin/master` was never fetched in it. Fetch it and resume. |
| Claude follows a different spec skill | An old `odoo-spec-grill` is still installed. Remove it (see Install). |

## Uninstall

```bash
claude plugin uninstall odoo-dev
```

Your task notes stay where they are.

## Team plugins

Each team adds `plugins/team-<name>/` to this marketplace with `/odoo-dev:team-setup`. It is used alongside `odoo-dev`; every phase reads it when the task touches the team's modules.

## Check it on a real task (15 minutes)

From an Odoo checkout, with the plugin enabled:

1. `/odoo-dev:task` and paste a small real spec. Expect: findings with `file:line`, a "try it first" message, one multiple-choice picker, then `questions.md` with answers pre-filled.
2. Ask Claude to "just add the field now". Expect: the edit is denied (spec phase).
3. In `questions.md`, write "don't know" as one answer, then reply `answered`. Expect: that question moves to "For the PO" or "For the TL" with a ready-to-send message; if it blocks, `approve` is not requested until it is answered.
4. At the gate, reply `approve`. Expect: the phase moves to plan, then to build after the second `approve`.
5. During build, ask Claude to change an assertion in an existing test. Expect: a permission prompt.
6. Ask Claude to commit. Expect: denied, with the drafted message in `commit-message.md` at the end.

## For maintainers

Try a change before publishing it: `claude --plugin-dir <repo>/plugins/odoo-dev` from an Odoo checkout, then the 15-minute check above. Before merging:

```
python3 -m unittest discover -s plugins/odoo-dev/tests
claude plugin validate ./plugins/odoo-dev
claude plugin validate .
```
