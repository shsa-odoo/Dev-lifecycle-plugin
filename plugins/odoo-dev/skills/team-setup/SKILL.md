---
name: team-setup
description: Set up a team's own Claude scope for Odoo development - a team-<name> plugin in the team marketplace with one scope note per functional area (mapped from the code and verified by the team lead), the team's review rules and checklist, and who answers functional and technical questions - plus each developer's personal local test setup. Use when a team lead says set up my team, create our scope, team plugin, or onboard a team to odoo-dev.
argument-hint: "[team name]"
---

# Team setup: the team's scope for Claude

Odoo's skills give the house rules every team shares. What they cannot know is each team's own world: which modules it owns, where the logic really lives, which flows break, what its reviewers reject. That knowledge becomes a small **team plugin**, `team-<name>`, in the same marketplace as `odoo-dev`. Once merged, every developer of the team gets it, and every `odoo-dev` phase reads it.

You build it **with the team lead**, who knows the team's world; you bring the code mapping. One question per message, with a recommended answer when you have one.

## What gets created

```
plugins/team-<name>/
├── .claude-plugin/plugin.json           used alongside odoo-dev
└── skills/team-<name>-scope/
    ├── SKILL.md                         index: areas, rules, who decides
    ├── scope/<area>.md                  one map per functional area
    ├── rules.md                         what the team's reviewers enforce
    └── review-checklist.md              the team's review order and checks
```

Templates are in `${CLAUDE_PLUGIN_ROOT}/skills/team-setup/template/`. Each developer's local test setup is personal and goes in their own `~/.claude/CLAUDE.md`, not in the team plugin (step 7).

## Steps

1. **Where.** Ask for the local clone of the team marketplace repository (the one whose `.claude-plugin/marketplace.json` lists `odoo-dev`) and the Odoo checkouts. Check both exist. Work on a new branch in the marketplace clone (`git switch -c team-<name>-scope`); never on main.
2. **Team.** Ask, one at a time: the team name (kebab-case, e.g. `website`), the modules it owns (offer your guesses from the checkouts as a multi-select), how those modules group into 2-6 functional areas (propose a grouping), the owner of the notes, and who answers functional questions (PO) and technical ones (tech lead).
3. **Map each area.** For each area, run the `odoo-dev:code-mapper` agent on its modules, then draft `scope/<area>.md` from the template: what it does, key models and where the logic is, entry points, main flows, invariants, extension points, tests. Every pointer has `file:line` and comes from the mapper's report, never from memory. Fill only what the code shows.
4. **Verify with the team lead.** Show each area note in turn. Ask: what is wrong, what is missing, and the **gotchas**: what newcomers get wrong here, what reviewers keep catching. Their answers go in the note as they give them. A note is a map: five accurate pointers beat thirty guessed ones; keep each note under about 80 lines.
5. **Team rules.** Ask one at a time, each with examples to choose from:
   - What do your reviewers reject most often? (the top 3-5)
   - Which scenarios must every change in your modules consider? (for example translations and translated URLs, right-to-left, mobile, existing data and already-placed snippets, multi-website, multi-company, upgrade)
   - What must never be done in your modules? (for example patching a given component, touching another team's files without asking)
   - Test conventions: which kind of test for what, tags, tours or not.
   Write `rules.md`: one line per rule with its reason, only what the code alone would not tell Claude. If a rule duplicates an Odoo guideline, drop it.
6. **Review checklist.** Ask how the TL reviews (the order, the important files first, the checks they always run) and fill `review-checklist.md`. The default order is functional, core logic, team rules, scenarios the diff never shows, nits.
7. **Each developer's local setup.** Offer to write the developer's personal `~/.claude/CLAUDE.md` section from `template/local-setup.md.tmpl`: checkouts, Python command and version, database user (password in `~/.pgpass`, never in the file), their own database and port that must never be touched, test commands, quirks. Ask before writing to their home directory, and show the diff.
8. **Register and check.** Add the plugin to `.claude-plugin/marketplace.json`:
   `{ "name": "team-<name>", "source": "./plugins/team-<name>", "description": "<team> team scope for Odoo development" }`.
   Run `claude plugin validate ./plugins/team-<name>` and `claude plugin validate .` from the marketplace clone, and fix what they report.
9. **Try it.** Load it for a quick test without publishing: `claude --plugin-dir ./plugins/team-<name>` from the Odoo checkout, then ask a question about one area ("where is <flow> handled?") and check the answer uses the note and verifies it in the code.
10. **Hand over.** The TL commits and opens the pull request themselves (you never commit or push). Draft the commit message: `[ADD] team-<name>: scope notes, rules and review checklist`. Once merged, the organization admin turns the plugin on for the team's members on claude.ai, and it loads in their Claude Code sessions (signed in with their claude.ai account) as `team-<name>@synced`. Until then, developers can try it with `claude --plugin-dir`.

## Keeping it alive

- Scope drift reported by `odoo-dev` tasks goes to the note's owner, who fixes the note in a small PR.
- Review the notes every three months, and after a major Odoo or model release: instructions written for one version can mislead the next.
- When a reviewer catches the same thing twice, it becomes a line in `rules.md` or a gotcha in the area's note.
