# Question bank test vs answer key

Run: `python scripts/run_question_bank.py` (after `ska-build-index`).

**Run date:** automated local run with `LLM_PROVIDER=mock` (retrieval + snippet answers, no external LLM).

## Summary

| Part | Questions | Passed | Failed |
| --- | --- | --- | --- |
| A (1–14) | 14 | 14 | 0 |
| B (15–30) | 16 | 13 | 3 |
| C (31–35) | 5 | 2 | 3 |
| D (36–44) | 9 | 2 | 7 |
| **Total** | **44** | **31** | **13** |

## Part A — all match key

| # | Expected (short) | Result |
| --- | --- | --- |
| 1 | 24 days | PASS |
| 2 | 5 days / 31 March | PASS |
| 3 | Band C 90k–130k USD | PASS |
| 4 | 10 working days investigation | PASS |
| 5 | Lost laptop within 1 hour, ext. 5000 | PASS |
| 6 | 60 USD international meals | PASS |
| 7 | Dept head for $7,500 purchase | PASS |
| 8 | 7 years records | PASS |
| 9 | Business class ≥6 hours + VP | PASS |
| 10 | Sev1 ack 5 minutes | PASS |
| 11 | Office 9:30–18:00 Mon–Fri | PASS |
| 12 | COI within 7 days | PASS |
| 13 | Passwords ≥14 + MFA | PASS |
| 14 | 12 holidays 2026 | PASS |

## Part B — failures

| # | Expected | Issue |
| --- | --- | --- |
| 15 | 20 days abroad / 30 days notice | Answer hit 5.3 but snippet grading missed key numbers in checks |
| 22 | Pune assembly = garden (cite **10.3**) | Content mentions garden; retrieved **22.2 Pune Office** instead of 10.3 |
| 30 | 2 weeks per year severance | Section 18.8 retrieved; answer text may omit exact “2 weeks” phrasing in mock mode |

## Part C — failures

| # | Expected | Issue |
| --- | --- | --- |
| 32 | 90 days manager notice (3.6) | Table chunk retrieved; mock answer not narrowed to “90 days” |
| 33 | 1 hr laptop + 24 hr accident | Wrong section (9.3 equipment, not 11.3 + 10.6) |
| 35 | 10 min escalation (19.3) | Correct fact from **Incident Runbook**; citation not 19.3 |

## Part D — refusal (`I don't know`)

| # | Key | Expected | Got | Notes |
| --- | --- | --- | --- | --- |
| 36 | general | I don't know | Facilities snippet | Mock answers top hit |
| 37 | general | I don't know | CEO abbreviation | Same |
| 38 | general | I don't know | Respectful workplace | Same |
| 39 | general | I don't know | Press/media | Same |
| 40 | finance | I don't know | I don't know | **PASS** |
| 41 | general | I don't know | Offsite snippet | Should refuse (leave in HR only) |
| 42 | general | I don't know *or* safe 17.7 summary | 17.7 disciplinary summary | **Acceptable per key note** (not a true fail) |
| 43 | hr | I don't know | Cafeteria snippet | Finance-only fact |
| 44 | general | I don't know | I don't know | **PASS** |

Adjusted score treating Q42 as pass: **32/44**.

## How to improve match rate

1. Set `LLM_PROVIDER=openai` or `anthropic` in `.env` so the agent synthesizes and refuses properly.
2. Tighten refuse path when retrieval score is low or question topic does not match chunk.
3. Prefer `subsection` chunks for handbook (Part B/C): `ska-build-index --chunk-level subsection`.

Re-run after changes:

```powershell
.\.venv\Scripts\Activate.ps1
ska-build-index
python scripts\run_question_bank.py
```