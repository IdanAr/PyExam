# Exam Quality Overhaul — Design Spec

**Date:** 2026-04-22  
**Scope:** Three coordinated improvements to `generator.py`, `history.py`, and `tests/`

---

## 1. Issue 1 — MCQ Empty Answer Bug

### Root Cause

`_fix_mcq_code_answers` (`generator.py:203`) executes each MCQ code snippet via `run_code`. If the snippet runs successfully but produces no printed output, `run_code` returns `("", True)`. The variable `actual` is `""`. No option matches `""`, so the `else` fallback fires:

```python
q["options"][correct_letter] = actual  # sets option text to ""
```

The `correct` letter pointer remains valid, but the option it points to now reads `""` — the empty answer the user sees in the UI.

### Fix

**Part 1 — `_fix_mcq_code_answers` guard:**  
Add `if not actual: continue` immediately after `actual = output`. A snippet that prints nothing cannot be reconciled against the four options; skip it entirely.

**Part 2 — `generate_exam` structural validation:**  
After `json.loads` succeeds and the 20/6 count check passes, validate every MCQ:
- `q["correct"]` must be in `{"A", "B", "C", "D"}`
- All four option texts (`q["options"]["A"]` through `D`) must be non-empty strings

If any MCQ fails this check, treat the response as malformed and allow the retry loop to attempt again. After two failures, raise `ValueError` as before.

### New Tests (`tests/test_generator.py`)

| Test | Scenario | Expected |
|------|----------|----------|
| `test_fix_mcq_empty_output_skips_reconciliation` | Snippet runs but prints nothing | Question dict untouched |
| `test_fix_mcq_whitespace_only_output_skips` | Snippet output is only whitespace | Question dict untouched |
| `test_generate_exam_rejects_empty_correct_field` | Claude returns `"correct": ""` on one MCQ | `ValueError` raised after 2 retries |
| `test_generate_exam_rejects_empty_option_text` | Claude returns `"A": ""` on one MCQ | `ValueError` raised after 2 retries |

---

## 2. Issue 2 — Question Diversity & Adaptive Difficulty

### Approach: Claude Self-Tagging + Concept Normalization

Claude is extended to tag each question with a `concept` slug. History stores these slugs. Mastered concept slugs drive the exclusion list and per-topic difficulty targets. The MCQ difficulty distribution adapts to overall mastery level.

### 2a. JSON Schema Change

The generation prompt adds `concept` to both MCQ and code question schemas:

```json
{
  "subject": "Data Structures",
  "concept": "list-append-vs-extend",
  "question": "...",
  "options": {...},
  "correct": "B"
}
```

`concept` must be a short hyphenated slug (e.g. `"dataframe-groupby-mean"`, `"set-uniqueness"`). Claude is instructed to choose a slug that names the single specific Python concept or method being tested.

### 2b. Concept Normalization (`history.py`)

New function `normalize_concept(tag: str, known_concepts: set[str], threshold: float = 0.8) -> str`:

1. Normalize format: `tag.lower().strip().replace(" ", "-").replace("_", "-")`
2. Run `difflib.get_close_matches(normalized, known_concepts, n=1, cutoff=threshold)`
3. If a match is found, return the canonical form; otherwise return the new normalized tag and add it to the known set.

`known_concepts` is derived from all concept slugs already stored in history at save time, so the canonical set grows organically across sessions.

### 2c. History Data Model

Two new fields per history entry:

```json
{
  "generated_at": "...",
  "questions": ["fingerprint1", "fingerprint2"],
  "concepts": ["list-append-vs-extend", "dict-pop-return"],
  "mastered": ["fingerprint1"],
  "mastered_concepts": ["list-append-vs-extend"]
}
```

`concepts` is populated by `save_exam_to_history` (one tag per question, normalized).  
`mastered_concepts` is populated by `save_correct_answers` (tags for correctly-answered questions only).

### 2d. Adaptive Difficulty Functions (`history.py`)

**`compute_difficulty_targets(history: list[dict]) -> dict[str, str]`**  
For each of the six topics, compute `mastered_concept_count / total_seen_concept_count` for that topic. Map ratio to a directive string:

| Mastery ratio | Directive |
|---------------|-----------|
| 0–40% | `"easy and medium"` |
| 40–70% | `"medium and hard"` |
| 70%+ | `"hard only"` |

If a topic has no history, returns `"easy and medium"` (default).

**`compute_difficulty_distribution(history: list[dict]) -> tuple[int, int, int]`**  
Compute overall mastery % = total mastered MCQ fingerprints / total unique MCQ fingerprints seen across all history entries. MCQ fingerprints are plain question text strings; code question fingerprints (`subject + "\n" + prompt`) are excluded from this count since they are not MCQs. Map to `(easy, medium, hard)` counts for the 20 MCQs:

| Overall mastery | easy | medium | hard |
|-----------------|------|--------|------|
| 0–30% | 6 | 10 | 4 |
| 30–60% | 4 | 9 | 7 |
| 60–80% | 2 | 8 | 10 |
| 80%+ | 0 | 5 | 15 |

### 2e. Prompt Injection (`generator.py`)

`generate_exam` computes and appends three new sections to the prompt (alongside the existing exclusion block):

```
MASTERED CONCEPTS — do not generate questions for any of these:
- list-append-vs-extend
- dict-pop-return
...

DIFFICULTY TARGETS — use the specified difficulty level for each topic:
- Variables & Data Types: hard only
- Data Structures: medium and hard
- Control Flow: easy and medium
...

DIFFICULTY DISTRIBUTION — for this session's 20 MCQs use:
- Easy: 2, Medium: 8, Hard: 10
```

The hardcoded `"Vary difficulty: 6 easy, 10 medium, 4 hard"` line in `_GENERATION_PROMPT` is replaced with a placeholder note that the actual distribution is injected at runtime.

`generate_exam` calls two separate functions to build these sections:
- `build_exclusion_list(history)` → fingerprints for the `MASTERED QUESTIONS` section
- `build_mastered_concepts(history)` → concept slugs for the `MASTERED CONCEPTS` section

`build_mastered_concepts` is a new function in `history.py` (not a change to `build_exclusion_list`), keeping the two concerns separate and the existing call signature stable.

---

## 3. Issue 3 — History Mechanism Restructure

### 3a. Code Question Fingerprint

**Current (weak):** `q.get("expected_output", "")` — non-unique; `"Hello World"` or `"5"` can match multiple different questions.

**New:** `q.get("subject", "") + "\n" + q.get("prompt", "")` — unique per question, meaningful for Claude's exclusion reasoning.

This change affects `save_exam_to_history` and `save_correct_answers` in `history.py`.

### 3b. Exclusion List Restructure (`build_exclusion_list`)

**Current problem:** The shuffle is applied to `all_questions` (mastered + failed pooled together). This can accidentally drop mastered questions from the exclusion list, allowing repeated solved content.

**New logic — two separate categories:**

- **Mastered fingerprints** → always in the exclusion list. `shuffle_factor` applies here only: a small fraction of mastered questions are randomly allowed back in, enabling long-term reinforcement from a fresh angle.
- **Failed fingerprints** (= questions seen but not in mastered) → **never in the exclusion list**. Claude can naturally revisit these topics without being forced to.

```
all_mastered_set = union of all mastered fingerprints across history (deduplicated)
all_mastered_concepts = union of all mastered_concepts across history (deduplicated)

apply shuffle_factor to all_mastered only:
    keep round(len(all_mastered) * (1 - shuffle_factor)) entries

return: shuffled_mastered_fingerprints  (concept slugs returned separately by build_mastered_concepts)
```

The exclusion section in the generated prompt is renamed from `"RECENTLY USED QUESTIONS — do not repeat"` to `"MASTERED QUESTIONS — do not repeat"` to accurately reflect the semantics.

### 3c. Backward Compatibility

Existing history entries without `concepts` or `mastered_concepts` fields are handled gracefully — both functions treat missing fields as empty lists with `entry.get("concepts", [])` / `entry.get("mastered_concepts", [])`.

---

## Data Flow Summary

```
generate_exam(history)
  ├─ build_exclusion_list(history)     → mastered fingerprints (exclusion)
  ├─ compute_difficulty_targets(history) → per-topic difficulty directives
  ├─ compute_difficulty_distribution(history) → easy/medium/hard counts
  └─ calls Claude with enriched prompt

  Claude returns exam JSON with concept slugs on every question

  _fix_mcq_code_answers()   [guards empty output now]
  _fix_code_expected_outputs()

save_exam_to_history(exam)
  └─ normalize_concept() per question → stores concepts[]

save_correct_answers(exam, mcq_results, code_results)
  └─ stores mastered[] (fingerprints) + mastered_concepts[]
```

---

## Files Changed

| File | Change summary |
|------|----------------|
| `generator.py` | Empty-output guard in `_fix_mcq_code_answers`; MCQ validation in `generate_exam`; dynamic difficulty/concept injection |
| `history.py` | `normalize_concept`; `build_mastered_concepts`; new fields in save functions; `compute_difficulty_targets`; `compute_difficulty_distribution`; restructured `build_exclusion_list` |
| `tests/test_generator.py` | 4 new MCQ bug tests; tests for concept injection in prompt |
| `tests/test_history.py` | Tests for `normalize_concept`, concept storage, new exclusion list logic, both new compute functions |

**No changes to:** `evaluator.py`, `server.py`, `Pyxam.html`
