---
name: plan
description: Turn an approved Odoo spec into an implementation plan a developer can read in two minutes - what changes and why in plain words, simpler ways considered, steps to check - with the build details (slices, files, necessary tests, consumers to re-check, house-rule sections, commit split) below, and get it approved. Run through odoo-dev:task after the spec is approved.
---

# Plan: slices you can build and check one at a time

Input: the approved `<notes>/spec.md` (`<notes>` and `TASK` as in `odoo-dev:task`). Repository files are still read-only. Do not re-open decisions the spec settled; if the code proves one wrong, stop and say so (it goes back to the developer as a question, not into the plan silently).

## Steps

1. **Re-read the code at the target revision** for every file the spec names. Things move; the plan cites `file:line` as it is now.
2. **Map the house rules.** Read `odoo-review` from `<notes>/odoo-skills/` (see "Odoo's own skills" in `odoo-dev:spec`) and apply its Map step to the planned files: Python gets imports and naming, `static/` the web guidelines, `tests/` the tests section, security files and controllers `odoo-security`, a stable target `odoo-guidelines/guidelines/stable.md`. Read every mapped section whole now, and add the team scope's rules for the modules in play. On a stable target, pass every version-specific rule through the stable guard for each planned file's checkout, and write the target's form in the plan, not master's.
3. **Slice the change.** Each slice is small enough to review in one sitting, leaves the code working, and has its own tests. Usual order: data model → business logic → views → flows across documents → frontend → upgrade. A tiny change is one slice.
4. **Only the necessary tests.** Not one test per AC and edge case: cover what is critical, the regression the fix closes, the core behaviour of the change, and anything about access rights, multi-company or data integrity. One test may cover several ACs; a cosmetic case or one an existing test already covers gets none. Keep each test simple and straight: reuse the existing class's setup, minimal data, a clear assertion of the behaviour. For each: the test (Python `TransactionCase`/`HttpCase`, Hoot, or a tour only when nothing cheaper catches it), its file, the behaviour it guards, and why it would fail without the change. Extend an existing test class before adding a file. **One flow, one test:** a test that walks the same flow as another test (new or existing) plus a few extra steps or assertions is not a new test: append those steps and assertions to that test. Cases that differ only by an input value (a state, a company, a field value) go in one test with a loop and `subTest`. A new test needs a different setup or a different flow. Example: `test_confirm` confirms an order; a planned `test_confirm_then_invoice` would repeat it, so the invoice steps go at the end of `test_confirm` instead. Existing tests that will need to change: list each with the reason (the behaviour it checks changes on purpose); the plugin asks the developer before any such edit.
5. **Consumers.** From the spec's section 8, what to re-check in each and in which slice.
6. **Look for a simpler way.** Before writing, check whether a smaller change gives the same result: existing configuration or an existing helper, a small XML/view change, CSS/SCSS only, or leaving out one costly part. List only options that fit this change, each with what it can and cannot do. If one beats the spec's approach, do not switch silently: recommend it under "Need your answer".
7. **Write `<notes>/plan.md`** in two parts. Part 1 is for the developer who approves it: readable in about two minutes, without opening `spec.md`. Part 2 is for the build.
   - Plain words and short sentences; one idea per bullet or table cell. Explain a technical term the first time, or leave it for part 2.
   - No `AC-n` or `E-n` codes anywhere in the plan: write the behaviour itself ("a double-click sends once", not "E-8"). Before the gate, check that every criterion and edge case of the spec is delivered by a slice, and put any that is not under "Need your answer".
   - Part 1 has no line numbers, function names or guideline sections; those go in part 2.
   - Every "With this change" row gives the reason for a decision, not a list of files. Keep to the rows that matter, about 3 to 7.
   - A tiny change keeps the same headings with a line or two each; drop the empty ones.

```markdown
# Plan: <title>

**Goal:** <two lines: what the user sees or can do after this change>

## What changes and why
| With this change | → We ensure |
|---|---|
| <what we do, in plain words> | → <what the user gets, or the problem it avoids> |

## Can it be done more simply?
| Option | Good | Not good | Verdict |
|---|---|---|---|
| <e.g. CSS only> | <...> | <...> | ❌ / 🤔 / ✅ chosen |

## Need your answer
- <question, in one line> (<who decides>). My suggestion: <answer>. (or "nothing")

## Steps
1. **<step name>**: <what works once it is done>
   Check it: <what to click, and what you should see>

## Size
<N files, about M lines> against the spec's budget. Not built: <from the spec>.

---

# Details for the build
Spec: approved <date>. Revision: <repo>@<sha>. Target: <version>.
Branch: <target>-<short-desc>-<initials>, in the current checkout (no separate worktree).

## S1 · <step name>
Files:
- <path:line> - <what changes>, about <N> lines
Guideline sections: <per file>
Tests: <test name> in <file> - guards <behaviour> - fails without the change because <...> (or "none: <why>")
Run (by the developer): <the targeted test command>

## S2 · ...

## Existing tests that change
<test> - <why the behaviour it checks changes> (or "none")

## Consumers to re-check
<consumer> - <what to check> - in slice <n>

## Commit split
<one logical change per commit, per odoo-git; usually one per slice or one in total for a fix>
```

8. **Gate.** Run `TASK request-approval plan`. Send the plan's path, the goal, the "With this change → We ensure" table, the chosen option with the closest simpler one, the steps (one line each), existing tests that change, the size against the budget, and what needs their answer. Same plain words as part 1. "Reply **approve** to build, or correct any line." Then stop.

After approval, give the fresh-session hint from `odoo-dev:task` step 6.
