# QA fix release - what changed

Every item below was found by the QA audit (CODEFIGHT_QA_Test_Report.xlsx) and re-tested after the fix.

## High
| ID | Problem | Fix |
|---|---|---|
| BUG-001 | Parallel "finish" calls paid XP twice | `services.finish_attempt` claims the attempt with one atomic `UPDATE ... WHERE finished_at IS NULL`; XP uses `F()`; endpoint retries on SQLite locks |
| BUG-006 | Quiz stuck when Finish failed | `quiz.js` sets `finished` only after success, shows a toast, allows retry |
| CFG-01 | HTTPS redirect loop behind a proxy | `TRUST_PROXY=1` enables `SECURE_PROXY_SSL_HEADER`; HSTS added |
| CFG-02 | DEBUG on / public SECRET_KEY by default | DEBUG defaults to off; production refuses to start without `DJANGO_SECRET_KEY`; `manage.py` local commands default to DEBUG=1 |

## Medium
BUG-002 API 500s -> strict input validation (`_body`, `_int`), JSON 4xx/5xx for `/api/` | BUG-003 XP lost on abandoned quiz -> XP counted over finished attempts only | BUG-004 leaderboard mismatch -> finished attempts only, tie-break by name | BUG-005 `hidden` attribute ignored -> `[hidden]{display:none!important}` | BUG-007 endless skeleton -> error + Retry button | BUG-008 misleading session error -> "session expired" message | BUG-009 raw HTML in tab titles -> plain-text titles | BUG-010/011 password-reset pages rewritten (separate done / complete / invalid-link states) | BUG-012 `aria-checked` on quiz options | BUG-013/014/015 mobile overflow fixes | BUG-016 inactive languages blocked everywhere | BUG-017 import needs add-permission | BUG-018 import reads UTF-8/UTF-16/ANSI and has a size limit | BUG-021 login + admin lockout | BUG-024 avatar limits, shown in the menu, served from /media/ | BUG-027 all UI/server/JS strings and Django form labels localised (EN/TA/HI) | CFG-03 CSP, HSTS, Chart.js self-hosted, pinned `requirements.lock` | CFG-04 client IP helper (`TRUST_PROXY`) and optional shared cache (`REDIS_URL`)

## Low
BUG-019 XP range 1-100 in importer | BUG-020 daily challenge shows "already played" after reload | BUG-022 unique required email, reserved usernames, 30-char usernames | BUG-023 attempts expire after 2 h | BUG-025 one view per session, atomic counter | BUG-026 no internal text in errors | BUG-028 Escape closes menu / language dropdown | BUG-029 JSON 401 for guests on API | BUG-031 touch targets >= 24 px | BUG-032 N+1 and unused queries removed | WhiteNoise + GZip

## Not changed on purpose
* BUG-030 (answers are shown after each question and attempts are unlimited) is a product decision, left as is.
* Only 11 sample questions exist: import your real question bank with `python manage.py import_questions` or the admin import page.
* 500 level titles still need Tamil/Hindi text (they fall back to English).
* 2FA for the admin is not included.
