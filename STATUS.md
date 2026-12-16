# Dancing Atlas pipeline status
_Generated 2026-12-16T22:37:15Z · pipeline v3.3_

## The starting line
- **Active-ready profiles: 202** · one item short: 225 · two short: 137 · published: 1258 · in the atlas: 1691. See ACTIVE_READY.md.
- Writing engine: on. Last research run wrote 59 profiles (2026-12-16).

## Teaching research (for the Best Dance Friend)
- Teachers ranked by learners' words: 991 · method studied: 339 lessons of 315 teachers · research notes with checked quotes: 95 of 144 topics and 64 papers · practices with two or more kinds of evidence: 38. See BDF_TEACHING_SYSTEM.md.

## Catalogue (Supabase)
- Dances: **2118** · with hero video: **1527** · content_ready: 0 · publish gate: 0 · sacred: 0 · UNESCO refs: 36
- Viral challenges: 154

## Catalogue audit
- Retired/merged: 137 · judged: 919 of 1014

## Crawler
- Hero results on file: 1746 · statuses: {'qc_replaced': 315, 'crowd_wisdom_confident': 1039, 'crowd_wisdom_weak': 125, 'qc_failed_pending_recrawl': 190, 'crowd_wisdom_small': 76, 'restored': 1}
- Hero QC verdicts: {'pass': 1556, 'fail': 190} (checked 1746)

## Discovery → research → QC
- Candidates: {'researched': 1497, 'duplicate_of': 54, 'no_sources': 38, 'screened_out': 232}
- Research index: {'researched': 2261, 'no_sources': 124, 'llm_failed': 57}
- Legacy presentation fields complete (not interactive readiness): 686 of 2261 researched
- What classes still lack most (count of researched pages missing it): footwork_with_counts 2157, recordings 1938, images 1587, tempo_or_meter 1390, lesson_ladder 1340, posture 1204, footage 1095, arms_and_hands 1061
- QC gates: {'reject': 558, 'publish': 1269, 'review': 441}
- Active Profile dossiers: 1874; ready for activation: 0; runtime active: 0. See ACTIVE_PROFILE_REPORT.md.
- Editor notes open: 0 · pages with editor-added sources: 6
- Presentation assets: episode packs 1266 (8 complete, 8 polished) · translations 15 across 12 languages · teaching playbook from 928 lessons (`ULTIMATE_TEACHER.md`, `MOVIE_PHASE.md`)

## Closest to legacy presentation completeness (for the weekly editor pass: find the missing items, add sources to pipeline_state/sources_extra.json)

- neo-burlesque (17/18): missing footwork_with_counts
- arab-folk-dances (16/18): missing footwork_with_counts, recordings
- bachata (16/18): missing lesson_ladder, images
- indonesian-dance (16/18): missing footwork_with_counts, recordings
- peewee-dance (16/18): missing footwork_with_counts, lesson_ladder
- shmoney-dance (16/18): missing footwork_with_counts, images
- assamese-folk-dance (15/18): missing footwork_with_counts, recordings, footage
- awa-odori-japan (15/18): missing footwork_with_counts, lesson_ladder, recordings
- boogaloo (15/18): missing footwork_with_counts, lesson_ladder, images
- candomble (15/18): missing footwork_with_counts, lesson_ladder, recordings
- congolese-rumba (15/18): missing footwork_with_counts, lesson_ladder, recordings
- dragon-dance (15/18): missing footwork_with_counts, tempo_or_meter, recordings
- father-daughter-dance (15/18): missing footwork_with_counts, lesson_ladder, images
- finger-tutting (15/18): missing footwork_with_counts, recordings, images
- folk-dance-of-mexico (15/18): missing footwork_with_counts, lesson_ladder, recordings

- Tradition status (schema 5 records): {'living': 1909, 'unknown': 114, 'historical': 127, 'revived': 50} · pages with reference footage links: 1089

## Last runs
- **audit** 2026-12-16T19:30:35Z · {"retired_or_merged_total": 137}
- **discover** 2026-12-16T19:31:10Z · {"harvested": 3656, "already_known": 2402, "dup_qid": 129, "dup_name": 124, "not_dance_like": 9, "queued_new": 0}
- **research** 2026-12-16T20:49:17Z · {"places_given_to_listed_dances": 40, "researched_researched": 59, "researched_no_sources": 2, "researched_llm_failed": 9, "llm_calls": 83, "llm_failures": 25, "llm_requests": 58, "llm_unanswered": 0}
- **qc** 2026-12-16T20:57:34Z · {"restriction_unclear": 2, "restriction_open": 16, "gate_publish": 41, "gate_reject": 4, "gate_review": 4, "llm_calls": 92, "llm_failures": 6, "llm_requests": 85, "llm_unanswered": 0}
- **hero_qc** 2026-12-16T21:05:53Z · {"new_video_requeued": 33, "gone_film_requeued": 0, "videos_fetched": 107, "verdict_fail": 31, "evicted_for_recrawl": 23, "replaced": 8, "verdict_pass": 15, "llm_calls": 109, "llm_failures": 5, "llm_requests": 103, "llm_unanswered": 0}
- **build** 2026-12-16T21:06:29Z · {"retired_by_audit": 122, "new_rejected_hidden": 480, "new_publish": 799, "existing_research_rejected": 78, "existing_reject": 78, "existing_publish": 459, "new_review_hidden": 325, "existing_review": 106, "country_corrected": 31, "region_corrected": 20}
- **sync** 2026-12-16T22:37:12Z · {"patched": 32, "skipped_reject_new": 1, "patch_nomatch": 4, "inserted_publish": 11, "inserted_review": 1}
- **report** 2026-12-16T07:21:26Z · {"review_items": 992}
