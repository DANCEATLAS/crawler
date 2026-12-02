# Dancing Atlas pipeline status
_Generated 2026-12-02T05:15:41Z · pipeline v3.3_

## The starting line
- **Active-ready profiles: 83** · one item short: 107 · two short: 91 · published: 818 · in the atlas: 1490. See ACTIVE_READY.md.
- Writing engine: on. Last research run wrote 67 profiles (2026-12-02).

## Teaching research (for the Best Dance Friend)
- Teachers ranked by learners' words: 856 · method studied: 187 lessons of 171 teachers · research notes with checked quotes: 77 of 90 topics and 30 papers · practices with two or more kinds of evidence: 35. See BDF_TEACHING_SYSTEM.md.

## Catalogue (Supabase)
- Dances: **1719** · with hero video: **1239** · content_ready: 0 · publish gate: 0 · sacred: 0 · UNESCO refs: 24
- Viral challenges: 154

## Catalogue audit
- Retired/merged: 137 · judged: 919 of 1014

## Crawler
- Hero results on file: 1513 · statuses: {'qc_replaced': 271, 'crowd_wisdom_confident': 957, 'qc_failed_pending_recrawl': 172, 'crowd_wisdom_weak': 112, 'restored': 1}
- Hero QC verdicts: {'pass': 1341, 'fail': 172} (checked 1513)

## Discovery → research → QC
- Candidates: {'researched': 1018, 'duplicate_of': 21, 'no_sources': 2, 'screened_out': 41, 'queued': 720}
- Research index: {'researched': 1446, 'no_sources': 78, 'llm_failed': 4}
- Legacy presentation fields complete (not interactive readiness): 363 of 1446 researched
- What classes still lack most (count of researched pages missing it): footwork_with_counts 1341, recordings 1235, images 1065, tempo_or_meter 940, lesson_ladder 909, posture 827, footage 749, arms_and_hands 712
- QC gates: {'reject': 317, 'publish': 829, 'review': 307}
- Active Profile dossiers: 1673; ready for activation: 0; runtime active: 0. See ACTIVE_PROFILE_REPORT.md.
- Editor notes open: 0 · pages with editor-added sources: 6
- Presentation assets: episode packs 826 (0 complete, 9 polished) · translations 6 across 12 languages · teaching playbook from 520 lessons (`ULTIMATE_TEACHER.md`, `MOVIE_PHASE.md`)

## Closest to legacy presentation completeness (for the weekly editor pass: find the missing items, add sources to pipeline_state/sources_extra.json)

- neo-burlesque (17/18): missing footwork_with_counts
- bachata (16/18): missing lesson_ladder, images
- indonesian-dance (16/18): missing footwork_with_counts, recordings
- assamese-folk-dance (15/18): missing footwork_with_counts, recordings, footage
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
- pungmul (15/18): missing footwork_with_counts, hooks, recordings

- Tradition status (schema 5 records): {'living': 1164, 'unknown': 95, 'historical': 83, 'revived': 36} · pages with reference footage links: 598

## Last runs
- **audit** 2026-12-02T03:05:45Z · {"retired_or_merged_total": 137}
- **discover** 2026-12-02T03:06:11Z · {"harvested": 3631, "already_known": 2329, "dup_qid": 117, "dup_name": 137, "not_dance_like": 10, "queued_new": 56}
- **research** 2026-12-02T04:07:31Z · {"researched_researched": 67, "researched_llm_failed": 2, "kept_existing": 1, "llm_calls": 89, "llm_failures": 27, "llm_requests": 62, "llm_unanswered": 0}
- **qc** 2026-12-02T04:23:57Z · {"restriction_open": 37, "restriction_failed": 1, "restriction_restricted": 1, "restriction_unclear": 1, "tradition_read": 10, "tradition_unknown": 1, "tradition_failed": 1, "gate_publish": 71, "gate_review": 15, "gate_reject": 12, "llm_calls": 164, "llm_failures": 4, "llm_requests": 159, "llm_unanswered": 2, "llm_unserved": 2}
- **hero_qc** 2026-12-02T04:29:48Z · {"new_video_requeued": 31, "videos_fetched": 97, "verdict_fail": 30, "evicted_for_recrawl": 26, "verdict_pass": 10, "replaced": 4, "llm_calls": 84, "llm_failures": 0, "llm_requests": 83, "llm_unanswered": 0}
- **build** 2026-12-02T04:30:25Z · {"retired_by_audit": 122, "new_rejected_hidden": 253, "new_publish": 598, "existing_research_rejected": 64, "existing_reject": 64, "existing_publish": 220, "new_review_hidden": 204, "existing_review": 93, "country_corrected": 19, "region_corrected": 13}
- **sync** 2026-12-02T05:15:39Z · {"patched": 50, "inserted_review": 15, "skipped_reject_new": 11, "inserted_publish": 21, "patch_nomatch": 1}
- **report** 2026-12-01T01:19:42Z · {"review_items": 597}
