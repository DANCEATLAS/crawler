# Dancing Atlas pipeline status
_Generated 2026-12-06T20:51:36Z · pipeline v3.3_

## The starting line
- **Active-ready profiles: 131** · one item short: 118 · two short: 95 · published: 961 · in the atlas: 1561. See ACTIVE_READY.md.
- Writing engine: on. Last research run wrote 63 profiles (2026-12-06).

## Teaching research (for the Best Dance Friend)
- Teachers ranked by learners' words: 945 · method studied: 232 lessons of 215 teachers · research notes with checked quotes: 77 of 90 topics and 38 papers · practices with two or more kinds of evidence: 36. See BDF_TEACHING_SYSTEM.md.

## Catalogue (Supabase)
- Dances: **1841** · with hero video: **1294** · content_ready: 0 · publish gate: 0 · sacred: 0 · UNESCO refs: 24
- Viral challenges: 154

## Catalogue audit
- Retired/merged: 137 · judged: 919 of 1014

## Crawler
- Hero results on file: 1550 · statuses: {'qc_replaced': 273, 'crowd_wisdom_confident': 969, 'crowd_wisdom_weak': 116, 'qc_failed_pending_recrawl': 191, 'restored': 1}
- Hero QC verdicts: {'pass': 1359, 'fail': 191} (checked 1550)

## Discovery → research → QC
- Candidates: {'researched': 1204, 'duplicate_of': 21, 'no_sources': 3, 'screened_out': 48, 'queued': 540}
- Research index: {'researched': 1723, 'no_sources': 81, 'llm_failed': 15}
- Legacy presentation fields complete (not interactive readiness): 454 of 1723 researched
- What classes still lack most (count of researched pages missing it): footwork_with_counts 1619, recordings 1465, images 1250, tempo_or_meter 1111, lesson_ladder 1080, posture 968, footage 864, arms_and_hands 840
- QC gates: {'reject': 433, 'publish': 972, 'review': 325}
- Active Profile dossiers: 1744; ready for activation: 0; runtime active: 0. See ACTIVE_PROFILE_REPORT.md.
- Editor notes open: 0 · pages with editor-added sources: 6
- Presentation assets: episode packs 969 (2 complete, 7 polished) · translations 14 across 12 languages · teaching playbook from 607 lessons (`ULTIMATE_TEACHER.md`, `MOVIE_PHASE.md`)

## Closest to legacy presentation completeness (for the weekly editor pass: find the missing items, add sources to pipeline_state/sources_extra.json)

- neo-burlesque (17/18): missing footwork_with_counts
- arab-folk-dances (16/18): missing footwork_with_counts, recordings
- bachata (16/18): missing lesson_ladder, images
- indonesian-dance (16/18): missing footwork_with_counts, recordings
- assamese-folk-dance (15/18): missing footwork_with_counts, recordings, footage
- boogaloo (15/18): missing footwork_with_counts, lesson_ladder, images
- dragon-dance (15/18): missing footwork_with_counts, tempo_or_meter, recordings
- father-daughter-dance (15/18): missing footwork_with_counts, lesson_ladder, images
- finger-tutting (15/18): missing footwork_with_counts, recordings, images
- georgian-folk-dance (15/18): missing footwork_with_counts, lesson_ladder, recordings
- gnawa (15/18): missing footwork_with_counts, posture, recordings
- hand-jive (15/18): missing footwork_with_counts, lesson_ladder, images
- joint-morris-organisation (15/18): missing footwork_with_counts, lesson_ladder, recordings
- latin-dance (15/18): missing footwork_with_counts, lesson_ladder, recordings
- mitote (15/18): missing footwork_with_counts, tempo_or_meter, recordings

- Tradition status (schema 5 records): {'living': 1409, 'unknown': 97, 'historical': 108, 'revived': 42} · pages with reference footage links: 764

## Last runs
- **audit** 2026-12-06T17:58:40Z · {"retired_or_merged_total": 137}
- **discover** 2026-12-06T17:59:20Z · {"harvested": 3654, "dup_qid": 119, "already_known": 2397, "dup_name": 136, "not_dance_like": 9, "queued_new": 1}
- **research** 2026-12-06T19:29:39Z · {"screened_out_move": 4, "researched_researched": 63, "researched_llm_failed": 5, "researched_no_sources": 2, "llm_calls": 95, "llm_failures": 35, "llm_requests": 60, "llm_unanswered": 0}
- **qc** 2026-12-06T19:38:45Z · {"restriction_open": 33, "restriction_restricted": 3, "restriction_unclear": 4, "gate_publish": 36, "gate_review": 22, "gate_reject": 23, "llm_calls": 140, "llm_failures": 3, "llm_requests": 135, "llm_unanswered": 0}
- **hero_qc** 2026-12-06T19:41:23Z · {"new_video_requeued": 13, "gone_film_requeued": 0, "videos_fetched": 49, "verdict_pass": 7, "verdict_fail": 14, "evicted_for_recrawl": 13, "replaced": 1, "llm_calls": 38, "llm_failures": 0, "llm_requests": 37, "llm_unanswered": 0}
- **build** 2026-12-06T19:41:54Z · {"retired_by_audit": 122, "new_rejected_hidden": 367, "new_publish": 669, "existing_research_rejected": 66, "existing_reject": 66, "existing_publish": 292, "new_review_hidden": 218, "existing_review": 97, "country_corrected": 23, "region_corrected": 15}
- **sync** 2026-12-06T20:51:34Z · {"patched": 21, "patch_nomatch": 8, "inserted_review": 11, "inserted_publish": 18, "skipped_reject_new": 23}
- **report** 2026-12-05T20:47:13Z · {"review_items": 735}
