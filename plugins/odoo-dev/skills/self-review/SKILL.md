---
name: self-review
description: Review an Odoo change before a human does - functional first, then core logic, then house rules and team rules, then nits - in a fresh context against the spec, verify every finding before acting, fix what the change caused, and hand over the summary and the drafted commit message. Run through odoo-dev:task after verify, or on any uncommitted Odoo diff when asked to self-review.
---

# Self-review: the reviewer's order, before the reviewer

The order is the one our reviewers use, because a functional problem makes every later comment moot:

1. **Functional:** does the diff do what `spec.md` says, for every AC and edge case? Side effects on the flows around it?
2. **Core logic:** correctness of the important files first (models, flows, security, performance): empty and multi-record sets, multi-company, archived records, other languages, concurrent users, portal and public users where they apply; queries in loops. New code that has a sibling doing the same job (another route, service call or provider method): compare decorators, guards, billing, call tracking, timeouts and retries, and response shape with that sibling; each unexplained difference is a finding.
3. **Rules:** Odoo's `odoo-review` from `<notes>/odoo-skills/` on the diff (it dispatches each file to its `odoo-guidelines`, `odoo-web-guidelines` and `odoo-security` sections), `odoo-guidelines/guidelines/stable.md` and the stable guard on a stable branch (a rule is a finding only in the form that exists at that checkout's target branch), and the team scope's rules and review checklist.
4. **Scenarios the diff never shows:** translations (new strings wrapped and exported), upgrade (does stored data change? is the upgrade script there?), consumers from the spec's section 8, existing data and already-placed snippets for website changes.
5. **Nits:** naming, comments, commit split and messages, last.

## Steps

1. **Range:** `git diff <merge base>` plus untracked files, in each repository the task touched.
2. **Independent pass.** Run the `odoo-dev:diff-reviewer` agent with the paths of `spec.md`, the diff range, and the target branch of each checkout, and the absolute paths of the rule files: `<notes>/odoo-skills/odoo-review/SKILL.md` and its `SOURCE`, the guideline sections `plan.md` maps, and the team scope's `rules.md` and `review-checklist.md` if any. The agent cannot load skills, so without these paths it reviews rules from memory. It has not seen the build, so it does not defend it. Do your own pass in the order above at the same time.
3. **Verify every finding** before acting on it, yours and the agent's: read the code again, check the cited rule really says so; when only a run can tell, ask the developer to reproduce it. Keep what is confirmed or likely; drop the rest and say why in one line. You wrote this code, so you lean towards dropping the agent's findings: drop a functional or security finding only with evidence (the line, the test, the rule text), and list every dropped finding in `review.md` so the developer sees it. A reviewer asked to find problems always finds something; fixing everything adds abstraction and tests for cases that cannot happen.
4. **Fix loop.** Fix confirmed findings the change causes; tell the developer which tests and scenarios to re-run. At most two loops. A real defect the change does not cause is not fixed here: list it with where, how to reproduce, and the oldest branch that has it.
5. **Security-sensitive?** If the change fixes or touches what a user may read or do beyond their rights: everything that can leave the machine (commit messages, PR text, branch and test names, comments) names the technical change only, never who could do what or how; no "leak", "exploit", "bypass", "vulnerability", "attacker". Details stay in `<notes>` under a `SECURITY-SENSITIVE: do not publish` line. Publishing follows Odoo's security process.

## Hand-off

- `<notes>/review.md`: the findings kept, each in plain words as **Current code** (the lines, with file:line), **Problem it has** (what goes wrong, for whom, when), **Suggested fix** (or why it stays); the ones dropped and why; defects found outside the change.
- `<notes>/commit-message.md`: per `odoo-git`, one message per commit of the plan's split: `[TAG] module: summary` under 72 characters, blank line, a why-first body wrapped at 72, the task reference trailer the developer gives (never invent one).
- `<notes>/summary.md`: per AC, what was built and how it was proven; tests added; acceptance results; findings left open; files changed per repository; what the reviewer should look at first.

Run `TASK next` (the task is done), then end with: the summary path, the files changed, what is left open, and that the developer reads the diff, commits with `commit-message.md` and pushes themselves.
