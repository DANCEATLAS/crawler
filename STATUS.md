# Dancing Atlas pipeline status
_Generated 2026-12-22T20:17:30Z · pipeline v3.3_

## The starting line
- **Active-ready profiles: 210** · one item short: 165 · two short: 145 · published: 1508 · in the atlas: 1875. See ACTIVE_READY.md.
- Writing engine: on. Last research run wrote 64 profiles (2026-12-22).

## Teaching research (for the Best Dance Friend)
- Teachers ranked by learners' words: 1027 · method studied: 427 lessons of 396 teachers · research notes with checked quotes: 131 of 144 topics and 80 papers · practices with two or more kinds of evidence: 39. See BDF_TEACHING_SYSTEM.md.

## Catalogue (Supabase)
- Dances: **2173** · with hero video: **1606** · content_ready: 0 · publish gate: 0 · sacred: 0 · UNESCO refs: 41
- Viral challenges: 154

## Catalogue audit
- Retired/merged: 137 · judged: 919 of 1014

## Crawler
- Hero results on file: 1787 · statuses: {'qc_replaced': 343, 'crowd_wisdom_confident': 1062, 'crowd_wisdom_weak': 128, 'qc_failed_pending_recrawl': 149, 'crowd_wisdom_small': 104, 'restored': 1}
- Hero QC verdicts: {'pass': 1638, 'fail': 149} (checked 1787)

## Discovery → research → QC
- Candidates: {'researched': 1497, 'duplicate_of': 54, 'no_sources': 39, 'screened_out': 232}
- Research index: {'researched': 2561, 'no_sources': 128, 'llm_failed': 43}
- Legacy presentation fields complete (not interactive readiness): 827 of 2561 researched
- What classes still lack most (count of researched pages missing it): footwork_with_counts 2461, recordings 2223, images 1804, tempo_or_meter 1555, lesson_ladder 1486, posture 1325, footage 1239, arms_and_hands 1171
- QC gates: {'reject': 582, 'publish': 1519, 'review': 467}
- Active Profile dossiers: 2058; ready for activation: 0; runtime active: 0. See ACTIVE_PROFILE_REPORT.md.
- Editor notes open: 0 · pages with editor-added sources: 6
- Presentation assets: episode packs 1516 (9 complete, 7 polished) · translations 5 across 12 languages · teaching playbook from 1169 lessons (`ULTIMATE_TEACHER.md`, `MOVIE_PHASE.md`)

## Closest to legacy presentation completeness (for the weekly editor pass: find the missing items, add sources to pipeline_state/sources_extra.json)

- neo-burlesque (17/18): missing footwork_with_counts
- arab-folk-dances (16/18): missing footwork_with_counts, recordings
- bachata (16/18): missing lesson_ladder, images
- french-cancan (16/18): missing footwork_with_counts, recordings
- indonesian-dance (16/18): missing footwork_with_counts, recordings
- maracatu-brazil (16/18): missing footwork_with_counts, recordings
- peewee-dance (16/18): missing footwork_with_counts, lesson_ladder
- shmoney-dance (16/18): missing footwork_with_counts, images
- assamese-folk-dance (15/18): missing footwork_with_counts, recordings, footage
- awa-odori-japan (15/18): missing footwork_with_counts, lesson_ladder, recordings
- boogaloo (15/18): missing footwork_with_counts, lesson_ladder, images
- candomble (15/18): missing footwork_with_counts, lesson_ladder, recordings
- congolese-rumba (15/18): missing footwork_with_counts, lesson_ladder, recordings
- dragon-dance (15/18): missing footwork_with_counts, tempo_or_meter, recordings
- father-daughter-dance (15/18): missing footwork_with_counts, lesson_ladder, images

- Tradition status (schema 5 records): {'living': 2204, 'unknown': 117, 'historical': 134, 'revived': 57} · pages with reference footage links: 1264

## Last runs
- **audit** 2026-12-22T16:56:47Z · {"retired_or_merged_total": 137}
- **discover** 2026-12-22T17:03:24Z · {"harvested": 3657, "already_known": 2402, "dup_qid": 130, "dup_name": 124, "not_dance_like": 9, "queued_new": 0}
- **research** 2026-12-22T18:28:14Z · {"places_given_to_listed_dances": 40, "researched_researched": 64, "researched_llm_failed": 6, "llm_calls": 107, "llm_failures": 44, "llm_requests": 63, "llm_unanswered": 0}
- **qc** 2026-12-22T18:40:25Z · {"restriction_open": 11, "restriction_failed": 1, "gate_publish": 47, "gate_review": 6, "gate_reject": 7, "llm_calls": 90, "llm_failures": 10, "llm_requests": 82, "llm_unanswered": 3, "llm_unserved": 3}
- **hero_qc** 2026-12-22T18:42:58Z · {"new_video_requeued": 13, "gone_film_requeued": 0, "videos_fetched": 25, "verdict_fail": 12, "evicted_for_recrawl": 12, "verdict_pass": 2, "llm_calls": 27, "llm_failures": 2, "llm_requests": 24, "llm_unanswered": 0}
- **build** 2026-12-22T18:43:42Z · {"cleaned_rows_tutorial_results": 0, "cleaned_rows_hero_results": 0, "cleaned_rows_viral_results": 0, "cleaned_rows_pedagogy": 0, "retired_by_audit": 122, "new_rejected_hidden": 496, "new_publish": 983, "existing_research_rejected": 86, "existing_reject": 86, "existing_publish": 525, "new_review_hidden": 347, "existing_review": 110, "country_corrected": 34, "region_corrected": 22, "deep_profile_teaching_withheld": 541, "deep_profile_steps_not_shown": 293, "teaching_held_own": 401, "teaching_held_unread": 18, "teaching_held_family": 112, "teaching_held_same_dance": 65}
- **sync** 2026-12-22T20:17:28Z · {"patched": 32, "patch_nomatch": 8, "inserted_publish": 18, "skipped_reject_new": 2}
- **report** 2026-12-21T22:47:34Z · {"review_items": 1038}
