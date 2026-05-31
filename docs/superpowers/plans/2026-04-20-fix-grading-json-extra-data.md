# Fix Grading JSON Extra-Data Error Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Fix `evaluate_exam()` so it correctly parses Claude's grading response even when extra text appears after the JSON object.

**Architecture:** Replace `json.loads(text)` with `json.JSONDecoder().raw_decode(text)`, which parses the first complete JSON object and ignores any trailing content. Also handle responses where the JSON doesn't start at position 0 (e.g., after stripping a partial code fence).

**Tech Stack:** Python stdlib `json`, pytest

---

## Root Cause

`evaluator.py:120` calls `json.loads(text)` which throws `json.JSONDecodeError: Extra data: line 57 column 1 (char 3302)` when Claude appends trailing text after the closing `}` of the JSON object (e.g., a commentary sentence or stray newline with content).

The error message from the UI confirms: `Claude returned invalid grading JSON: Extra data: line 57 column 1 (char 3302)`.

---

## File Map

- **Modify:** `evaluator.py:115-122` — replace JSON parsing with `raw_decode`-based extraction
- **Modify:** `tests/test_evaluator.py` — add test cases for the two new robustness scenarios

---

### Task 1: Add failing tests for extra-data and leading-whitespace scenarios

**Files:**
- Modify: `tests/test_evaluator.py`

- [ ] **Step 1: Write two failing tests at the bottom of `tests/test_evaluator.py`**

```python
def test_evaluate_exam_handles_trailing_text_after_json():
    """Claude sometimes appends a note after the JSON — must not raise."""
    exam = _make_exam()
    payload = _make_eval_response()
    raw_json = json.dumps(payload)
    # Simulate Claude adding trailing commentary after valid JSON
    dirty_text = raw_json + "\n\nNote: all answers evaluated successfully."

    client = MagicMock()
    response = MagicMock()
    response.content = [MagicMock(text=dirty_text)]
    client.messages.create.return_value = response

    result = evaluate_exam(exam, {i: "A" for i in range(20)}, {i: "print(5)" for i in range(6)}, client)
    assert result["score"] == 88


def test_evaluate_exam_handles_json_after_leading_text():
    """Claude sometimes returns text before the JSON object."""
    exam = _make_exam()
    payload = _make_eval_response()
    raw_json = json.dumps(payload)
    dirty_text = "Here is the grading result:\n" + raw_json

    client = MagicMock()
    response = MagicMock()
    response.content = [MagicMock(text=dirty_text)]
    client.messages.create.return_value = response

    result = evaluate_exam(exam, {i: "A" for i in range(20)}, {i: "print(5)" for i in range(6)}, client)
    assert result["score"] == 88
```

- [ ] **Step 2: Run tests to confirm they fail**

```bash
cd "C:\Users\idan\Desktop\Idan\Personal\Claude\CoWork\Python Exam Prep"
python -m pytest tests/test_evaluator.py::test_evaluate_exam_handles_trailing_text_after_json tests/test_evaluator.py::test_evaluate_exam_handles_json_after_leading_text -v
```

Expected: FAIL — `ValueError: Claude returned invalid grading JSON: Extra data` for trailing-text test; JSON decode error for leading-text test.

- [ ] **Step 3: Commit the failing tests**

```bash
git add tests/test_evaluator.py
git commit -m "test: add failing tests for grading JSON extra-data and leading-text scenarios"
```

---

### Task 2: Fix JSON parsing in `evaluator.py`

**Files:**
- Modify: `evaluator.py:115-122`

- [ ] **Step 1: Replace the JSON parsing block**

Current code at `evaluator.py:115-122`:
```python
text = response.content[0].text.strip()
if text.startswith("```"):
    lines = text.split("\n")
    text = "\n".join(lines[1:-1])
try:
    results = json.loads(text)
except json.JSONDecodeError as e:
    raise ValueError(f"Claude returned invalid grading JSON: {e}") from e
```

Replace with:
```python
text = response.content[0].text.strip()
if text.startswith("```"):
    lines = text.split("\n")
    text = "\n".join(lines[1:-1])
# Find first '{' to skip any leading prose Claude may have prepended
start = text.find("{")
if start == -1:
    raise ValueError("Claude returned no JSON object in grading response")
try:
    results, _ = json.JSONDecoder().raw_decode(text, start)
except json.JSONDecodeError as e:
    raise ValueError(f"Claude returned invalid grading JSON: {e}") from e
```

`raw_decode(text, start)` parses the first complete JSON object beginning at `start` and returns `(parsed_obj, end_index)`. It does not require the string to end after the JSON, so trailing text is silently ignored.

- [ ] **Step 2: Run the two new tests to confirm they now pass**

```bash
cd "C:\Users\idan\Desktop\Idan\Personal\Claude\CoWork\Python Exam Prep"
python -m pytest tests/test_evaluator.py::test_evaluate_exam_handles_trailing_text_after_json tests/test_evaluator.py::test_evaluate_exam_handles_json_after_leading_text -v
```

Expected: PASS for both.

- [ ] **Step 3: Run the full evaluator test suite to confirm no regressions**

```bash
python -m pytest tests/test_evaluator.py -v
```

Expected: All tests PASS.

- [ ] **Step 4: Commit the fix**

```bash
git add evaluator.py
git commit -m "fix: use raw_decode to tolerate trailing text in Claude grading response"
```

---

### Task 3: Run full test suite and verify

**Files:** (no changes)

- [ ] **Step 1: Run all tests**

```bash
cd "C:\Users\idan\Desktop\Idan\Personal\Claude\CoWork\Python Exam Prep"
python -m pytest tests/ -v
```

Expected: All tests PASS.

- [ ] **Step 2: Manual smoke test (optional but recommended)**

Start the server and submit an exam. Confirm the "Claude returned invalid grading JSON" banner no longer appears.

```bash
python server.py
```

Open `localhost:8000`, generate an exam, answer questions, submit. Confirm grading results display normally.
