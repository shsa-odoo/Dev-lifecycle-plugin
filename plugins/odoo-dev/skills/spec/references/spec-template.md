# spec.md template

Write `<notes>/spec.md` in this shape. It must stand on its own: a fresh session, or another developer, builds from it without the conversation. Keep each section as short as the change allows; a tiny change has a few lines per section and drops the ones that do not apply.

```markdown
# Spec: <title>

TL;DR: <two lines: what changes, for whom, how it is proven>
Type: fix | improvement | feature | refactor | performance     Size: tiny | normal | large
Target: <version> (confirmed by the developer), <repo(s)>; dev branch <target>-<short-desc>-<initials>; revision read <repo>@<sha> (+ <sibling>@<sha>)
Odoo skills used: <ref@sha from <notes>/odoo-skills/SOURCE>; stable guard: <applies (rules newer than target) | not needed>

## 1. Goal
What changes, for whom, and why, in 3 to 5 lines.

## 2. Current behaviour
How the code does it today, with file:line anchors. What the developer saw when they tried it.

## 3. Product flow
Before / during / after / backwards / without, and what this change does at each step.

## 4. Functional behaviour
User stories, each with numbered acceptance criteria:
- AC-1: Given <state>, when <action>, then <observable result>.
Exact labels and error messages where they matter.

## 5. Edge cases
| # | Case | Expected behaviour | Proven by |
| E-1 | <case> | <behaviour, never TBD> | <test or scenario name> |

## 6. Technical approach
Chosen: <approach>, because <reason>. Agreed with: <TL name, date | open question Q-n>.
Rejected: <option> - <one line why>, for each.
Extension point: <override / hook / xpath / patch>, at file:line.
Data model and upgrade: <fields, stored or not; upgrade script needed or not>.
Security: <access rows, rules, sudo, routes> or "no change".

## 7. Reuse and size
| Need | Reused from (file:line) | How |
Files to touch: <list>. About <N> lines. Not built: <extras deliberately left out>.

## 8. Consumers to re-check
Overrides, xpaths, JS patches, templates elsewhere that the change can break, and what to check in each.

## 9. House rules
| File (checkout) | Guideline sections | At the target version: applied / adapted (target's form, file:line) / n/a |
Stable policy (`guidelines/stable.md`), if the target is stable.

## 10. Decisions
| # | Decision | Answer | Decided by |

## 11. Open questions
| Q | Question | Owner (PO / TL / ...) | Blocks? | Status |
(From the "For the PO" and "For the TL" sections of questions.md; a blocking open question means the spec cannot be approved.)

## 12. Coverage
Asked or answered by the code: <areas>. Not applicable: <areas, why in a few words>.

## 13. Scope drift
Team scope-note pointers that turned out wrong: note, claim, what the code does (file:line).
```
