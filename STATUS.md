# Dancing Atlas pipeline status
_Generated 2026-12-02T09:37:36Z · pipeline v3.3_

## The starting line
- **Active-ready profiles: 97** · one item short: 110 · two short: 97 · published: 838 · in the atlas: 1493. See ACTIVE_READY.md.
- Writing engine: on. Last research run wrote 66 profiles (2026-12-02).

## Teaching research (for the Best Dance Friend)
- Teachers ranked by learners' words: 900 · method studied: 195 lessons of 179 teachers · research notes with checked quotes: 77 of 90 topics and 34 papers · practices with two or more kinds of evidence: 36. See BDF_TEACHING_SYSTEM.md.

## Catalogue (Supabase)
- Dances: **1733** · with hero video: **1256** · content_ready: 0 · publish gate: 0 · sacred: 0 · UNESCO refs: 24
- Viral challenges: 154

## Catalogue audit
- Retired/merged: 137 · judged: 919 of 1014

## Crawler
- Hero results on file: 1520 · statuses: {'qc_replaced': 273, 'crowd_wisdom_confident': 967, 'qc_failed_pending_recrawl': 167, 'crowd_wisdom_weak': 112, 'restored': 1}
- Hero QC verdicts: {'pass': 1353, 'fail': 167} (checked 1520)

## Discovery → research → QC
- Candidates: {'researched': 1055, 'duplicate_of': 21, 'no_sources': 2, 'screened_out': 41, 'queued': 684}
- Research index: {'researched': 1502, 'no_sources': 78, 'llm_failed': 7}
- Legacy presentation fields complete (not interactive readiness): 375 of 1502 researched
- What classes still lack most (count of researched pages missing it): footwork_with_counts 1398, recordings 1285, images 1108, tempo_or_meter 984, lesson_ladder 957, posture 869, footage 780, arms_and_hands 753
- QC gates: {'reject': 348, 'publish': 849, 'review': 312}
- Active Profile dossiers: 1676; ready for activation: 0; runtime active: 0. See ACTIVE_PROFILE_REPORT.md.
- Editor notes open: 0 · pages with editor-added sources: 6
- Presentation assets: episode packs 846 (1 complete, 9 polished) · translations 6 across 12 languages · teaching playbook from 546 lessons (`ULTIMATE_TEACHER.md`, `MOVIE_PHASE.md`)

## Closest to legacy presentation completeness (for the weekly editor pass: find the missing items, add sources to pipeline_state/sources_extra.json)

- neo-burlesque (17/18): missing footwork_with_counts
- bachata (16/18): missing lesson_ladder, images
- indonesian-dance (16/18): missing footwork_with_counts, recordings
- assamese-folk-dance (15/18): missing footwork_with_counts, recordings, footage
- boogaloo (15/18): missing footwork_with_counts, lesson_ladder, images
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

- Tradition status (schema 5 records): {'living': 1211, 'unknown': 95, 'historical': 92, 'revived': 36} · pages with reference footage links: 625

## Last runs
- **audit** 2026-12-02T07:01:26Z · {"retired_or_merged_total": 137}
- **discover** 2026-12-02T07:01:56Z · {"harvested": 3632, "already_known": 2385, "dup_qid": 117, "dup_name": 137, "not_dance_like": 10, "queued_new": 1}
- **research** 2026-12-02T07:56:22Z · {"researched_researched": 66, "researched_llm_failed": 4, "llm_calls": 122, "llm_failures": 60, "llm_requests": 64, "llm_unanswered": 2}
- **qc** 2026-12-02T08:19:06Z · {"restriction_open": 37, "restriction_unclear": 1, "restriction_failed": 1, "restriction_restricted": 1, "gate_publish": 63, "gate_review": 5, "gate_reject": 31, "llm_calls": 152, "llm_failures": 15, "llm_requests": 138, "llm_unanswered": 2, "llm_unserved": 2}
- **hero_qc** 2026-12-02T08:22:32Z · {"new_video_requeued": 20, "videos_fetched": 58, "verdict_fail": 17, "evicted_for_recrawl": 15, "replaced": 2, "verdict_pass": 10, "llm_calls": 49, "llm_failures": 0, "llm_requests": 48, "llm_unanswered": 0}
- **build** 2026-12-02T08:23:18Z · {"retired_by_audit": 122, "new_rejected_hidden": 284, "new_publish": 601, "existing_research_rejected": 64, "existing_reject": 64, "existing_publish": 237, "new_review_hidden": 208, "existing_review": 94, "country_corrected": 20, "region_corrected": 13}
- **sync** 2026-12-02T09:37:34Z · {"patched": 52, "patch_nomatch": 2, "skipped_reject_new": 31, "inserted_publish": 11, "inserted_review": 3}
- **report** 2026-12-02T05:15:42Z · {"review_items": 624}
