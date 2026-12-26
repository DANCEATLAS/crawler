# Dancing Atlas pipeline status
_Generated 2026-12-26T17:57:23Z · pipeline v3.3_

## The starting line
- **Active-ready profiles: 252** · one item short: 205 · two short: 177 · published: 1604 · in the atlas: 1889. See ACTIVE_READY.md.
- Writing engine: on. Last research run wrote 17 profiles (2026-12-26).

## Teaching research (for the Best Dance Friend)
- Teachers ranked by learners' words: 987 · method studied: 478 lessons of 432 teachers · research notes with checked quotes: 142 of 147 topics and 91 papers · practices with two or more kinds of evidence: 39. See BDF_TEACHING_SYSTEM.md.

## Catalogue (Supabase)
- Dances: **2203** · with hero video: **1630** · content_ready: 0 · publish gate: 0 · sacred: 0 · UNESCO refs: 41
- Viral challenges: 154

## Catalogue audit
- Retired/merged: 137 · judged: 919 of 1014

## Crawler
- Hero results on file: 1790 · statuses: {'qc_replaced': 345, 'crowd_wisdom_confident': 1068, 'crowd_wisdom_weak': 127, 'qc_failed_pending_recrawl': 145, 'crowd_wisdom_small': 104, 'restored': 1}
- Hero QC verdicts: {'pass': 1645, 'fail': 145} (checked 1790)

## Discovery → research → QC
- Candidates: {'researched': 1497, 'duplicate_of': 55, 'no_sources': 39, 'screened_out': 238}
- Research index: {'researched': 2678, 'no_sources': 128, 'llm_failed': 1}
- Legacy presentation fields complete (not interactive readiness): 873 of 2678 researched
- What classes still lack most (count of researched pages missing it): footwork_with_counts 2581, recordings 2331, images 1884, tempo_or_meter 1601, lesson_ladder 1561, posture 1367, footage 1290, arms_and_hands 1199
- QC gates: {'reject': 608, 'publish': 1615, 'review': 462}
- Active Profile dossiers: 2072; ready for activation: 0; runtime active: 0. See ACTIVE_PROFILE_REPORT.md.
- Editor notes open: 0 · pages with editor-added sources: 6
- Presentation assets: episode packs 1612 (3 complete, 7 polished) · translations 6 across 12 languages · teaching playbook from 1131 lessons (`ULTIMATE_TEACHER.md`, `MOVIE_PHASE.md`)

## Closest to legacy presentation completeness (for the weekly editor pass: find the missing items, add sources to pipeline_state/sources_extra.json)

- neo-burlesque (17/18): missing footwork_with_counts
- arab-folk-dances (16/18): missing footwork_with_counts, recordings
- bachata (16/18): missing lesson_ladder, images
- disco (16/17): missing footwork_with_counts
- french-cancan (16/18): missing footwork_with_counts, recordings
- indonesian-dance (16/18): missing footwork_with_counts, recordings
- maracatu-brazil (16/18): missing footwork_with_counts, recordings
- peewee-dance (16/18): missing footwork_with_counts, lesson_ladder
- shmoney-dance (16/18): missing footwork_with_counts, images
- assamese-folk-dance (15/18): missing footwork_with_counts, recordings, footage
- awa-odori-japan (15/18): missing footwork_with_counts, lesson_ladder, recordings
- boogaloo (15/18): missing footwork_with_counts, lesson_ladder, images
- bulgarian-folk-dance (15/18): missing footwork_with_counts, lesson_ladder, recordings
- candomble (15/18): missing footwork_with_counts, lesson_ladder, recordings
- congolese-rumba (15/18): missing footwork_with_counts, lesson_ladder, recordings

- Tradition status (schema 5 records): {'living': 2320, 'unknown': 117, 'historical': 136, 'revived': 57} · pages with reference footage links: 1335

## Last runs
- **audit** 2026-12-26T15:45:01Z · {"retired_or_merged_total": 137}
- **discover** 2026-12-26T15:49:49Z · {"harvested": 3662, "already_known": 2409, "dup_qid": 129, "dup_name": 123, "not_dance_like": 9, "queued_new": 0}
- **research** 2026-12-26T16:27:54Z · {"places_given_to_listed_dances": 40, "written_again_with_a_page_refused": 10, "kept_existing": 5, "researched_researched": 17, "llm_calls": 27, "llm_failures": 17, "llm_requests": 10, "llm_unanswered": 0}
- **qc** 2026-12-26T16:28:48Z · {"restriction_open": 1, "gate_publish": 9, "gate_reject": 2, "llm_calls": 13, "llm_failures": 0, "llm_requests": 12, "llm_unanswered": 0}
- **hero_qc** 2026-12-26T16:29:56Z · {"new_video_requeued": 7, "gone_film_requeued": 0, "videos_fetched": 12, "verdict_fail": 5, "evicted_for_recrawl": 4, "verdict_pass": 2, "replaced": 1, "llm_calls": 16, "llm_failures": 0, "llm_requests": 15, "llm_unanswered": 0}
- **build** 2026-12-26T16:31:06Z · {"cleaned_rows_tutorial_results": 0, "cleaned_rows_hero_results": 0, "cleaned_rows_viral_results": 0, "cleaned_rows_pedagogy": 0, "cleaned_rows_research_results": 0, "retired_by_audit": 122, "written_from_a_page_about_something_else": 52, "pages_a_rule_cannot_judge_waiting_for_a_reading": 253, "new_rejected_hidden": 503, "new_publish": 997, "existing_research_rejected": 105, "existing_reject": 105, "existing_publish": 607, "new_review_hidden": 338, "existing_review": 114, "published_gate_closed_for_a_page_about_something_else": 52, "country_corrected": 36, "region_corrected": 24, "deep_profile_compositions_not_shown": 1166, "deep_profile_section_names_corrected": 8, "deep_profile_teaching_withheld": 436, "ritual_and_sacred_read_as_open": 100, "deep_profile_steps_not_shown": 397, "teaching_held_own": 416, "teaching_held_unread": 20, "teaching_held_family": 8, "teaching_held_same_dance": 36, "records_of_withheld_dances_held_to_the_rule": 3, "withheld_lesson_studies_set_aside": 1, "withheld_dances_whose_found_lessons_were_emptied": 1, "withheld_counts_no_longer_set_side_by_side": 1, "patterns_of_withheld_dances_taken_out": 1}
- **sync** 2026-12-26T17:57:21Z · {"patched": 8, "inserted_publish": 1, "patch_nomatch": 2}
