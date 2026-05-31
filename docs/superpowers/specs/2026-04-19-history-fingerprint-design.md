# History Fingerprint & Mastered Questions Design

**Goal:** Make the question history exclusion mechanism effective by storing meaningful question fingerprints (not generic text), and add a mastered-questions layer that permanently excludes correctly-answered questions for the duration of the 10-exam rolling window.

**Architecture:** Two targeted changes to `history.py` (richer MCQ storage + new `save_correct_answers` function + updated `build_exclusion_list`), one updated import and two new lines in `exam.ipynb`.

**Tech Stack:** Python stdlib, existing `history.py`, `exam.ipynb` Cells 1 and 8.

---

## Problem Being Solved

MCQ questions with a `code_snippet` field currently store only their generic question text (e.g. "What does the following code output?") in history. This string is identical across many questions and useless as an exclusion signal — Claude cannot tell what specific code was involved. The `code_snippet` content is the unique identifier and must be included.

---

## Change 1: MCQ Fingerprint Fix — `save_exam_to_history`

**Rule:** When extracting MCQ question text for storage, check for a non-empty `code_snippet`:
- If `code_snippet` is present and non-empty: store `question + "\n" + code_snippet`
- If `code_snippet` is absent or empty: store `question` as-is (theory/best-practice questions)

**Before:**
```python
[q.get("question", "") for q in exam.get("mcq", []) if q.get("question")]
```

**After:**
```python
[
    (q["question"] + "\n" + q["code_snippet"]).strip()
    if q.get("code_snippet", "").strip()
    else q["question"]
    for q in exam.get("mcq", [])
    if q.get("question")
]
```

Code questions (`expected_output`) are unchanged.

---

## Change 2: Mastered Questions — Data Structure

Each history entry gains an empty `"mastered"` list at creation time:

```json
{
  "generated_at": "2026-04-19T10:00:00",
  "questions": [
    "What is a list?",
    "What does the following code output?\nx = [1, 2, 3]\nprint(x[1])"
  ],
  "mastered": []
}
```

`mastered` is populated after the exam is graded (see Change 3). It uses the same fingerprint format as `questions`.

---

## Change 3: New Function — `save_correct_answers`

```python
def save_correct_answers(
    exam: dict,
    mcq_results: list[dict],
    code_results: list[dict],
    path: Path = HISTORY_PATH,
) -> None:
```

**Logic:**
1. Load history from disk
2. If history is empty, return (no entry to update)
3. Take the last entry (`history[-1]`) — this always corresponds to the exam just graded
4. Build the mastered list:
   - For each MCQ question `i` where `mcq_results[i]["correct"] == True`: append the fingerprint (`question + "\n" + code_snippet` if snippet present, else `question`)
   - For each code question `i` where `code_results[i]["score"] >= 8`: append `expected_output`
5. Set `history[-1]["mastered"] = mastered_questions`
6. Write back to disk atomically (same `.tmp` + `replace` pattern with retry)

**Edge cases:**
- Use `zip(exam["mcq"], mcq_results)` and `zip(exam["code"], code_results)` — naturally handles result lists shorter than the exam lists by stopping at the shorter one
- Empty mastered list (user got everything wrong): sets `mastered: []`, no harm

---

## Change 4: Updated `build_exclusion_list`

Mastered questions are **always** included in the exclusion list (no shuffle). Regular questions remain subject to the 20% shuffle factor.

```python
def build_exclusion_list(history: list[dict], shuffle_factor: float = 0.2) -> list[str]:
    shuffle_factor = max(0.0, min(1.0, shuffle_factor))
    
    all_questions = [q for entry in history for q in entry.get("questions", [])]
    all_mastered = [q for entry in history for q in entry.get("mastered", [])]
    
    # Regular questions: subject to shuffle
    if all_questions and shuffle_factor < 1.0:
        keep_count = round(len(all_questions) * (1 - shuffle_factor))
        shuffled = random.sample(all_questions, keep_count)
    elif shuffle_factor >= 1.0:
        shuffled = []
    else:
        shuffled = all_questions
    
    # Mastered questions: always included, deduplicated against shuffled
    shuffled_set = set(shuffled)
    return shuffled + [q for q in all_mastered if q not in shuffled_set]
```

The deduplication ensures a question that appears in both `questions` and `mastered` isn't listed twice.

---

## Change 5: Notebook — Cell 1 and Cell 8

**Cell 1** — add `save_correct_answers` to the import:
```python
from history import load_history, save_exam_to_history, save_correct_answers
```

**Cell 8** (`_on_submit`) — after `evaluate_exam` returns and results are rendered, add:
```python
save_correct_answers(_state["exam"], results["mcq_results"], results["code_results"])
_history[:] = load_history()
```

---

## Testing — `tests/test_history.py` additions

- `test_save_exam_stores_code_snippet_with_question` — MCQ with non-empty `code_snippet` stores combined fingerprint
- `test_save_exam_theory_question_no_snippet` — MCQ with empty `code_snippet` stores question text only
- `test_save_correct_answers_creates_mastered_list` — MCQ correct=True and code score≥8 appear in `mastered`
- `test_save_correct_answers_excludes_wrong_answers` — MCQ correct=False and code score<8 do not appear in `mastered`
- `test_save_correct_answers_code_threshold` — score=7 excluded, score=8 included, score=10 included
- `test_save_correct_answers_updates_last_entry` — updates `history[-1]`, not an earlier entry
- `test_save_correct_answers_empty_history` — returns without error when history is empty
- `test_build_exclusion_list_mastered_always_included` — mastered questions appear even when shuffle_factor=1.0 removes all regular questions
- `test_build_exclusion_list_no_duplicates` — question in both `questions` and `mastered` appears only once

---

## Verification

1. `pytest tests/test_history.py -v` — all tests pass
2. `pytest tests/ -v` — full suite passes
3. Generate an exam in Voila, answer some questions correctly, submit
4. Open `question_history.json` — last entry has non-empty `"mastered"` list and MCQ entries with code snippets show `question\ncode` format
5. Generate a second exam — correctly-answered questions from exam 1 do not appear
