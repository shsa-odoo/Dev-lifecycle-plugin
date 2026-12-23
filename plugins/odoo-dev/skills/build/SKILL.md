---
name: build
description: Implement an approved Odoo plan slice by slice on a branch in the current checkout - read the mapped guideline sections first, write only the necessary tests, lint only the lines added, stop when the code contradicts the plan, leave running tests to the developer, never commit. Run through odoo-dev:task once the plan is approved.
---

# Build: one slice at a time

Input: `<notes>/spec.md` and the approved `<notes>/plan.md` (`<notes>` and `TASK` as in `odoo-dev:task`). Implement the plan; do not re-plan.

## Before the first slice

- Read `spec.md` and `plan.md` whole, and every guideline section `plan.md` maps, whole. List them in `build.md` under "Guidelines read".
- **Branch.** Check each checkout the plan touches: current branch and `git status` (anything already uncommitted is the developer's, never touch it). Unless it is already on the task branch, ask once and wait:
  `Create branch <target>-<short-desc>-<initials> from <target> in <checkout>? Reply "yes" and I create it here, or create it yourself.`
  On yes: `git -C <checkout> switch -c <branch> <target>` in that same checkout. **Never** a separate git worktree (no `git worktree add`, no worktree isolation), and never switch branches while there are uncommitted changes the developer has not agreed to carry.
- **Test commands.** For the developer to run. Take the exact command from the team scope skill or the developer's `CLAUDE.md` (database user, Python environment, addons paths). If neither has it, write it with placeholders and suggest they add theirs to `CLAUDE.md`.

## Each slice

1. **Tests.** Write only the tests the plan lists for this slice, simple and straight; nothing extra.
2. **Code.** The smallest change that makes them pass, following the plan's files and the mapped sections. In a stable version, follow the existing file's style, and write only APIs and syntax that exist at that checkout's target branch (the stable guard in `odoo-dev:spec`; when `plan.md` names the target's form, use it); in master, the guidelines apply to the lines you add. Do not restyle code you are not otherwise changing. Before writing any new helper, field, method or widget, `git grep` for an existing one.
3. **Commands for the developer.** The targeted test command for the slice's tests and the existing tests of the code you touched (`--test-tags /module:TestClass.test_method`, never whole suites; for Hoot, the test file filter). Do not run them.
4. **Lint the lines you added** (not whole files): `ruff check <changed files>` and `ruff format --range` for Python; `ODOO_ESLINT_DIFF=1 npx eslint <changed files>` for JS, from the repository root. Fix what they report on your lines only.
5. **Check the slice against the plan:** files outside the plan, or well over the line budget, mean the plan missed something. Stop and tell the developer before growing the scope.
6. **Show the developer** the slice in a few lines (files, what changed, tests and the command to run them) and continue unless they stop you. The developer reads every line before it is committed; keep slices small enough for that.

## Rules

- **Existing tests:** change one only when the plan lists it with a reason. The plugin asks the developer before any edit that changes or removes test lines; never work around it by deleting and recreating a file.
- **Plan wrong?** When an item contradicts the code, stop at that item, write why in `build.md`, tell the developer, and continue only with the items that do not depend on it.
- **Never cut:** access rights and record rules, multi-company checks, translatable strings, upgrade scripts the spec requires, security at trust boundaries.
- **Owl 3 / Odoo 20+:** read Owl's own guide for LLMs before writing Owl code, if the checkout or the guidelines point to it; where it and the code disagree, follow the code.

## End

Write `<notes>/build.md`: slices done, files changed (`git status --short` per repository), deviations from the plan and why, tests added with the critical behaviour each guards and the commands to run them, guideline sections read. Then `TASK next` and continue with `odoo-dev:verify`.
