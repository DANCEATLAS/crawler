# Dancing Atlas pipeline status
_Generated 2026-12-03T14:43:22Z · pipeline v3.3_

## The starting line
- **Active-ready profiles: 108** · one item short: 111 · two short: 93 · published: 866 · in the atlas: 1504. See ACTIVE_READY.md.
- Writing engine: on. Last research run wrote 67 profiles (2026-12-03).

## Teaching research (for the Best Dance Friend)
- Teachers ranked by learners' words: 928 · method studied: 204 lessons of 188 teachers · research notes with checked quotes: 77 of 90 topics and 36 papers · practices with two or more kinds of evidence: 36. See BDF_TEACHING_SYSTEM.md.

## Catalogue (Supabase)
- Dances: **1762** · with hero video: **1258** · content_ready: 0 · publish gate: 0 · sacred: 0 · UNESCO refs: 24
- Viral challenges: 154

## Catalogue audit
- Retired/merged: 137 · judged: 919 of 1014

## Crawler
- Hero results on file: 1521 · statuses: {'qc_replaced': 275, 'crowd_wisdom_confident': 968, 'qc_failed_pending_recrawl': 164, 'crowd_wisdom_weak': 113, 'restored': 1}
- Hero QC verdicts: {'pass': 1357, 'fail': 164} (checked 1521)

## Discovery → research → QC
- Candidates: {'researched': 1092, 'duplicate_of': 21, 'no_sources': 3, 'screened_out': 43, 'queued': 650}
- Research index: {'researched': 1559, 'no_sources': 79, 'llm_failed': 6}
- Legacy presentation fields complete (not interactive readiness): 389 of 1559 researched
- What classes still lack most (count of researched pages missing it): footwork_with_counts 1456, recordings 1325, images 1153, tempo_or_meter 1022, lesson_ladder 998, posture 901, footage 807, arms_and_hands 782
- QC gates: {'reject': 370, 'publish': 877, 'review': 319}
- Active Profile dossiers: 1687; ready for activation: 0; runtime active: 0. See ACTIVE_PROFILE_REPORT.md.
- Editor notes open: 0 · pages with editor-added sources: 6
- Presentation assets: episode packs 874 (1 complete, 6 polished) · translations 2 across 12 languages · teaching playbook from 573 lessons (`ULTIMATE_TEACHER.md`, `MOVIE_PHASE.md`)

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
- latin-dance (15/18): missing footwork_with_counts, lesson_ladder, recordings
- mitote (15/18): missing footwork_with_counts, tempo_or_meter, recordings
- molly-dance (15/18): missing footwork_with_counts, lesson_ladder, recordings
- oleg (15/18): missing footwork_with_counts, tempo_or_meter, recordings
- partner-dance (15/18): missing lesson_ladder, hooks, recordings

- Tradition status (schema 5 records): {'living': 1261, 'unknown': 95, 'historical': 99, 'revived': 36} · pages with reference footage links: 656

## Last runs
- **audit** 2026-12-03T11:43:39Z · {"retired_or_merged_total": 137}
- **discover** 2026-12-03T11:44:15Z · {"harvested": 3636, "dup_qid": 117, "already_known": 2385, "dup_name": 137, "not_dance_like": 9, "queued_new": 6}
- **research** 2026-12-03T12:48:00Z · {"screened_out_move": 2, "researched_researched": 67, "researched_no_sources": 1, "researched_llm_failed": 2, "llm_calls": 136, "llm_failures": 72, "llm_requests": 64, "llm_unanswered": 0}
- **qc** 2026-12-03T13:10:05Z · {"restriction_open": 10, "restriction_failed": 1, "restriction_one_reading": 29, "tradition_one_reading": 1, "gate_publish": 40, "gate_review": 8, "gate_reject": 22, "llm_calls": 131, "llm_failures": 18, "llm_requests": 114, "llm_unanswered": 2, "llm_unserved": 2}
- **hero_qc** 2026-12-03T13:14:44Z · {"new_video_requeued": 12, "gone_film_requeued": 2, "videos_fetched": 28, "verdict_fail": 12, "evicted_for_recrawl": 10, "replaced": 2, "verdict_pass": 3, "llm_calls": 35, "llm_failures": 8, "llm_requests": 26, "llm_unanswered": 0}
- **build** 2026-12-03T13:15:28Z · {"retired_by_audit": 122, "new_rejected_hidden": 306, "new_publish": 612, "existing_research_rejected": 64, "existing_reject": 64, "existing_publish": 254, "new_review_hidden": 214, "existing_review": 95, "country_corrected": 21, "region_corrected": 13}
- **sync** 2026-12-03T14:43:20Z · {"patched": 17, "patch_nomatch": 3, "skipped_reject_new": 21, "inserted_publish": 23, "inserted_review": 6}
- **report** 2026-12-02T09:37:36Z · {"review_items": 660}
