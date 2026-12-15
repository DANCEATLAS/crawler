# Dancing Atlas pipeline status
_Generated 2026-12-15T07:54:40Z · pipeline v3.3_

## The starting line
- **Active-ready profiles: 188** · one item short: 193 · two short: 120 · published: 1189 · in the atlas: 1649. See ACTIVE_READY.md.
- Writing engine: on. Last research run wrote 58 profiles (2026-12-15).

## Teaching research (for the Best Dance Friend)
- Teachers ranked by learners' words: 969 · method studied: 310 lessons of 290 teachers · research notes with checked quotes: 95 of 112 topics and 58 papers · practices with two or more kinds of evidence: 38. See BDF_TEACHING_SYSTEM.md.

## Catalogue (Supabase)
- Dances: **2091** · with hero video: **1439** · content_ready: 0 · publish gate: 0 · sacred: 0 · UNESCO refs: 34
- Viral challenges: 154

## Catalogue audit
- Retired/merged: 137 · judged: 919 of 1014

## Crawler
- Hero results on file: 1711 · statuses: {'qc_replaced': 301, 'crowd_wisdom_confident': 1029, 'crowd_wisdom_weak': 123, 'qc_failed_pending_recrawl': 204, 'crowd_wisdom_small': 53, 'restored': 1}
- Hero QC verdicts: {'pass': 1507, 'fail': 204} (checked 1711)

## Discovery → research → QC
- Candidates: {'researched': 1495, 'duplicate_of': 54, 'no_sources': 38, 'screened_out': 230, 'queued': 3}
- Research index: {'researched': 2175, 'no_sources': 118, 'llm_failed': 52}
- Legacy presentation fields complete (not interactive readiness): 646 of 2175 researched
- What classes still lack most (count of researched pages missing it): footwork_with_counts 2063, recordings 1859, images 1522, tempo_or_meter 1340, lesson_ladder 1291, posture 1168, footage 1047, arms_and_hands 1020
- QC gates: {'reject': 552, 'publish': 1200, 'review': 430}
- Active Profile dossiers: 1832; ready for activation: 0; runtime active: 0. See ACTIVE_PROFILE_REPORT.md.
- Editor notes open: 0 · pages with editor-added sources: 6
- Presentation assets: episode packs 1197 (6 complete, 7 polished) · translations 17 across 12 languages · teaching playbook from 829 lessons (`ULTIMATE_TEACHER.md`, `MOVIE_PHASE.md`)

## Closest to legacy presentation completeness (for the weekly editor pass: find the missing items, add sources to pipeline_state/sources_extra.json)

- neo-burlesque (17/18): missing footwork_with_counts
- arab-folk-dances (16/18): missing footwork_with_counts, recordings
- bachata (16/18): missing lesson_ladder, images
- indonesian-dance (16/18): missing footwork_with_counts, recordings
- peewee-dance (16/18): missing footwork_with_counts, lesson_ladder
- shmoney-dance (16/18): missing footwork_with_counts, images
- assamese-folk-dance (15/18): missing footwork_with_counts, recordings, footage
- boogaloo (15/18): missing footwork_with_counts, lesson_ladder, images
- candomble (15/18): missing footwork_with_counts, lesson_ladder, recordings
- congolese-rumba (15/18): missing footwork_with_counts, lesson_ladder, recordings
- dragon-dance (15/18): missing footwork_with_counts, tempo_or_meter, recordings
- father-daughter-dance (15/18): missing footwork_with_counts, lesson_ladder, images
- finger-tutting (15/18): missing footwork_with_counts, recordings, images
- folk-dance-of-mexico (15/18): missing footwork_with_counts, lesson_ladder, recordings
- georgian-folk-dance (15/18): missing footwork_with_counts, lesson_ladder, recordings

- Tradition status (schema 5 records): {'living': 1829, 'unknown': 111, 'historical': 123, 'revived': 48} · pages with reference footage links: 1037

## Last runs
- **audit** 2026-12-15T06:47:44Z · {"retired_or_merged_total": 137}
- **discover** 2026-12-15T06:48:15Z · {"harvested": 3656, "already_known": 2401, "dup_qid": 122, "dup_name": 131, "not_dance_like": 9, "queued_new": 1}
- **research** 2026-12-15T07:26:17Z · {"control_right": 2, "screen_dance": 24, "screen_listed_already": 14, "screen_not_a_dance": 15, "screen_unclear": 4, "waiting_to_be_read": 1, "places_given_to_listed_dances": 26, "researched_no_sources": 10, "researched_researched": 58, "researched_llm_failed": 2, "llm_calls": 170, "llm_failures": 30, "llm_requests": 139, "llm_unanswered": 0}
- **qc** 2026-12-15T07:30:45Z · {"restriction_open": 6, "tradition_unknown": 1, "gate_publish": 40, "gate_review": 7, "gate_reject": 2, "llm_calls": 65, "llm_failures": 2, "llm_requests": 62, "llm_unanswered": 0}
- **hero_qc** 2026-12-15T07:40:18Z · {"new_video_requeued": 19, "gone_film_requeued": 0, "videos_fetched": 146, "verdict_fail": 33, "evicted_for_recrawl": 22, "verdict_pass": 24, "replaced": 11, "llm_calls": 137, "llm_failures": 2, "llm_requests": 135, "llm_unanswered": 1, "llm_unserved": 1}
- **build** 2026-12-15T07:40:57Z · {"retired_by_audit": 122, "new_rejected_hidden": 480, "new_publish": 757, "existing_research_rejected": 72, "existing_reject": 72, "existing_publish": 432, "new_review_hidden": 320, "existing_review": 100, "country_corrected": 29, "region_corrected": 19}
- **sync** 2026-12-15T07:54:37Z · {"patched": 32, "patch_nomatch": 3, "inserted_publish": 9, "inserted_review": 3, "skipped_reject_new": 2}
- **report** 2026-12-15T05:45:10Z · {"review_items": 974}
