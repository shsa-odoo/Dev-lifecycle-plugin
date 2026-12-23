# Coverage map

A checklist of areas, not a questionnaire. Ask only what is unsettled and relevant; an area the code answers, or that does not apply, counts as covered. Write which were not applicable, and why in a few words, in `spec.md`.

## Functional (ask first)

- **Purpose:** why the business needs it; what users do today without it. A label change or a behaviour change?
- **Actors:** who triggers it, who sees the result; which groups; portal users; public visitors; users of another company.
- **Entry points:** every way a record reaches this code: form, list multi-edit, import, duplicate (`copy`), RPC/API, cron, incoming mail, website/portal, POS, mobile. Each behaves the same or is explicitly excluded.
- **Flow position:** the step of the flow it applies at, and what it changes in the steps after.
- **States:** which states allow it; what cancel, reset to draft, lock, archive and unarchive do to it.
- **Reverse flows:** returns, refunds, credit notes, reversals, cancellations: carried over, recomputed, or ignored?
- **Downstream documents:** copied to the delivery, invoice, journal entry, purchase order, task? Shown on the PDF, portal, email?
- **Configuration:** settings and `group_*` toggles that change it; default for new and for existing databases.
- **Optional apps:** behaviour with and without the related apps; where a bridge module goes.
- **Existing data:** existing records (backfill?), archived records, missing related records, empty and zero values.
- **Multi-company:** shared records, `check_company`, a user switching company mid-flow.
- **Multi-currency:** rounding, which rate date, company vs document currency.
- **Languages and translations:** translated fields and labels, translated URLs (website), right-to-left layouts, a partner in another language receiving the email or report.
- **Dates and timezones:** date vs datetime, user timezone vs UTC, period boundaries, lock dates.
- **Units and precision:** units of measure, decimal precision.
- **Localization:** country rules (taxes, e-invoicing, fiscal reports) it could affect.
- **Notifications:** chatter, activities, emails, followers.
- **Reporting:** filters, group-by, pivot and graph, exports.
- **Volumes:** how many records; how fast it must be.
- **UX:** where it appears, labels, help text, exact error wording, list / kanban / mobile. Look and feel is settled with a sketch, not by talking.
- **Website and frontend** (when it applies): snippets already placed on existing pages, edit mode vs public view, mobile, assets.
- **Acceptance:** for each user story, Given / When / Then. These become the tests.
- **Out of scope:** what this change deliberately does not do.

## Reuse and size (after the functional ones)

Walk the reuse ladder; stop at the first rung that fully works:

1. **No code:** a setting, server action, automation rule or report option already does it.
2. **Odoo has it:** an existing field, widget, mixin or flow; reuse it the way the surrounding code does.
3. **Extend what exists:** an xpath, an override of a hook method that calls `super()`, a related or computed field.
4. **Only then new code:** the minimum that meets every acceptance criterion, in the module's own patterns.

Then the size: the files to touch, every new model / field / method / view / JS file and why nothing existing does, a rough line budget per file, and what is **not built** (options, settings, "generic for later").

Small never means cutting what Odoo needs to be correct: access rights and record rules, multi-company checks, translatable strings, a migration for existing data, the tests, security at trust boundaries, accessibility. On a stable branch, small also means no refactoring around the fix.

## Technical (after reuse and size)

- **Approach:** two or three options with trade-offs; the recommendation; agreed with the tech lead?
- **Branch policy:** on stable, no stored field added / removed / retyped, no signature change others patch, no reworded translatable source term unless the wording is the bug, code that works on a database whose XML was not updated. Otherwise it goes to master.
- **Placement:** existing, new or bridge module; community vs enterprise; `depends`.
- **Data model:** fields, stored vs computed, indexes and constraints in this version's form, `_order` ending on a unique field, `company_id` / `check_company`.
- **Upgrade:** does stored data change shape? Then an upgrade script (upgrade repository) is part of the work: say so now.
- **Extension points and consumers:** the override or hook; every override, xpath, `patch()`, `t-inherit` and template found in recon that the change could break, in community, enterprise and custom code.
- **Security:** access rows and rules for new models, field `groups`, every `sudo()` justified, public (RPC-callable) methods, controller `auth`, CSRF.
- **Performance:** no ORM calls in a loop over records, prefetch, `_read_group`, cron batch sizes.
- **Frontend:** Owl component vs `patch()`, assets bundle, batched RPCs.
- **Concurrency:** two users at once, cron vs user, no `cr.commit()`.
- **Tests:** only the necessary ones: the regression test that fails without the fix and the critical behaviour (access, multi-company, data integrity); the class and tags; Hoot tests for JS; a tour only when nothing cheaper catches it.
- **Rollout:** module update needed, translations to export, demo data, release note.

## Product flows (hints; verify each in the code)

| App | Main flow | Usual side doors |
| --- | --- | --- |
| Sales | quotation → sent → confirmed → delivery → invoice → payment | online signature/payment, upsell, down payments, pricelists, discounts |
| Purchase | RFQ → PO → receipt → vendor bill → payment | 3-way matching, agreements, dropship |
| Inventory | receipt / delivery / internal → validate → valuation | backorders, lots/serials, returns, multi-step routes, scrap |
| Accounting | draft → posted → reconciled / paid | lock dates, credit notes, reversals, multi-currency, fiscal positions |
| CRM | lead → opportunity → won/lost → quotation | assignment, merge, mail gateway |
| Website / eCommerce | browse → cart → checkout → payment → order | public vs portal user, pricelist per website, multi-website, translated pages |
| POS | open session → orders → payments → close → accounting | offline mode, refunds, loyalty |
| Manufacturing | MO → reserve → produce → done | work orders, by-products, subcontracting |
| Project / Timesheets | task → timesheet → invoice (if billable) | stages, recurring tasks, portal sharing |
| HR / Time off | request → approval → effect | approval chains, allocations, calendars |
