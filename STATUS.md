# Dancing Atlas pipeline status
_Generated 2026-11-29T20:14:59Z · pipeline v3.3_

## The starting line
- **Active-ready profiles: 48** · one item short: 80 · two short: 76 · published: 754 · in the atlas: 1451. See ACTIVE_READY.md.
- Writing engine: on. Last research run wrote 58 profiles (2026-11-29).

## Teaching research (for the Best Dance Friend)
- Teachers ranked by learners' words: 725 · method studied: 156 lessons of 142 teachers · research notes with checked quotes: 71 of 80 topics and 29 papers · practices with two or more kinds of evidence: 32. See BDF_TEACHING_SYSTEM.md.

## Catalogue (Supabase)
- Dances: **1652** · with hero video: **1230** · content_ready: 0 · publish gate: 0 · sacred: 0 · UNESCO refs: 23
- Viral challenges: 154

## Catalogue audit
- Retired/merged: 137 · judged: 919 of 1014

## Crawler
- Hero results on file: 1500 · statuses: {'qc_replaced': 254, 'crowd_wisdom_confident': 916, 'qc_failed_pending_recrawl': 222, 'crowd_wisdom_weak': 108}
- Hero QC verdicts: {'pass': 1277, 'fail': 223} (checked 1500)

## Discovery → research → QC
- Candidates: {'researched': 953, 'duplicate_of': 21, 'queued': 670, 'no_sources': 1, 'screened_out': 41}
- Research index: {'researched': 1339, 'no_sources': 77, 'llm_failed': 12}
- Legacy presentation fields complete (not interactive readiness): 307 of 1339 researched
- What classes still lack most (count of researched pages missing it): footwork_with_counts 1241, recordings 1145, images 1000, tempo_or_meter 893, lesson_ladder 864, posture 797, footage 714, arms_and_hands 685
- QC gates: {'reject': 301, 'publish': 765, 'review': 280}
- Active Profile dossiers: 1634; ready for activation: 0; runtime active: 0. See ACTIVE_PROFILE_REPORT.md.
- Editor notes open: 0 · pages with editor-added sources: 6
- Presentation assets: episode packs 762 (0 complete, 9 polished) · translations 9 across 12 languages · teaching playbook from 467 lessons (`ULTIMATE_TEACHER.md`, `MOVIE_PHASE.md`)

## Closest to legacy presentation completeness (for the weekly editor pass: find the missing items, add sources to pipeline_state/sources_extra.json)

- neo-burlesque (17/18): missing footwork_with_counts
- indonesian-dance (16/18): missing footwork_with_counts, recordings
- assamese-folk-dance (15/18): missing footwork_with_counts, recordings, footage
- father-daughter-dance (15/18): missing footwork_with_counts, lesson_ladder, images
- finger-tutting (15/18): missing footwork_with_counts, recordings, images
- georgian-folk-dance (15/18): missing footwork_with_counts, lesson_ladder, recordings
- gnawa (15/18): missing footwork_with_counts, posture, recordings
- hand-jive (15/18): missing footwork_with_counts, lesson_ladder, images
- mitote (15/18): missing footwork_with_counts, tempo_or_meter, recordings
- molly-dance (15/18): missing footwork_with_counts, lesson_ladder, recordings
- oleg (15/18): missing footwork_with_counts, tempo_or_meter, recordings
- partner-dance (15/18): missing lesson_ladder, hooks, recordings
- pungmul (15/18): missing footwork_with_counts, hooks, recordings
- robot (15/18): missing footwork_with_counts, tempo_or_meter, images
- serbian-folk-dance (15/18): missing footwork_with_counts, lesson_ladder, recordings

- Tradition status (schema 5 records): {'living': 1036, 'unknown': 95, 'historical': 75, 'revived': 34} · pages with reference footage links: 526

## Last runs
- **audit** 2026-11-29T17:57:22Z · {"retired_or_merged_total": 137}
- **discover** 2026-11-29T17:57:53Z · {"harvested": 3630, "dup_qid": 117, "already_known": 2209, "dup_name": 137, "not_dance_like": 10, "deferred": 116, "queued_new": 60}
- **research** 2026-11-29T19:34:26Z · {"screened_out_move": 2, "researched_llm_failed": 11, "researched_researched": 58, "researched_no_sources": 1, "llm_calls": 109, "llm_failures": 48, "llm_requests": 61, "llm_unanswered": 0}
- **qc** 2026-11-29T19:38:02Z · {"gate_reject": 10, "gate_publish": 24, "gate_review": 16, "llm_calls": 51, "llm_failures": 0, "llm_requests": 50, "llm_unanswered": 0}
- **hero_qc** 2026-11-29T19:39:12Z · {"videos_fetched": 22, "verdict_pass": 4, "verdict_fail": 7, "evicted_for_recrawl": 5, "replaced": 2, "llm_calls": 17, "llm_failures": 0, "llm_requests": 16, "llm_unanswered": 0}
- **build** 2026-11-29T19:39:55Z · {"retired_by_audit": 122, "new_rejected_hidden": 238, "new_publish": 559, "existing_research_rejected": 63, "existing_reject": 63, "existing_publish": 195, "new_review_hidden": 178, "existing_review": 92}
- **sync** 2026-11-29T20:14:56Z · {"patch_nomatch": 5, "patched": 9, "inserted_review": 15, "inserted_publish": 15, "skipped_reject_new": 6}
- **report** 2026-11-28T19:20:06Z · {"review_items": 555}
