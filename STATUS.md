# Dancing Atlas pipeline status
_Generated 2026-12-01T01:19:42Z · pipeline v3.3_

## The starting line
- **Active-ready profiles: 70** · one item short: 103 · two short: 76 · published: 787 · in the atlas: 1471. See ACTIVE_READY.md.
- Writing engine: on. Last research run wrote 56 profiles (2026-11-30).

## Teaching research (for the Best Dance Friend)
- Teachers ranked by learners' words: 810 · method studied: 177 lessons of 163 teachers · research notes with checked quotes: 77 of 90 topics and 30 papers · practices with two or more kinds of evidence: 34. See BDF_TEACHING_SYSTEM.md.

## Catalogue (Supabase)
- Dances: **1683** · with hero video: **1239** · content_ready: 0 · publish gate: 0 · sacred: 0 · UNESCO refs: 23
- Viral challenges: 154

## Catalogue audit
- Retired/merged: 137 · judged: 919 of 1014

## Crawler
- Hero results on file: 1504 · statuses: {'qc_replaced': 267, 'crowd_wisdom_confident': 949, 'qc_failed_pending_recrawl': 177, 'crowd_wisdom_weak': 110, 'restored': 1}
- Hero QC verdicts: {'pass': 1327, 'fail': 177} (checked 1504)

## Discovery → research → QC
- Candidates: {'researched': 979, 'duplicate_of': 21, 'queued': 703, 'no_sources': 2, 'screened_out': 41}
- Research index: {'researched': 1388, 'no_sources': 78, 'llm_failed': 15}
- Legacy presentation fields complete (not interactive readiness): 332 of 1388 researched
- What classes still lack most (count of researched pages missing it): footwork_with_counts 1284, recordings 1189, images 1026, tempo_or_meter 917, lesson_ladder 888, posture 810, footage 727, arms_and_hands 693
- QC gates: {'reject': 305, 'publish': 798, 'review': 292}
- Active Profile dossiers: 1654; ready for activation: 0; runtime active: 0. See ACTIVE_PROFILE_REPORT.md.
- Editor notes open: 0 · pages with editor-added sources: 6
- Presentation assets: episode packs 795 (0 complete, 8 polished) · translations 6 across 12 languages · teaching playbook from 492 lessons (`ULTIMATE_TEACHER.md`, `MOVIE_PHASE.md`)

## Closest to legacy presentation completeness (for the weekly editor pass: find the missing items, add sources to pipeline_state/sources_extra.json)

- neo-burlesque (17/18): missing footwork_with_counts
- bachata (16/18): missing lesson_ladder, images
- indonesian-dance (16/18): missing footwork_with_counts, recordings
- assamese-folk-dance (15/18): missing footwork_with_counts, recordings, footage
- father-daughter-dance (15/18): missing footwork_with_counts, lesson_ladder, images
- finger-tutting (15/18): missing footwork_with_counts, recordings, images
- georgian-folk-dance (15/18): missing footwork_with_counts, lesson_ladder, recordings
- gnawa (15/18): missing footwork_with_counts, posture, recordings
- hand-jive (15/18): missing footwork_with_counts, lesson_ladder, images
- latin-dance (15/18): missing footwork_with_counts, lesson_ladder, recordings
- mitote (15/18): missing footwork_with_counts, tempo_or_meter, recordings
- molly-dance (15/18): missing footwork_with_counts, lesson_ladder, recordings
- oleg (15/18): missing footwork_with_counts, tempo_or_meter, recordings
- partner-dance (15/18): missing lesson_ladder, hooks, recordings
- pungmul (15/18): missing footwork_with_counts, hooks, recordings

- Tradition status (schema 5 records): {'living': 1102, 'unknown': 95, 'historical': 79, 'revived': 34} · pages with reference footage links: 562

## Last runs
- **audit** 2026-11-30T22:41:51Z · {"retired_or_merged_total": 137}
- **discover** 2026-11-30T22:42:26Z · {"harvested": 3630, "already_known": 2269, "dup_qid": 117, "dup_name": 137, "not_dance_like": 10, "deferred": 56, "queued_new": 60}
- **research** 2026-11-30T23:36:24Z · {"researched_researched": 56, "researched_llm_failed": 13, "researched_no_sources": 1, "llm_calls": 96, "llm_failures": 34, "llm_requests": 62, "llm_unanswered": 0}
- **qc** 2026-11-30T23:46:12Z · {"restriction_open": 40, "tradition_read": 21, "tradition_unknown": 9, "gate_publish": 73, "gate_review": 12, "gate_reject": 4, "llm_calls": 187, "llm_failures": 0, "llm_requests": 184, "llm_unanswered": 0}
- **hero_qc** 2026-12-01T00:03:00Z · {"new_video_requeued": 106, "videos_fetched": 275, "verdict_fail": 66, "evicted_for_recrawl": 50, "verdict_pass": 45, "replaced": 15, "evicted_for_recrawl_removed": 1, "llm_calls": 192, "llm_failures": 1, "llm_requests": 186, "llm_unanswered": 0}
- **build** 2026-12-01T00:03:37Z · {"retired_by_audit": 122, "new_rejected_hidden": 241, "new_publish": 579, "existing_research_rejected": 64, "existing_reject": 64, "existing_publish": 208, "new_review_hidden": 189, "existing_review": 93, "country_corrected": 18, "region_corrected": 12}
- **sync** 2026-12-01T01:19:40Z · {"patched": 58, "inserted_publish": 19, "inserted_review": 12, "skipped_reject_new": 2, "patch_nomatch": 1}
- **report** 2026-11-29T20:14:59Z · {"review_items": 581}
