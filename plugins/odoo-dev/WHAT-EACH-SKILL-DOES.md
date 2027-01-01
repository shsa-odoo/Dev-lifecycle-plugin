# What each odoo-dev skill does

Think of the plugin as a careful senior developer sitting next to you. It works in this order:

```
spec ──(you: approve)──> plan ──(you: approve)──> build ──> verify ──> self-review ──> done
```

**The big idea:** most rework happens because someone decided too late. So the plugin makes the decisions **before** anyone writes code, while changing your mind only costs a sentence.

**Three things it never does:**
- It never writes code before you approve the spec and the plan.
- It never commits, pushes or posts on GitHub. **You** do that.
- It never runs tests or servers. It gives you the exact command, you run it and tell it what happened.

---

## The main skill

### `/odoo-dev:task`: the starting point
**In one line:** start here for any Odoo work. Paste the task text and it handles the rest.

- It creates a notes folder for the task, **outside** the code, where everything gets written down (spec, plan, questions, review).
- It picks the next step for you, and picks up where you left off if you come back later or after `/clear`.
- `/odoo-dev:task status` tells you where the task stands.

**Example:** `/odoo-dev:task Add a priority star on sale orders` → it starts the spec step.

---

## The steps, in order

### 1. `/odoo-dev:spec`: decide WHAT and HOW
**In one line:** it questions you until the task is clear, both what it does for the user and how it will be built.

- It reads the code first (models, views, security, everything that uses it), so it only asks what the code can't answer.
- It asks you to **try the feature in Odoo yourself**, including the weird cases.
- It asks the big decisions in one picker, then writes the rest in `questions.md` with its **recommended answer already filled in**. You change only what you disagree with and reply `answered`.
- It writes `spec.md`: acceptance criteria in **Given / When / Then** form, plus a table of edge cases.

**Example question:** "If the order is cancelled, should the star stay? A) keep it  B) clear it. Recommended: A."

### 2. `/odoo-dev:ask`: when you don't know the answer
**In one line:** if you write "don't know", it drafts a ready-to-send message for whoever owns that decision.

- Product behaviour question → message to the **PO**.
- Question about how to build it → message to the **Tech Lead**.
- One message per person, short enough to read on a phone. You copy it, send it, and paste the reply back.
- A question marked `Blocks: yes` stops the spec from being approved until it's answered.

### 3. `/odoo-dev:plan`: break the work into pieces
**In one line:** turns the approved spec into a to-do list.

- **Read the top part.** It is in plain words: a "With this change → We ensure" table with the reason for each decision, whether a simpler way exists (a small XML or CSS change, for example), what needs your answer, and the steps with how to check each one.
- **The bottom part is for the build:** the files and the few necessary tests for each step (a "slice"), and how each test would fail without the change.
- It also lists which other code uses what you're changing (to re-check later), which Odoo rules apply to each file, and how to split the commits.

You reply `approve` to start building.

### 4. `/odoo-dev:build`: write the code
**In one line:** writes the code one slice at a time, on a branch in your current checkout.

- Reads the Odoo rules for each file first.
- Writes only the tests that are needed, makes the smallest change that works, and lints only the new lines.
- If the code turns out different from what the plan expected, it **stops and tells you** instead of guessing.

### 5. `/odoo-dev:verify`: prove it works
**In one line:** gives you a checklist to run, then fixes whatever fails.

- The exact test commands, plus one scenario to try per acceptance criterion and edge case.
- You run them and report pass or fail. It fixes failures and records the results in `verify.md`.

### 6. `/odoo-dev:self-review`: review your own change before a human does
**In one line:** reviews your diff the way our reviewers do.

The review order (learn it, reviewers use it too):
1. **Functional:** does it do what the spec says?
2. **Core logic:** does it break with empty data, several records, another company, another language?
3. **Rules:** Odoo's house rules and the team's rules.
4. **Things the diff doesn't show:** translations, upgrade scripts, other code that uses it.
5. **Nits:** naming and comments, last.

It drafts `commit-message.md` and `summary.md` for you. **You** read the diff, commit and push.

---

## The reviewer skill

### `/odoo-dev:plan-a-review`: review a colleague's PR
**In one line:** helps you review **someone else's** PR. (`self-review` is for your own code.)

1. You give it the PR as one `.patch` file (cheapest to read):
   `curl -sL https://github.com/<org>/<repo>/pull/<n>.patch -o ~/pr.patch`
2. It turns the commit message into a requirements list and checks that each one has code and a test.
3. It asks you for the **log note discussion**, the decisions the developer already agreed on with the PO or TL.
4. It reviews in the same order as self-review.
5. It lists the questions **the developer should have asked but didn't**, for you to answer.
6. It asks: *"Should I prep the log note for the developer?"* If yes, it writes `log-note.md`, ready to paste.
7. It writes `review.md`, always in the same format.

It never posts anything. You do.

---

## The setup skill (for team leads)

### `/odoo-dev:team-setup`
**In one line:** a team lead sets up the team's own notes once: functional areas, review rules, checklist, and who answers which questions. After that, every step uses them automatically.

---

## Helpers that run in the background (agents)

You don't call these yourself. The skills call them.

| Agent | Plain words |
| --- | --- |
| `code-mapper` | Finds every place in the code that's related to the change, with `file:line`. Read-only. |
| `spec-checker` | Reads the spec with fresh eyes and points out vague words, missing cases and contradictions. |
| `diff-reviewer` | Reviews a diff it didn't write, so it has no reason to defend it. Used by self-review and plan-a-review. |

---

## Words you'll hear

| Word | Meaning |
| --- | --- |
| **Spec** | The agreed description of what to build and how. |
| **AC (acceptance criterion)** | A testable sentence: *Given* a situation, *When* I do something, *Then* I see a result. |
| **Edge case** | A weird situation: empty list, cancelled order, another company. |
| **Gate** | A stop where you must reply `approve` before the next step can start. |
| **Slice** | A small piece of the work, built and tested on its own. |
| **Log note** | A message in the task's chatter in Odoo. |
| **Stable branch** | A released version (e.g. 17.0): bug fixes only, no new features. Fixes go to the oldest supported branch that has the bug. |

## Cheat sheet

| I want to... | Type |
| --- | --- |
| Start a task | `/odoo-dev:task` + paste the task text |
| Continue a task | `/odoo-dev:task` |
| See where I am | `/odoo-dev:task status` |
| Approve a step | a message starting with `approve` |
| Go back a step | `reopen spec` or `reopen plan` |
| Review my own diff | `/odoo-dev:self-review` |
| Review a colleague's PR | `/odoo-dev:plan-a-review` |
