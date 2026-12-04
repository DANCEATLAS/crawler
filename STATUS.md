# Dancing Atlas pipeline status
_Generated 2026-12-04T21:15:29Z · pipeline v3.3_

## The starting line
- **Active-ready profiles: 120** · one item short: 110 · two short: 88 · published: 901 · in the atlas: 1534. See ACTIVE_READY.md.
- Writing engine: on. Last research run wrote 65 profiles (2026-12-04).

## Teaching research (for the Best Dance Friend)
- Teachers ranked by learners' words: 933 · method studied: 213 lessons of 197 teachers · research notes with checked quotes: 77 of 90 topics and 36 papers · practices with two or more kinds of evidence: 36. See BDF_TEACHING_SYSTEM.md.

## Catalogue (Supabase)
- Dances: **1783** · with hero video: **1269** · content_ready: 0 · publish gate: 0 · sacred: 0 · UNESCO refs: 24
- Viral challenges: 154

## Catalogue audit
- Retired/merged: 137 · judged: 919 of 1014

## Crawler
- Hero results on file: 1529 · statuses: {'qc_replaced': 274, 'crowd_wisdom_confident': 967, 'qc_failed_pending_recrawl': 175, 'crowd_wisdom_weak': 112, 'restored': 1}
- Hero QC verdicts: {'pass': 1354, 'fail': 175} (checked 1529)

## Discovery → research → QC
- Candidates: {'researched': 1132, 'duplicate_of': 21, 'no_sources': 3, 'screened_out': 43, 'queued': 615}
- Research index: {'researched': 1614, 'no_sources': 79, 'llm_failed': 9}
- Legacy presentation fields complete (not interactive readiness): 408 of 1614 researched
- What classes still lack most (count of researched pages missing it): footwork_with_counts 1512, recordings 1373, images 1192, tempo_or_meter 1054, lesson_ladder 1032, posture 927, footage 833, arms_and_hands 804
- QC gates: {'reject': 393, 'publish': 912, 'review': 316}
- Active Profile dossiers: 1717; ready for activation: 0; runtime active: 0. See ACTIVE_PROFILE_REPORT.md.
- Editor notes open: 0 · pages with editor-added sources: 6
- Presentation assets: episode packs 909 (1 complete, 9 polished) · translations 8 across 12 languages · teaching playbook from 572 lessons (`ULTIMATE_TEACHER.md`, `MOVIE_PHASE.md`)

## Closest to legacy presentation completeness (for the weekly editor pass: find the missing items, add sources to pipeline_state/sources_extra.json)

- neo-burlesque (17/18): missing footwork_with_counts
- bachata (16/18): missing lesson_ladder, images
- indonesian-dance (16/18): missing footwork_with_counts, recordings
- assamese-folk-dance (15/18): missing footwork_with_counts, recordings, footage
- boogaloo (15/18): missing footwork_with_counts, lesson_ladder, images
- father-daughter-dance (15/18): missing footwork_with_counts, lesson_ladder, images
- finger-tutting (15/18): missing footwork_with_counts, recordings, images
- georgian-folk-dance (15/18): missing footwork_with_counts, lesson_ladder, recordings
- gnawa (15/18): missing footwork_with_counts, posture, recordings
- hand-jive (15/18): missing footwork_with_counts, lesson_ladder, images
- joint-morris-organisation (15/18): missing footwork_with_counts, lesson_ladder, recordings
- latin-dance (15/18): missing footwork_with_counts, lesson_ladder, recordings
- mitote (15/18): missing footwork_with_counts, tempo_or_meter, recordings
- molly-dance (15/18): missing footwork_with_counts, lesson_ladder, recordings
- oleg (15/18): missing footwork_with_counts, tempo_or_meter, recordings

- Tradition status (schema 5 records): {'living': 1311, 'unknown': 96, 'historical': 100, 'revived': 40} · pages with reference footage links: 686

## Last runs
- **audit** 2026-12-04T18:06:33Z · {"retired_or_merged_total": 137}
- **discover** 2026-12-04T18:07:01Z · {"harvested": 3651, "already_known": 2391, "dup_qid": 119, "dup_name": 136, "not_dance_like": 9, "queued_new": 5}
- **research** 2026-12-04T19:15:26Z · {"researched_researched": 65, "researched_llm_failed": 5, "llm_calls": 83, "llm_failures": 20, "llm_requests": 63, "llm_unanswered": 0}
- **qc** 2026-12-04T19:34:35Z · {"restriction_open": 36, "restriction_failed": 1, "restriction_unclear": 3, "tradition_read": 1, "gate_publish": 68, "gate_reject": 23, "gate_review": 3, "llm_calls": 152, "llm_failures": 12, "llm_requests": 140, "llm_unanswered": 1, "llm_unserved": 1}
- **hero_qc** 2026-12-04T19:37:13Z · {"new_video_requeued": 8, "gone_film_requeued": 0, "videos_fetched": 40, "verdict_fail": 13, "evicted_for_recrawl": 10, "evicted_for_recrawl_removed": 1, "verdict_pass": 3, "replaced": 2, "llm_calls": 33, "llm_failures": 2, "llm_requests": 30, "llm_unanswered": 0}
- **build** 2026-12-04T19:37:36Z · {"retired_by_audit": 122, "new_rejected_hidden": 328, "new_publish": 642, "existing_research_rejected": 65, "existing_reject": 65, "existing_publish": 259, "new_review_hidden": 211, "existing_review": 95, "country_corrected": 21, "region_corrected": 13}
- **sync** 2026-12-04T21:15:28Z · {"patched": 50, "skipped_reject_new": 23, "inserted_review": 3, "inserted_publish": 18}
- **report** 2026-12-03T14:43:22Z · {"review_items": 689}
