# Upgrading to odoo-dev 2

What changed: `odoo-spec-grill` becomes `/odoo-dev:spec` inside a full cycle (`/odoo-dev:task`), with `ask`, `plan`, `build`, `verify`, `self-review`, `team-setup`, three agents, hooks that enforce the gates, and a test workflow.

Odoo's own skills are no longer mirrored into the plugin. Each task reads them from the developer's local community checkout (`git archive` into the task notes, no network), and a stable guard holds every checkout to its own target version. The hourly GitHub sync is gone.

## For developers

1. Uninstall any separate `odoo-spec-grill` plugin or personal skill: `/odoo-dev:spec` replaces it, and two skills that both claim to run first make Claude pick one at random.
2. Have `python3` (for the hooks) and a community checkout with `origin/master` fetched (for the house rules; `git -C <community> fetch origin master` now and then keeps them current).

## For the repository maintainer, coming from odoo-dev 1

Remove what the new version replaces: `plugins/odoo-dev/skills/odoo-spec-grill`, `plugins/odoo-dev/hooks/session-start.md`, the mirrored `plugins/odoo-dev/skills/odoo-*` folders, `UPSTREAM.lock`, `scripts/sync_odoo_skills.py` and `.github/workflows/sync-odoo-skills.yml`.

## Check before publishing

- `python3 -m unittest discover -s plugins/odoo-dev/tests` (24 tests)
- `claude plugin validate ./plugins/odoo-dev` and `claude plugin validate .`
- From an Odoo checkout, `claude --plugin-dir <repo>/plugins/odoo-dev`, then follow "Check it on a real task" in `plugins/odoo-dev/README.md`.
