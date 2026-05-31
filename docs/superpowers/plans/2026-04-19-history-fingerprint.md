# History Fingerprint & Mastered Questions Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Fix MCQ question storage to include code snippets as unique fingerprints, and add a mastered-questions layer that permanently excludes correctly-answered questions within the 10-exam rolling window.

**Architecture:** Three changes to `history.py` (fingerprint fix in `save_exam_to_history`, new `save_correct_answers`, updated `build_exclusion_list`) and two notebook cell updates. All changes are tested TDD-first in `tests/test_history.py`.

**Tech Stack:** Python stdlib, `history.py`, `exam.ipynb` Cells 1 and 8.

---

### Task 1: MCQ fingerprint fix + `mastered: []` field in `save_exam_to_history`

**Files:**
- Modify: `history.py` (`save_exam_to_history` function)
- Modify: `tests/test_history.py`

- [ ] **Step 1: Write three failing tests**

Add to `tests/test_history.py`:

```python
def test_save_exam_stores_code_snippet_with_question(tmp_path):
    p = tmp_path / "history.json"
    exam = {
        "mcq": [
            {
                "subject": "Test",
                "question": "What does the following code output?",
                "code_snippet": "x = [1, 2, 3]\nprint(x[1])",
                "options": {"A": "1", "B": "2", "C": "3", "D": "Error"},
                "correct": "B",
            }
        ],
        "code": [],
    }
    save_exam_to_history(exam, p)
    history = load_history(p)
    expected = "What does the following code output?\nx = [1, 2, 3]\nprint(x[1])"
    assert expected in history[0]["questions"]


def test_save_exam_theory_question_no_snippet(tmp_path):
    p = tmp_path / "history.json"
    exam = {
        "mcq": [
            {
                "subject": "Test",
                "question": "What is the difference between a list and a tuple?",
                "code_snippet": "",
                "options": {"A": "a", "B": "b", "C": "c", "D": "d"},
                "correct": "A",
            }
        ],
        "code": [],
    }
    save_exam_to_history(exam, p)
    history = load_history(p)
    stored = history[0]["questions"]
    assert "What is the difference between a list and a tuple?" in stored
    # No code_snippet appended — no newline in the stored string
    match = [q for q in stored if "difference" in q]
    assert len(match) == 1
    assert "\n" not in match[0]


def test_save_exam_entry_has_mastered_field(tmp_path):
    p = tmp_path / "history.json"
    save_exam_to_history(_make_exam(), p)
    history = load_history(p)
    assert "mastered" in history[0]
    assert history[0]["mastered"] == []
```

- [ ] **Step 2: Run to confirm they fail**

```
cd "C:\Users\idan\Desktop\Idan\Personal\Claude\CoWork\Python Exam Prep" && pytest tests/test_history.py::test_save_exam_stores_code_snippet_with_question tests/test_history.py::test_save_exam_theory_question_no_snippet tests/test_history.py::test_save_exam_entry_has_mastered_field -v
```

Expected: all 3 FAIL.

- [ ] **Step 3: Update `save_exam_to_history` in `history.py`**

Replace the `questions` extraction and `entry` dict with:

```python
def save_exam_to_history(exam: dict, path: Path = HISTORY_PATH) -> None:
    questions = (
        [
            (q["question"] + "\n" + q["code_snippet"]).strip()
            if q.get("code_snippet", "").strip()
            else q["question"]
            for q in exam.get("mcq", [])
            if q.get("question")
        ]
        + [q.get("expected_output", "") for q in exam.get("code", []) if q.get("expected_output")]
    )
    entry = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "questions": questions,
        "mastered": [],
    }
    history = load_history(path)
    history.append(entry)
    history = history[-MAX_HISTORY:]
    tmp = path.with_suffix(".tmp")
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(history, f, indent=2)
        for attempt in range(3):
            try:
                tmp.replace(path)
                break
            except PermissionError:
                if attempt == 2:
                    raise
                time.sleep(0.05)
    except Exception:
        if tmp.exists():
            tmp.unlink()
        raise
```

- [ ] **Step 4: Run all history tests to confirm 3 new pass and no regressions**

```
cd "C:\Users\idan\Desktop\Idan\Personal\Claude\CoWork\Python Exam Prep" && pytest tests/test_history.py -v
```

Expected: all tests PASS (12 existing + 3 new = 15 total).

---

### Task 2: New `save_correct_answers` function

**Files:**
- Modify: `history.py`
- Modify: `tests/test_history.py`

- [ ] **Step 1: Write five failing tests**

Add to `tests/test_history.py`. First add these two helper functions near the top of the file (after `_make_exam`):

```python
def _make_mcq_result(correct: bool) -> dict:
    return {"correct": correct, "correct_answer": "A", "explanation": ""}


def _make_code_result(score: int) -> dict:
    return {"score": score, "actual_output": "test", "explanation": ""}
```

Then add these tests:

```python
def test_save_correct_answers_creates_mastered_list(tmp_path):
    from history import save_correct_answers
    p = tmp_path / "history.json"
    exam = {
        "mcq": [
            {"question": "What is a list?", "code_snippet": "", "subject": "T",
             "options": {"A": "a", "B": "b", "C": "c", "D": "d"}, "correct": "A"},
            {"question": "What does the following code output?", "code_snippet": "print(1)",
             "subject": "T", "options": {"A": "a", "B": "b", "C": "c", "D": "d"}, "correct": "A"},
        ],
        "code": [
            {"subject": "T", "prompt": "Write code:", "expected_output": "Hello",
             "solution_code": "print('Hello')"},
        ],
    }
    save_exam_to_history(exam, p)
    mcq_results = [_make_mcq_result(True), _make_mcq_result(False)]
    code_results = [_make_code_result(9)]
    save_correct_answers(exam, mcq_results, code_results, p)
    history = load_history(p)
    assert "What is a list?" in history[-1]["mastered"]
    assert "Hello" in history[-1]["mastered"]
    assert "What does the following code output?\nprint(1)" not in history[-1]["mastered"]


def test_save_correct_answers_excludes_wrong_answers(tmp_path):
    from history import save_correct_answers
    p = tmp_path / "history.json"
    exam = {
        "mcq": [{"question": "Q1", "code_snippet": "", "subject": "T",
                 "options": {"A": "a", "B": "b", "C": "c", "D": "d"}, "correct": "A"}],
        "code": [{"subject": "T", "prompt": "Write:", "expected_output": "5",
                  "solution_code": "print(5)"}],
    }
    save_exam_to_history(exam, p)
    save_correct_answers(exam, [_make_mcq_result(False)], [_make_code_result(5)], p)
    history = load_history(p)
    assert history[-1]["mastered"] == []


def test_save_correct_answers_code_threshold(tmp_path):
    from history import save_correct_answers
    p = tmp_path / "history.json"
    exam = {
        "mcq": [],
        "code": [
            {"subject": "T", "prompt": "Write:", "expected_output": "score7", "solution_code": ""},
            {"subject": "T", "prompt": "Write:", "expected_output": "score8", "solution_code": ""},
            {"subject": "T", "prompt": "Write:", "expected_output": "score10", "solution_code": ""},
        ],
    }
    save_exam_to_history(exam, p)
    save_correct_answers(
        exam, [],
        [_make_code_result(7), _make_code_result(8), _make_code_result(10)],
        p,
    )
    history = load_history(p)
    assert "score7" not in history[-1]["mastered"]
    assert "score8" in history[-1]["mastered"]
    assert "score10" in history[-1]["mastered"]


def test_save_correct_answers_updates_last_entry(tmp_path):
    from history import save_correct_answers
    p = tmp_path / "history.json"
    exam1 = _make_exam(mcq_questions=["First exam question"])
    exam2 = _make_exam(mcq_questions=["Second exam question"])
    save_exam_to_history(exam1, p)
    save_exam_to_history(exam2, p)
    save_correct_answers(
        exam2,
        [_make_mcq_result(True), _make_mcq_result(True)],
        [_make_code_result(9)],
        p,
    )
    history = load_history(p)
    assert history[0]["mastered"] == []
    assert len(history[-1]["mastered"]) > 0


def test_save_correct_answers_empty_history(tmp_path):
    from history import save_correct_answers
    p = tmp_path / "no_history.json"
    save_correct_answers(
        _make_exam(),
        [_make_mcq_result(True)],
        [_make_code_result(9)],
        p,
    )
    # No error, and no file created (nothing to update)
    assert not p.exists()
```

- [ ] **Step 2: Run to confirm they fail**

```
cd "C:\Users\idan\Desktop\Idan\Personal\Claude\CoWork\Python Exam Prep" && pytest tests/test_history.py::test_save_correct_answers_creates_mastered_list tests/test_history.py::test_save_correct_answers_excludes_wrong_answers tests/test_history.py::test_save_correct_answers_code_threshold tests/test_history.py::test_save_correct_answers_updates_last_entry tests/test_history.py::test_save_correct_answers_empty_history -v
```

Expected: all 5 FAIL with `ImportError: cannot import name 'save_correct_answers'`.

- [ ] **Step 3: Add `save_correct_answers` to `history.py`**

Add after `save_exam_to_history`:

```python
def save_correct_answers(
    exam: dict,
    mcq_results: list[dict],
    code_results: list[dict],
    path: Path = HISTORY_PATH,
) -> None:
    history = load_history(path)
    if not history:
        return

    mastered = []
    for q, result in zip(exam.get("mcq", []), mcq_results):
        if result.get("correct"):
            fingerprint = (
                (q["question"] + "\n" + q["code_snippet"]).strip()
                if q.get("code_snippet", "").strip()
                else q["question"]
            )
            mastered.append(fingerprint)

    for q, result in zip(exam.get("code", []), code_results):
        if result.get("score", 0) >= 8:
            mastered.append(q["expected_output"])

    history[-1]["mastered"] = mastered

    tmp = path.with_suffix(".tmp")
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(history, f, indent=2)
        for attempt in range(3):
            try:
                tmp.replace(path)
                break
            except PermissionError:
                if attempt == 2:
                    raise
                time.sleep(0.05)
    except Exception:
        if tmp.exists():
            tmp.unlink()
        raise
```

- [ ] **Step 4: Run all history tests**

```
cd "C:\Users\idan\Desktop\Idan\Personal\Claude\CoWork\Python Exam Prep" && pytest tests/test_history.py -v
```

Expected: all 20 tests PASS.

---

### Task 3: Update `build_exclusion_list` — mastered questions always included

**Files:**
- Modify: `history.py`
- Modify: `tests/test_history.py`

- [ ] **Step 1: Write three failing tests**

Add to `tests/test_history.py`:

```python
def test_build_exclusion_list_mastered_always_included():
    history = [
        {"questions": ["q1", "q2", "q3"], "mastered": ["m1", "m2"]},
    ]
    result = build_exclusion_list(history, shuffle_factor=1.0)
    assert "m1" in result
    assert "m2" in result
    assert "q1" not in result
    assert "q2" not in result


def test_build_exclusion_list_no_duplicates():
    history = [
        {"questions": ["shared_q", "q2"], "mastered": ["shared_q", "m1"]},
    ]
    result = build_exclusion_list(history, shuffle_factor=0.0)
    assert result.count("shared_q") == 1
    assert "m1" in result
    assert "q2" in result


def test_build_exclusion_list_mastered_from_multiple_exams():
    history = [
        {"questions": ["q1"], "mastered": ["m1"]},
        {"questions": ["q2"], "mastered": ["m2"]},
    ]
    result = build_exclusion_list(history, shuffle_factor=1.0)
    assert sorted(result) == ["m1", "m2"]
```

- [ ] **Step 2: Run to confirm they fail**

```
cd "C:\Users\idan\Desktop\Idan\Personal\Claude\CoWork\Python Exam Prep" && pytest tests/test_history.py::test_build_exclusion_list_mastered_always_included tests/test_history.py::test_build_exclusion_list_no_duplicates tests/test_history.py::test_build_exclusion_list_mastered_from_multiple_exams -v
```

Expected: all 3 FAIL.

- [ ] **Step 3: Replace `build_exclusion_list` in `history.py`**

Replace the entire function with:

```python
def build_exclusion_list(history: list[dict], shuffle_factor: float = 0.2) -> list[str]:
    shuffle_factor = max(0.0, min(1.0, shuffle_factor))

    all_questions = [q for entry in history for q in entry.get("questions", [])]
    all_mastered = [q for entry in history for q in entry.get("mastered", [])]

    # Regular questions: subject to shuffle factor
    if all_questions and shuffle_factor < 1.0:
        keep_count = round(len(all_questions) * (1 - shuffle_factor))
        shuffled = random.sample(all_questions, keep_count)
    elif shuffle_factor >= 1.0:
        shuffled = []
    else:
        shuffled = all_questions  # empty list case

    # Mastered questions: always included, deduplicated
    shuffled_set = set(shuffled)
    return shuffled + [q for q in all_mastered if q not in shuffled_set]
```

- [ ] **Step 4: Run all history tests**

```
cd "C:\Users\idan\Desktop\Idan\Personal\Claude\CoWork\Python Exam Prep" && pytest tests/test_history.py -v
```

Expected: all 23 tests PASS. Verify existing tests still pass — especially `test_build_exclusion_list_full_shuffle` (entries without `mastered` key must still return `[]` since `all_mastered` will be empty).

- [ ] **Step 5: Run full test suite**

```
cd "C:\Users\idan\Desktop\Idan\Personal\Claude\CoWork\Python Exam Prep" && pytest tests/ -v
```

Expected: all tests PASS.

---

### Task 4: Wire `save_correct_answers` into `exam.ipynb`

**Files:**
- Modify: `exam.ipynb` (Cell 1 = `nb.cells[0]`, Cell 8 = `nb.cells[7]`)

- [ ] **Step 1: Write Cell 1 helper file**

Create `_cell1_new.py` in the project root with this exact content:

```python
import os
import threading
import time
import anthropic
import ipywidgets as widgets
from IPython.display import display
from dotenv import load_dotenv
from generator import load_notebooks, generate_exam
from evaluator import evaluate_exam
from history import load_history, save_exam_to_history, save_correct_answers

load_dotenv()
_client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
_notebook_text = load_notebooks()  # cached once at startup
_history = load_history()          # persisted across sessions
```

- [ ] **Step 2: Apply Cell 1 via nbformat**

Run this script from the project root:

```python
import nbformat, ast
with open("_cell1_new.py", encoding="utf-8") as f:
    src = f.read()
ast.parse(src)
nb = nbformat.read("exam.ipynb", as_version=4)
nb.cells[0].source = src
nbformat.write(nb, "exam.ipynb")
print("Cell 1 updated")
```

Delete `_cell1_new.py` after applying.

- [ ] **Step 3: Write Cell 8 helper file**

Create `_cell8_new.py` in the project root with this exact content:

```python
def _on_submit(btn):
    if _state["exam"] is None or _state.get("grading"):
        return
    _state["grading"] = True
    _state["running"] = False
    _submit_btn.disabled = True
    _status.value = "<i>Grading your exam\u2026 this may take 30\u201360 seconds.</i>"

    # Collect MCQ answers — radio options are "A. text", extract first char
    mcq_answers = {}
    for i, radio in enumerate(_state["mcq_widgets"]):
        if radio.value is not None:
            mcq_answers[i] = radio.value[0]  # "A. ..." → "A"

    code_answers = {i: ta.value for i, ta in enumerate(_state["code_widgets"])}

    try:
        results = evaluate_exam(_state["exam"], mcq_answers, code_answers, _client)
    except Exception as e:
        _status.value = f"<span style='color:red'>Grading failed: {e}</span>"
        _submit_btn.disabled = False
        _state["grading"] = False
        return

    _status.value = ""
    _render_results(results)
    save_correct_answers(_state["exam"], results["mcq_results"], results["code_results"])
    _history[:] = load_history()
    _state["grading"] = False


_submit_btn.on_click(_on_submit)
```

- [ ] **Step 4: Apply Cell 8 via nbformat**

Run this script from the project root:

```python
import nbformat, ast
with open("_cell8_new.py", encoding="utf-8") as f:
    src = f.read()
ast.parse(src)
nb = nbformat.read("exam.ipynb", as_version=4)
nb.cells[7].source = src
nbformat.write(nb, "exam.ipynb")
print("Cell 8 updated")
```

Delete `_cell8_new.py` after applying.

- [ ] **Step 5: Validate all notebook cells parse cleanly**

```python
import nbformat, ast
nb = nbformat.read("exam.ipynb", as_version=4)
for i, cell in enumerate(nb.cells):
    ast.parse(cell.source)
    print(f"Cell {i+1}: OK")
```

Expected: all 9 cells print OK.

- [ ] **Step 6: Run the full test suite**

```
cd "C:\Users\idan\Desktop\Idan\Personal\Claude\CoWork\Python Exam Prep" && pytest tests/ -v
```

Expected: all tests PASS.

---

## Verification

1. `pytest tests/ -v` — all tests pass
2. Restart Voila: `voila exam.ipynb`
3. Generate an exam, answer questions (get some right, some wrong), submit
4. Open `question_history.json` — last entry has:
   - MCQ entries with code snippets showing `question\ncode_snippet` format
   - Non-empty `"mastered"` list for correctly-answered questions
5. Generate a second exam — correctly-answered questions from exam 1 do not reappear
