---
name: plan
description: Turn an approved Odoo spec into an implementation plan - slices, files, the tests that prove each acceptance criterion, consumers to re-check, house-rule sections per file, commit split - and get it approved. Run through odoo-dev:task after the spec is approved.
---

# Plan: slices you can build and check one at a time

Input: the approved `<notes>/spec.md` (`<notes>` and `TASK` as in `odoo-dev:task`). Repository files are still read-only. Do not re-open decisions the spec settled; if the code proves one wrong, stop and say so (it goes back to the developer as a question, not into the plan silently).

## Steps

1. **Re-read the code at the target revision** for every file the spec names. Things move; the plan cites `file:line` as it is now.
2. **Map the house rules.** Read `odoo-review` from `<notes>/odoo-skills/` (see "Odoo's own skills" in `odoo-dev:spec`) and apply its Map step to the planned files: Python gets imports and naming, `static/` the web guidelines, `tests/` the tests section, security files and controllers `odoo-security`, a stable target `odoo-guidelines/guidelines/stable.md`. Read every mapped section whole now, and add the team scope's rules for the modules in play. On a stable target, pass every version-specific rule through the stable guard for each planned file's checkout, and write the target's form in the plan, not master's.
3. **Slice the change.** Each slice is small enough to review in one sitting, leaves the code working, and has its own tests. Usual order: data model → business logic → views → flows across documents → frontend → upgrade. A tiny change is one slice.
4. **Only the necessary tests.** Not one test per AC and edge case: cover what is critical, the regression the fix closes, the core behaviour of the change, and anything about access rights, multi-company or data integrity. One test may cover several ACs; a cosmetic case or one an existing test already covers gets none. Keep each test simple and straight: reuse the existing class's setup, minimal data, a clear assertion of the behaviour. For each: the test (Python `TransactionCase`/`HttpCase`, Hoot, or a tour only when nothing cheaper catches it), its file, the ACs it covers, and why it would fail without the change. Extend an existing test class before adding a file. Existing tests that will need to change: list each with the reason (the behaviour it checks changes on purpose); the plugin asks the developer before any such edit.
5. **Consumers.** From the spec's section 8, what to re-check in each and in which slice.
6. **Write `<notes>/plan.md`:**

```markdown
# Plan: <title>
Spec: approved <date>. Revision: <repo>@<sha>. Target: <version>.
Branch: <target>-<short-desc>-<initials>, in the current checkout (no separate worktree).

## Slices
### S1 · <name>  (covers AC-1, E-2)
Files: <path> - <what changes>, about <N> lines; ...
Guideline sections: <per file>
Tests: <test name> in <file> - covers <AC> - fails without the change because <...> (or "none: <why>")
Run (by the developer): <the targeted test command>

### S2 · ...

## Existing tests that change
<test> - <why the behaviour it checks changes> (or "none")

## Consumers to re-check
<consumer> - <what to check> - in slice <n>

## Commit split
<one logical change per commit, per odoo-git; usually one per slice or one in total for a fix>

## Size
<N files, about M lines> against the spec's budget. Not built: <from the spec>.

## Risks and open points
<what the plan assumes that the developer should confirm>
```

7. **Gate.** Run `TASK request-approval plan`. Send the branch, the slice list (one line each, with the ACs it covers), the tests and the critical behaviour each guards, existing tests that change, the size against the budget, and the open points. "Reply **approve** to build, or correct any line." Then stop.

After approval, give the fresh-session hint from `odoo-dev:task` step 6.
