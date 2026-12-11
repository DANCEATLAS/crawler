# Dancing Atlas pipeline status
_Generated 2026-12-11T04:51:19Z · pipeline v3.3_

## The starting line
- **Active-ready profiles: 158** · one item short: 154 · two short: 100 · published: 1058 · in the atlas: 1597. See ACTIVE_READY.md.
- Writing engine: on. Last research run wrote 60 profiles (2026-12-11).

## Teaching research (for the Best Dance Friend)
- Teachers ranked by learners' words: 968 · method studied: 271 lessons of 252 teachers · research notes with checked quotes: 84 of 98 topics and 47 papers · practices with two or more kinds of evidence: 37. See BDF_TEACHING_SYSTEM.md.

## Catalogue (Supabase)
- Dances: **1957** · with hero video: **1344** · content_ready: 0 · publish gate: 0 · sacred: 0 · UNESCO refs: 25
- Viral challenges: 154

## Catalogue audit
- Retired/merged: 137 · judged: 919 of 1014

## Crawler
- Hero results on file: 1579 · statuses: {'qc_replaced': 271, 'crowd_wisdom_confident': 997, 'crowd_wisdom_weak': 118, 'qc_failed_pending_recrawl': 192, 'restored': 1}
- Hero QC verdicts: {'pass': 1387, 'fail': 192} (checked 1579)

## Discovery → research → QC
- Candidates: {'researched': 1359, 'duplicate_of': 21, 'no_sources': 5, 'screened_out': 53, 'queued': 381}
- Research index: {'researched': 1934, 'no_sources': 83, 'llm_failed': 35}
- Legacy presentation fields complete (not interactive readiness): 549 of 1934 researched
- What classes still lack most (count of researched pages missing it): footwork_with_counts 1823, recordings 1637, images 1370, tempo_or_meter 1204, lesson_ladder 1177, posture 1051, footage 931, arms_and_hands 926
- QC gates: {'reject': 496, 'publish': 1069, 'review': 376}
- Active Profile dossiers: 1780; ready for activation: 0; runtime active: 0. See ACTIVE_PROFILE_REPORT.md.
- Editor notes open: 0 · pages with editor-added sources: 6
- Presentation assets: episode packs 1066 (5 complete, 8 polished) · translations 19 across 12 languages · teaching playbook from 699 lessons (`ULTIMATE_TEACHER.md`, `MOVIE_PHASE.md`)

## Closest to legacy presentation completeness (for the weekly editor pass: find the missing items, add sources to pipeline_state/sources_extra.json)

- neo-burlesque (17/18): missing footwork_with_counts
- arab-folk-dances (16/18): missing footwork_with_counts, recordings
- bachata (16/18): missing lesson_ladder, images
- indonesian-dance (16/18): missing footwork_with_counts, recordings
- peewee-dance (16/18): missing footwork_with_counts, lesson_ladder
- shmoney-dance (16/18): missing footwork_with_counts, images
- assamese-folk-dance (15/18): missing footwork_with_counts, recordings, footage
- boogaloo (15/18): missing footwork_with_counts, lesson_ladder, images
- dragon-dance (15/18): missing footwork_with_counts, tempo_or_meter, recordings
- father-daughter-dance (15/18): missing footwork_with_counts, lesson_ladder, images
- finger-tutting (15/18): missing footwork_with_counts, recordings, images
- folk-dance-of-mexico (15/18): missing footwork_with_counts, lesson_ladder, recordings
- georgian-folk-dance (15/18): missing footwork_with_counts, lesson_ladder, recordings
- gnawa (15/18): missing footwork_with_counts, posture, recordings
- hand-jive (15/18): missing footwork_with_counts, lesson_ladder, images

- Tradition status (schema 5 records): {'living': 1603, 'unknown': 105, 'historical': 118, 'revived': 42} · pages with reference footage links: 908

## Last runs
- **audit** 2026-12-11T02:43:45Z · {"retired_or_merged_total": 137}
- **discover** 2026-12-11T02:44:29Z · {"harvested": 3656, "already_known": 2401, "dup_qid": 123, "dup_name": 131, "not_dance_like": 9, "queued_new": 0}
- **research** 2026-12-11T03:52:28Z · {"screened_out_move": 1, "researched_researched": 60, "researched_llm_failed": 9, "kept_existing": 1, "llm_calls": 78, "llm_failures": 16, "llm_requests": 62, "llm_unanswered": 0}
- **qc** 2026-12-11T03:57:30Z · {"restriction_open": 13, "restriction_unclear": 4, "gate_publish": 20, "gate_reject": 16, "gate_review": 17, "llm_calls": 89, "llm_failures": 2, "llm_requests": 86, "llm_unanswered": 0}
- **hero_qc** 2026-12-11T04:00:15Z · {"new_video_requeued": 8, "gone_film_requeued": 0, "videos_fetched": 42, "verdict_pass": 6, "verdict_fail": 7, "evicted_for_recrawl": 6, "replaced": 1, "llm_calls": 27, "llm_failures": 0, "llm_requests": 26, "llm_unanswered": 0}
- **build** 2026-12-11T04:00:49Z · {"retired_by_audit": 122, "new_rejected_hidden": 429, "new_publish": 705, "existing_research_rejected": 67, "existing_reject": 67, "existing_publish": 353, "new_review_hidden": 275, "existing_review": 91, "country_corrected": 25, "region_corrected": 16}
- **sync** 2026-12-11T04:51:16Z · {"patched": 11, "skipped_reject_new": 16, "inserted_review": 17, "inserted_publish": 9}
- **report** 2026-12-10T02:13:17Z · {"review_items": 839}
