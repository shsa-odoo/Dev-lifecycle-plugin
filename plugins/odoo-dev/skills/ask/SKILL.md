---
name: ask
description: Draft a ready-to-send message for decisions the developer cannot make alone - to the PO or functional owner for product behaviour, to the tech lead or backend team for an approach - with the context, options, consequences and a recommendation, kept in the task's questions.md with one message per person. Use whenever the developer is unsure of a decision, says "ask the PO", "ask tech", "I don't know" or "don't know" in questions.md, or pastes back an answer to an earlier question.
argument-hint: "[the decision in question, or the answer to paste back]"
---

# Ask: one message per person, ready to send

When a decision belongs to someone else, a guess here becomes a rewrite later. Draft the message for the person who owns the decision, so the developer only has to copy, paste and send it.

## Who owns what

- **Functional (to the PO or functional owner):** what the product does: behaviour in a flow, a corner case, wording, defaults, what is in or out of scope, what existing customers will see.
- **Technical (to the tech lead or backend team):** how it is built: approach, extension point, stable vs master, data model and upgrade script, performance limits, a framework or another team's code.
- Both halves in one decision: split it into one question for each.

Names come from the team scope skill ("Who decides") when one is loaded; otherwise write the role.

## Where it goes

`<notes>/questions.md` (`<notes>` from `TASK status`, see `odoo-dev:task`), in the section for its owner, below the "For you" questions `odoo-dev:spec` wrote. Each section holds **one** message for that person, covering all of their questions, so the developer sends one message per person, not one per question:

````markdown
## For the PO
Message to send (copy it whole):
```
Hi <name or role>, <N> quick decisions on <task, one line>:

<Context: two lines. What the change does and where in the product the questions come up.>

1. <question, answerable in one reply>
   A) <option> → <what the user sees>
   B) <option> → <...>
   My suggestion: A, because <one line>.
2. ...

Blocks: <what waits on these | nothing yet, I'm continuing with the rest>.
```

### Q4 · <topic>
Blocks: yes
Status: open
Answer: (paste the reply here)

### Q7 · <topic>
Blocks: no
Status: open
Answer:

## For the TL
(same shape)
````

Keep the `### Q<n>`, `Blocks:` and `Status:` lines exactly so: `request-approval` reads them and refuses while a question is `Blocks: yes` and `Status: open`. A question blocks when the spec's acceptance criteria or approach cannot be written without its answer.

The message is short enough to read on a phone. No customer names or data, no internal ticket text pasted in, no secrets. For security-sensitive work, describe the technical change only, never how it could be abused.

When you add questions, show the developer the message(s) in a fenced block in the chat too, so they copy cleanly. Then carry on with everything that does not depend on the answers.

## When the answers come back

The developer pastes the reply under `Answer:` (or in the chat) and says so. For each question: set `Status: answered`, keep the answer verbatim with who and when, and apply it to `spec.md` (the decision, the acceptance criteria, the edge cases it settles). If an answer is unclear or contradicts something settled, add one follow-up question to the same section rather than interpreting it.
