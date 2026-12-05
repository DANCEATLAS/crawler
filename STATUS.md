# Dancing Atlas pipeline status
_Generated 2026-12-05T20:47:13Z · pipeline v3.3_

## The starting line
- **Active-ready profiles: 128** · one item short: 114 · two short: 85 · published: 931 · in the atlas: 1548. See ACTIVE_READY.md.
- Writing engine: on. Last research run wrote 65 profiles (2026-12-05).

## Teaching research (for the Best Dance Friend)
- Teachers ranked by learners' words: 939 · method studied: 223 lessons of 207 teachers · research notes with checked quotes: 77 of 90 topics and 37 papers · practices with two or more kinds of evidence: 36. See BDF_TEACHING_SYSTEM.md.

## Catalogue (Supabase)
- Dances: **1812** · with hero video: **1283** · content_ready: 0 · publish gate: 0 · sacred: 0 · UNESCO refs: 24
- Viral challenges: 154

## Catalogue audit
- Retired/merged: 137 · judged: 919 of 1014

## Crawler
- Hero results on file: 1542 · statuses: {'qc_replaced': 275, 'crowd_wisdom_confident': 967, 'crowd_wisdom_weak': 116, 'qc_failed_pending_recrawl': 183, 'restored': 1}
- Hero QC verdicts: {'pass': 1359, 'fail': 183} (checked 1542)

## Discovery → research → QC
- Candidates: {'researched': 1169, 'duplicate_of': 21, 'no_sources': 3, 'screened_out': 44, 'queued': 578}
- Research index: {'researched': 1670, 'no_sources': 79, 'llm_failed': 13}
- Legacy presentation fields complete (not interactive readiness): 437 of 1670 researched
- What classes still lack most (count of researched pages missing it): footwork_with_counts 1567, recordings 1419, images 1219, tempo_or_meter 1078, lesson_ladder 1055, posture 947, footage 843, arms_and_hands 823
- QC gates: {'reject': 410, 'publish': 942, 'review': 325}
- Active Profile dossiers: 1731; ready for activation: 0; runtime active: 0. See ACTIVE_PROFILE_REPORT.md.
- Editor notes open: 0 · pages with editor-added sources: 6
- Presentation assets: episode packs 939 (2 complete, 8 polished) · translations 14 across 12 languages · teaching playbook from 585 lessons (`ULTIMATE_TEACHER.md`, `MOVIE_PHASE.md`)

## Closest to legacy presentation completeness (for the weekly editor pass: find the missing items, add sources to pipeline_state/sources_extra.json)

- neo-burlesque (17/18): missing footwork_with_counts
- arab-folk-dances (16/18): missing footwork_with_counts, recordings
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

- Tradition status (schema 5 records): {'living': 1359, 'unknown': 96, 'historical': 107, 'revived': 41} · pages with reference footage links: 732

## Last runs
- **audit** 2026-12-05T18:08:03Z · {"retired_or_merged_total": 137}
- **discover** 2026-12-05T18:08:29Z · {"harvested": 3653, "already_known": 2396, "dup_qid": 119, "dup_name": 136, "not_dance_like": 9, "queued_new": 1}
- **research** 2026-12-05T19:24:36Z · {"screened_out_move": 1, "researched_researched": 65, "researched_llm_failed": 4, "kept_existing": 1, "llm_calls": 79, "llm_failures": 16, "llm_requests": 63, "llm_unanswered": 0}
- **qc** 2026-12-05T19:32:57Z · {"restriction_open": 35, "restriction_unclear": 5, "gate_publish": 40, "gate_review": 21, "gate_reject": 17, "llm_calls": 140, "llm_failures": 0, "llm_requests": 138, "llm_unanswered": 0}
- **hero_qc** 2026-12-05T19:35:27Z · {"new_video_requeued": 9, "gone_film_requeued": 0, "videos_fetched": 54, "verdict_pass": 9, "verdict_fail": 13, "evicted_for_recrawl": 9, "replaced": 4, "llm_calls": 36, "llm_failures": 0, "llm_requests": 35, "llm_unanswered": 0}
- **build** 2026-12-05T19:35:53Z · {"retired_by_audit": 122, "new_rejected_hidden": 344, "new_publish": 656, "existing_research_rejected": 66, "existing_reject": 66, "existing_publish": 275, "new_review_hidden": 219, "existing_review": 96, "country_corrected": 22, "region_corrected": 14}
- **sync** 2026-12-05T20:47:11Z · {"patched": 27, "patch_nomatch": 5, "inserted_review": 16, "skipped_reject_new": 17, "inserted_publish": 13}
- **report** 2026-12-04T21:15:30Z · {"review_items": 709}
