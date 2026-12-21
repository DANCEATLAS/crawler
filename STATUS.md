# Dancing Atlas pipeline status
_Generated 2026-12-21T22:47:34Z · pipeline v3.3_

## The starting line
- **Active-ready profiles: 228** · one item short: 276 · two short: 174 · published: 1469 · in the atlas: 1857. See ACTIVE_READY.md.
- Writing engine: on. Last research run wrote 61 profiles (2026-12-21).

## Teaching research (for the Best Dance Friend)
- Teachers ranked by learners' words: 1044 · method studied: 417 lessons of 386 teachers · research notes with checked quotes: 127 of 144 topics and 78 papers · practices with two or more kinds of evidence: 39. See BDF_TEACHING_SYSTEM.md.

## Catalogue (Supabase)
- Dances: **2155** · with hero video: **1588** · content_ready: 0 · publish gate: 0 · sacred: 0 · UNESCO refs: 41
- Viral challenges: 154

## Catalogue audit
- Retired/merged: 137 · judged: 919 of 1014

## Crawler
- Hero results on file: 1787 · statuses: {'qc_replaced': 343, 'crowd_wisdom_confident': 1063, 'crowd_wisdom_weak': 128, 'qc_failed_pending_recrawl': 148, 'crowd_wisdom_small': 104, 'restored': 1}
- Hero QC verdicts: {'pass': 1639, 'fail': 148} (checked 1787)

## Discovery → research → QC
- Candidates: {'researched': 1497, 'duplicate_of': 54, 'no_sources': 39, 'screened_out': 232}
- Research index: {'researched': 2511, 'no_sources': 128, 'llm_failed': 50}
- Legacy presentation fields complete (not interactive readiness): 807 of 2511 researched
- What classes still lack most (count of researched pages missing it): footwork_with_counts 2410, recordings 2179, images 1765, tempo_or_meter 1522, lesson_ladder 1462, posture 1304, footage 1215, arms_and_hands 1155
- QC gates: {'reject': 575, 'publish': 1480, 'review': 463}
- Active Profile dossiers: 2040; ready for activation: 0; runtime active: 0. See ACTIVE_PROFILE_REPORT.md.
- Editor notes open: 0 · pages with editor-added sources: 6
- Presentation assets: episode packs 1477 (10 complete, 9 polished) · translations 14 across 12 languages · teaching playbook from 1141 lessons (`ULTIMATE_TEACHER.md`, `MOVIE_PHASE.md`)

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

- Tradition status (schema 5 records): {'living': 2154, 'unknown': 117, 'historical': 133, 'revived': 56} · pages with reference footage links: 1234

## Last runs
- **audit** 2026-12-21T19:10:05Z · {"retired_or_merged_total": 137}
- **discover** 2026-12-21T19:17:31Z · {"harvested": 3657, "already_known": 2402, "dup_qid": 130, "dup_name": 124, "not_dance_like": 9, "queued_new": 0}
- **research** 2026-12-21T20:52:24Z · {"places_given_to_listed_dances": 40, "researched_researched": 61, "kept_existing": 3, "researched_llm_failed": 5, "researched_no_sources": 1, "llm_calls": 108, "llm_failures": 44, "llm_requests": 64, "llm_unanswered": 0}
- **qc** 2026-12-21T21:07:32Z · {"restriction_open": 8, "restriction_failed": 1, "gate_publish": 41, "gate_review": 10, "gate_reject": 5, "llm_calls": 84, "llm_failures": 13, "llm_requests": 73, "llm_unanswered": 3, "llm_unserved": 3}
- **hero_qc** 2026-12-21T21:15:17Z · {"new_video_requeued": 24, "gone_film_requeued": 0, "videos_fetched": 63, "verdict_fail": 17, "evicted_for_recrawl": 14, "verdict_pass": 7, "replaced": 2, "evicted_for_recrawl_removed": 1, "vision_pending": 1, "llm_calls": 62, "llm_failures": 8, "llm_requests": 54, "llm_unanswered": 1, "llm_unserved": 1}
- **build** 2026-12-21T21:15:49Z · {"retired_by_audit": 122, "new_rejected_hidden": 492, "new_publish": 965, "existing_research_rejected": 83, "existing_reject": 83, "existing_publish": 504, "new_review_hidden": 345, "existing_review": 108, "country_corrected": 33, "region_corrected": 21}
- **sync** 2026-12-21T22:47:32Z · {"patched": 27, "inserted_publish": 16, "patch_nomatch": 7, "inserted_review": 4, "skipped_reject_new": 2}
