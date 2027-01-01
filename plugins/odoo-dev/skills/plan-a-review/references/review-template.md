# Review template

`review.md` always has these sections, in this order. An empty section says "none". Findings use the same block as `odoo-dev:diff-reviewer`, so they can be copied as they are.

````markdown
# Review: <PR title>
PR: <link, or patch file path> · Target: <branch> · Commits: <n> · Files: <n> (+<added> −<removed>)
Reviewed: <YYYY-MM-DD> · House rules: <SOURCE ref | not checked> · Team rules: <team | none>
Verdict: <Approve | Approve with nits | Request changes | Blocked on answers>

## 1. Summary
<3 lines at most: what the PR does, whether it does it, the one thing to fix first.>

## 2. Spec coverage
| R | Requirement | Source | Code | Test | Status |
| --- | --- | --- | --- | --- | --- |
| R1 | <requirement> | commit <sha> / log note / reviewer answer | file:line | test name or "none" | covered / partial / missing / unclaimed |

## 3. Decisions taken into account
- <decision>: <who decided, where: log note of <date> | reviewer answer Q<n>>

## 4. Findings
Most severe first. Functional, logic, security and missing-upgrade findings are blocking; the rest are non-blocking unless the reviewer says otherwise.

### <n>. <short title> · <functional | logic | rule | scenario | nit> · <blocking | non-blocking> · <file>:<line>
Current code: <the few lines as they are now>
Problem it has: <what goes wrong, for whom, and when, in one or two simple sentences>
Suggested fix: <the change, with a short snippet when it helps>
Source: <rule section, sibling code compared, requirement R<n>, or "judgement">

## 5. Questions the developer should have asked
| Q | Question | Answer | Who answered | Effect on this review |
| --- | --- | --- | --- | --- |
| Q1 | <question, file:line> | <answer> | reviewer / ask dev | <finding n created, confirmed or dropped | none> |

## 6. Commit messages
| Commit | Header (`[TAG] module: summary`, ≤ 72) | Body says why | Trailer | Verdict |
| --- | --- | --- | --- | --- |

## 7. Dropped findings
- <title> (<file:line>): <why dropped, one line>

## 8. Outside this PR
- <defect the PR did not cause>: <where, how to reproduce, oldest branch that has it>

## 9. Not checked
<what this review did not cover: runtime behaviour, a module not installed, a rule file missing, ...>
````
