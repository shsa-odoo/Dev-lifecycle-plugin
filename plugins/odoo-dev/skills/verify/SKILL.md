---
name: verify
description: Verify a built Odoo change against its spec - hand the developer the exact test commands and a scenario checklist for every acceptance criterion and edge case, let them run it, then fix what fails and record pass, fail or blocked with their evidence. Claude does not run tests or servers. Run through odoo-dev:task after the build.
---

# Verify: the developer runs it, you keep the record

Input: `spec.md`, `plan.md`, `build.md` in `<notes>` (`<notes>` and `TASK` as in `odoo-dev:task`). The question is not "do the tests pass" but "does the product now do what the spec says, in every case it lists".

You do not run tests, install modules or start servers: the developer does. Your job is to make their check fast and complete, and to act on what they report.

## Steps

1. **Checklist.** Write `<notes>/verify.md`:
   - the exact test commands from `build.md` (targeted, never whole suites);
   - for each AC and each edge-case row of `spec.md`: the steps to do on their dev database and the expected result;
   - one walk of the product flow of spec section 3 with one reverse step (cancel, refund or return) and one "without" case: this is where functional testers find what specs missed;
   - "check the server log for tracebacks and warnings".
2. **Hand over** the checklist in a compact message and stop. Ask them to reply with what failed (with the traceback or what they saw), or "all pass".
3. **Fix loop.** A failure caused by the change: fix it (`odoo-dev:build` rules) and say exactly what to re-run. At most two loops, then stop and report what still fails.
4. **Record** their results in `verify.md`:

```markdown
| Check | Result | Evidence |
| AC-1 | pass | developer: test_x green; scenario seen as expected |
| E-3 | blocked | needs <what> |
Tests run by the developer: <commands and results>. Log: <clean | warnings reported>.
```

Then `TASK next` and continue with `odoo-dev:self-review`.
