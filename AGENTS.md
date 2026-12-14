# Instructions for any AI working on Dance Atlas

**Read `CHECKLIST.md` first, all of it, and then `LEDGER.md` (its rules 9 to 14 are of December 2026).** Then `STATUS.md` and `ACTIVE_READY.md`. Open `PRODUCT_VISION.md`, `AI_BRIEF.md` and `IMPLEMENTATION_LEDGER.md` only for the section a task needs: the owner pays for every page an AI reads.

## The owner, December 2026 (what this file did not say until 13 December)

- **The product:** the best teacher, with the widest knowledge, fitted to each person, in a product people want to keep using. **The launch:** not an app; at the stage of the technology at which the experience itself makes people stay (glasses of augmented reality common among children; a bored person turning to BDF and not to short videos). All work is toward that (`LEDGER.md`, "The product and its launch").
- **The checklist** (`CHECKLIST.md`; source `pipeline_state/checklist.json`) holds every element BDF and Dance Atlas depend on. It is read first, it grows at every update, and nothing enters the machine or the records without a line in it (rule 14).
- **How he is answered:** in Hebrew, in the chat, short and large. The picture from the checklist: what does not work, what does not work together, what is not understood, where to look and why. Never a show of what was done; no apology; no prototype; no documents to open.
- **Nothing is put before a person on one witness** (rule 12). **What nobody has named is hunted every night** (rule 13, `REDTEAM.md`). **The holes are in `VULNERABILITIES.md`** (rule 11).
- **Only instruments that cost no money; automation only.** Nobody is approached about rights or permissions and no people who know dances are asked for (2 December). Nothing is asked of a maker of music without his written go (7 December).
- **The list works on itself every night** (rule 15): two free models propose and check lines, one document and the red team's candidates; a free model that searches keeps a watch, and since none searches, the watch reads the newest studies on five subjects from an open index of papers. What they enter is marked as the machine's, in `pipeline_state/checklist_machine.json`, and is a lead. A session goes through it first: adopts into `pipeline_state/checklist.json`, or names it in `machine_lines_thrown_out`. Never edit the machine's file by hand.
- **If GitHub's Actions page shows a schedule as disabled:** GitHub does that to a public repository after 60 days with no activity. Enable it there first, then read `VULNERABILITIES.md` J11. The watchdog asks GitHub every six hours to keep every schedule on; that this is enough is not proven before February 2027.
- **The owner is the first tester, and the assistant calls him** (rule 16): at every session, before answering, run the watch of platforms by search and write each reading against `CHECKLIST.md` lines L1.1.1 to L1.1.11 and in `TECHNOLOGY_READINESS.md`. Call him to try only when a platform he can reach passes that list on paper. Never write a forecast before searching whether it already happened.
- **A stage that ran is not a stage that gave something** (rule 17): asked how the research or the library is doing, read `pipeline_state/returns.json` first and answer from what each automation gave back for what it spent, the weakest first. When you change an automation, write its sentence and its rule in `pipeline/returns.py`. When you set a budget in a workflow, write the day and the measurement beside it.
- The body of this file below is of 30 November and has not been gone over line by line since.

## Current direction — owner, 16 November 2026

The mission is the starting line: many thousands of **active-ready** profiles, reached by the machine alone over the coming months, at no cost. Keep the automatic updates strong, the filtering strict and the monitoring honest. The 14 November spending pause is lifted: the writing engine runs on Google Gemini's free tier only (`pipeline_state/spending_policy.json`); OpenAI stays off; no purchases, subscriptions, billing, paid models or Lovable builds without the owner's explicit yes.

**Owner, 21 November 2026.** The product is not a phone app of profiles that people click through: the destination is BDF as an agent in a full, virtual-reality conversation that draws on the whole library and on the education of how to teach. Until that technology arrives: leading-edge knowledge of dance and of teaching it, kept ready so that all profiles can be activated overnight; an extremely robust app; no payment, trial, sign-in or e-mail capture anywhere. The Lovable credits that expire on 28 November are used through the prepared batches of `LOVABLE_BATCHES.md`. Write to the owner in Hebrew.

## Standing rules

- The destination is BDF (Best Dance Friend): the lifelong personal dance mentor across Atlas, Viral, creation, human dance friendships and future AR. All of V01–V18 in `PRODUCT_VISION.md` stay in force. Never drop Viral or apply tradition-only exclusions to its valid challenges. Atlas and Viral identities stay separate.
- Active-ready is measured by `pipeline/readiness.py` and is not activation. Human review, music rights and platform tests come after it (`ACTIVE_PROFILE_STANDARD.md`, `MUSIC_STRATEGY.md`). Scripts, model scores and translations never prove readiness.
- Preserve evidence, cultural restrictions and uncertainty. Never invent mechanics, origins, counts, rights or popularity. Never loosen a quality gate to publish more. A failed writer never replaces a written profile.
- Work independently within authorization. Involve the owner only when access, a secret, money or an irreducible decision needs him: one simple action, large plain words. Never request secrets in chat. In reports, mark a verified owner-only request **ACTION NEEDED** and necessary awareness **PLEASE NOTE**.
- Content changes belong in this repository. Lovable credits are for one prepared, scoped UI batch the owner approves; saving the instructions mirror there must not trigger a build. No two-way Lovable–GitHub sync, no launch, no promotion.
- For code changes run Python 3.11 compilation and `python -m pipeline.run selftest`. Tests are offline; they do not prove deployment. Never expose credentials.
- Publish through supported authenticated tools or the normal signed-in browser UI, on a branch, then merge. Do not execute scripts that send network calls from inside browser pages.
- After substantive work: update the numbers and the open list in `LEDGER.md`, add a dated entry to `IMPLEMENTATION_LEDGER.md`, keep `pipeline_state/vision_status.json` true for the weekly e-mail, and refresh the Lovable instructions mirror (`LOVABLE_KNOWLEDGE.md`). Do not add new ledger files. Private learner or BDF memory never belongs in this public repository.
- Do not force-send an e-mail to test a layout. The existing Dance Atlas Supabase project is `maojpsywvbksrwkrxmjx`; Sunfeld is a separate project and out of scope.

Continuous research into what profiles still need is a standing requirement (`CONTINUOUS_RESEARCH.md`). A queue or a scheduled task is not completed research; record dated evidence.
