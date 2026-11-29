# GOAL: Waitlist sign-up live on the landing page by 2026-10-20 12:00 AEST

Repo: `landing/` (Next.js on Vercel). Email goes out from the company support address only. Times AEST.

**Rules**
- No paid services. Secrets live only in Vercel environment variables, never in git.
- Nothing writes to the production database until G2 passes on a preview deploy.

**Proof: made by the agent on the live site; nobody checks by hand**
- Full-page screenshots from the built-in browser, saved to `proofs/waitlist/`. Retake a 404, error or login page.

**Wiki and skills: before G1, then every 3 h; reframe every 3 h**
- First run `/llm-wiki` on waitlists; check existing skills (`/vercel:nextjs`, `/vercel:vercel-storage`); `skills.md` (`proofs/waitlist/`): skill per G, gaps.
- Gap = a step done ≥ 2× with no skill: propose a skill, or a sub-skill (mode + `references/` file in the skill it specializes); build or update skills only via `/plugin-dev:skill-development`.
- `/llm-wiki unsupervised: ingest this run's new findings, skip if none; update the skills and sub-skills they touch` every 3 h: a recurring `CronCreate` `m */3 * * *` (m not 0 or 30; not `/loop 3h`); `CronDelete` it at Done.
- `/bob reframe the live /goal: proof on disk vs claims, drift; act on its goal matrix` every 3 h: run it once; each run arms the next with a one-shot `CronCreate` 3 h after it ends; `CronDelete` it at Done.

## G1: Form stores each email once, 0 duplicates
- TO-DO: POST `/api/waitlist` validates the email and stores `email, created_at, source` under a unique index.
- NOT TO-DO: No client-side-only validation. No third-party form widget.
- PROOF: `npm test` output: 8+ passed, 0 failed (valid, invalid, duplicate, 10 KB body rejected); 2 identical POSTs via `curl -s -o /dev/null -w '%{http_code}'` return `201` then `409`.
- NOT-PROOF: A Postman screenshot of 1 request. Tests that mock the database.

## G2: Preview deploy passes 3 end-to-end runs
- TO-DO: A Playwright script fills the form on the preview URL, then reads the row back through the admin API.
- NOT TO-DO: No production database on previews.
- PROOF: Playwright report: 3/3 runs passed on the preview URL; each run's row returned by the admin API with the same email and a timestamp.
- NOT-PROOF: A local `npm run dev` run.

## G3: Confirmation email arrives within 60 s
- TO-DO: On sign-up, send the confirmation through the email provider's API.
- NOT TO-DO: No mail to real people during tests; use 2 test inboxes the company owns.
- PROOF: Inbox screenshots for both test addresses showing subject, sender and a receive time ≤ 60 s after the POST time in the server log.
- NOT-PROOF: The provider's "queued" status. A draft.

## G4: Production shows the form and records 1 test sign-up
- TO-DO: Merge to `main`; let Vercel build; submit 1 sign-up with a company test address.
- NOT TO-DO: No manual database edits.
- PROOF: `gh run view` conclusion `success` on the merge commit; full-page production screenshot showing the form; admin API JSON row for the test address with `source=landing`.
- NOT-PROOF: The preview URL. A cached page.

## Done when
G1-G4 PROOFs and `skills.md` (a skill per G) are listed in `proofs/waitlist/README.md`; `git log -- llm-wiki/` shows this run's wiki commits.
