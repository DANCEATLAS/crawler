# Dancing Atlas pipeline status
_Generated 2026-12-23T19:13:59Z · pipeline v3.3_

## The starting line
- **Active-ready profiles: 229** · one item short: 189 · two short: 172 · published: 1552 · in the atlas: 1890. See ACTIVE_READY.md.
- Writing engine: on. Last research run wrote 61 profiles (2026-12-23).

## Teaching research (for the Best Dance Friend)
- Teachers ranked by learners' words: 1022 · method studied: 449 lessons of 412 teachers · research notes with checked quotes: 142 of 147 topics and 87 papers · practices with two or more kinds of evidence: 39. See BDF_TEACHING_SYSTEM.md.

## Catalogue (Supabase)
- Dances: **2183** · with hero video: **1624** · content_ready: 0 · publish gate: 0 · sacred: 0 · UNESCO refs: 41
- Viral challenges: 154

## Catalogue audit
- Retired/merged: 137 · judged: 919 of 1014

## Crawler
- Hero results on file: 1790 · statuses: {'qc_replaced': 345, 'crowd_wisdom_confident': 1065, 'crowd_wisdom_weak': 127, 'qc_failed_pending_recrawl': 147, 'crowd_wisdom_small': 105, 'restored': 1}
- Hero QC verdicts: {'pass': 1643, 'fail': 147} (checked 1790)

## Discovery → research → QC
- Candidates: {'researched': 1497, 'duplicate_of': 54, 'no_sources': 39, 'screened_out': 232}
- Research index: {'researched': 2608, 'no_sources': 128, 'llm_failed': 33}
- Legacy presentation fields complete (not interactive readiness): 844 of 2608 researched
- What classes still lack most (count of researched pages missing it): footwork_with_counts 2511, recordings 2271, images 1840, tempo_or_meter 1575, lesson_ladder 1521, posture 1343, footage 1261, arms_and_hands 1182
- QC gates: {'reject': 583, 'publish': 1563, 'review': 469}
- Active Profile dossiers: 2073; ready for activation: 0; runtime active: 0. See ACTIVE_PROFILE_REPORT.md.
- Editor notes open: 0 · pages with editor-added sources: 6
- Presentation assets: episode packs 1560 (10 complete, 10 polished) · translations 10 across 12 languages · teaching playbook from 1182 lessons (`ULTIMATE_TEACHER.md`, `MOVIE_PHASE.md`)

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

- Tradition status (schema 5 records): {'living': 2250, 'unknown': 117, 'historical': 135, 'revived': 57} · pages with reference footage links: 1293

## Last runs
- **audit** 2026-12-23T16:43:06Z · {"retired_or_merged_total": 137}
- **discover** 2026-12-23T16:46:15Z · {"harvested": 3657, "already_known": 2402, "dup_qid": 130, "dup_name": 124, "not_dance_like": 9, "queued_new": 0}
- **research** 2026-12-23T17:53:27Z · {"places_given_to_listed_dances": 40, "researched_researched": 61, "kept_existing": 1, "researched_llm_failed": 8, "llm_calls": 98, "llm_failures": 38, "llm_requests": 60, "llm_unanswered": 0}
- **qc** 2026-12-23T18:04:20Z · {"restriction_open": 10, "restriction_restricted": 1, "gate_publish": 44, "gate_review": 7, "gate_reject": 1, "llm_calls": 82, "llm_failures": 10, "llm_requests": 72, "llm_unanswered": 1, "llm_unserved": 1}
- **hero_qc** 2026-12-23T18:07:45Z · {"new_video_requeued": 12, "gone_film_requeued": 1, "videos_fetched": 37, "verdict_pass": 4, "verdict_fail": 12, "evicted_for_recrawl": 10, "replaced": 2, "llm_calls": 36, "llm_failures": 2, "llm_requests": 33, "llm_unanswered": 0}
- **build** 2026-12-23T18:08:39Z · {"cleaned_rows_tutorial_results": 0, "cleaned_rows_hero_results": 0, "cleaned_rows_viral_results": 0, "cleaned_rows_pedagogy": 0, "retired_by_audit": 122, "new_rejected_hidden": 497, "new_publish": 998, "existing_research_rejected": 86, "existing_reject": 86, "existing_publish": 554, "new_review_hidden": 343, "existing_review": 116, "country_corrected": 35, "region_corrected": 23, "deep_profile_teaching_withheld": 423, "ritual_and_sacred_read_as_open": 100, "deep_profile_steps_not_shown": 389, "teaching_held_own": 409, "teaching_held_unread": 17, "teaching_held_family": 8, "teaching_held_same_dance": 38}
- **sync** 2026-12-23T19:13:56Z · {"patched": 98, "patch_nomatch": 32, "inserted_publish": 10}
