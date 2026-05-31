# Question History Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Prevent repetitive exam questions across Voila sessions by saving a rolling 10-exam history to disk and injecting previously-used questions into the Claude generation prompt as exclusions.

**Architecture:** A new `history.py` module handles all disk I/O (JSON file, atomic writes, rolling trim). `generator.py` gains an optional `history` parameter and injects an exclusion block into the prompt. The notebook loads history at startup and saves after each successful generation.

**Tech Stack:** Python stdlib (`json`, `random`, `datetime`, `pathlib`), existing `generator.py`, `exam.ipynb`.

---

### Task 1: `history.py` — core module (TDD)

**Files:**
- Create: `history.py`
- Create: `tests/test_history.py`

- [ ] **Step 1: Write all failing tests**

Create `tests/test_history.py`:

```python
import json
import pytest
from pathlib import Path
from history import load_history, save_exam_to_history, build_exclusion_list


def _make_exam(mcq_questions=None, code_outputs=None):
    mcq_questions = mcq_questions or ["MCQ question 0", "MCQ question 1"]
    code_outputs = code_outputs or ["output 0"]
    return {
        "mcq": [
            {
                "subject": "Test",
                "question": q,
                "options": {"A": "a", "B": "b", "C": "c", "D": "d"},
                "correct": "A",
            }
            for q in mcq_questions
        ],
        "code": [
            {
                "subject": "Test",
                "prompt": "Write code that produces the following output:",
                "expected_output": o,
                "solution_code": "print(1)",
            }
            for o in code_outputs
        ],
    }


def test_load_history_missing_file(tmp_path):
    result = load_history(tmp_path / "nonexistent.json")
    assert result == []


def test_load_history_corrupt_file(tmp_path):
    p = tmp_path / "history.json"
    p.write_text("not valid json")
    assert load_history(p) == []


def test_save_creates_file(tmp_path):
    p = tmp_path / "history.json"
    save_exam_to_history(_make_exam(), p)
    assert p.exists()


def test_save_extracts_mcq_and_code(tmp_path):
    p = tmp_path / "history.json"
    exam = _make_exam(
        mcq_questions=["What is a list?", "What does range() return?"],
        code_outputs=["Hello World"],
    )
    save_exam_to_history(exam, p)
    history = load_history(p)
    assert len(history) == 1
    assert "What is a list?" in history[0]["questions"]
    assert "What does range() return?" in history[0]["questions"]
    assert "Hello World" in history[0]["questions"]


def test_save_stores_timestamp(tmp_path):
    p = tmp_path / "history.json"
    save_exam_to_history(_make_exam(), p)
    history = load_history(p)
    assert "generated_at" in history[0]
    assert "T" in history[0]["generated_at"]  # ISO format contains T


def test_save_trims_to_ten(tmp_path):
    p = tmp_path / "history.json"
    for _ in range(11):
        save_exam_to_history(_make_exam(), p)
    history = load_history(p)
    assert len(history) == 10


def test_save_drops_oldest(tmp_path):
    p = tmp_path / "history.json"
    first_exam = _make_exam(mcq_questions=["UNIQUE FIRST QUESTION"])
    save_exam_to_history(first_exam, p)
    for _ in range(10):
        save_exam_to_history(_make_exam(), p)
    history = load_history(p)
    assert len(history) == 10
    all_questions = [q for e in history for q in e["questions"]]
    assert "UNIQUE FIRST QUESTION" not in all_questions


def test_build_exclusion_list_empty_history():
    assert build_exclusion_list([]) == []


def test_build_exclusion_list_no_shuffle():
    history = [{"questions": ["q1", "q2", "q3"]}]
    result = build_exclusion_list(history, shuffle_factor=0.0)
    assert sorted(result) == ["q1", "q2", "q3"]


def test_build_exclusion_list_full_shuffle():
    history = [{"questions": ["q1", "q2", "q3"]}]
    result = build_exclusion_list(history, shuffle_factor=1.0)
    assert result == []


def test_build_exclusion_list_partial_shuffle():
    history = [{"questions": [f"q{i}" for i in range(100)]}]
    result = build_exclusion_list(history, shuffle_factor=0.2)
    assert len(result) == 80  # round(100 * 0.8)


def test_build_exclusion_list_flattens_multiple_exams():
    history = [
        {"questions": ["q1", "q2"]},
        {"questions": ["q3", "q4"]},
    ]
    result = build_exclusion_list(history, shuffle_factor=0.0)
    assert sorted(result) == ["q1", "q2", "q3", "q4"]
```

- [ ] **Step 2: Run tests to confirm they all fail**

```
pytest tests/test_history.py -v
```

Expected: all 13 tests FAIL with `ModuleNotFoundError: No module named 'history'`

- [ ] **Step 3: Implement `history.py`**

Create `history.py` in the project root:

```python
import json
import random
from datetime import datetime
from pathlib import Path

HISTORY_PATH = Path(__file__).parent / "question_history.json"
MAX_HISTORY = 10


def load_history(path: Path = HISTORY_PATH) -> list[dict]:
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return []


def save_exam_to_history(exam: dict, path: Path = HISTORY_PATH) -> None:
    questions = (
        [q["question"] for q in exam.get("mcq", [])]
        + [q["expected_output"] for q in exam.get("code", [])]
    )
    entry = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "questions": questions,
    }
    history = load_history(path)
    history.append(entry)
    history = history[-MAX_HISTORY:]
    tmp = path.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(history, f, indent=2)
    tmp.replace(path)


def build_exclusion_list(history: list[dict], shuffle_factor: float = 0.2) -> list[str]:
    all_questions = [q for entry in history for q in entry.get("questions", [])]
    if not all_questions or shuffle_factor >= 1.0:
        return [] if shuffle_factor >= 1.0 else all_questions
    keep_count = round(len(all_questions) * (1 - shuffle_factor))
    return random.sample(all_questions, keep_count)
```

- [ ] **Step 4: Run tests to confirm they all pass**

```
pytest tests/test_history.py -v
```

Expected: all 13 tests PASS

---

### Task 2: Update `generator.py` — add history parameter

**Files:**
- Modify: `generator.py`
- Modify: `tests/test_generator.py`

- [ ] **Step 1: Write the new failing test**

Add to `tests/test_generator.py`:

```python
def test_generate_exam_injects_exclusions_when_history_provided():
    history = [
        {"questions": ["What does list.append return?", "Hello World"]}
    ]
    captured_content = []

    client = MagicMock()
    response = MagicMock()
    response.content = [MagicMock(text=json.dumps(_make_mock_exam()))]
    client.messages.create.return_value = response

    def capture_call(**kwargs):
        captured_content.append(kwargs["messages"][0]["content"])
        return response

    client.messages.create.side_effect = capture_call

    generate_exam("notebook text", client, history)

    assert len(captured_content) == 1
    assert "RECENTLY USED QUESTIONS" in captured_content[0]
    assert "What does list.append return?" in captured_content[0]
    assert "Hello World" in captured_content[0]


def test_generate_exam_no_history_unchanged():
    client = _make_client(json.dumps(_make_mock_exam()))
    result = generate_exam("notebook text", client)
    assert len(result["mcq"]) == 20
    assert len(result["code"]) == 6
    # No extra call args beyond the existing signature
    call_content = client.messages.create.call_args[1]["messages"][0]["content"]
    assert "RECENTLY USED QUESTIONS" not in call_content
```

- [ ] **Step 2: Run tests to confirm they fail**

```
pytest tests/test_generator.py::test_generate_exam_injects_exclusions_when_history_provided tests/test_generator.py::test_generate_exam_no_history_unchanged -v
```

Expected: FAIL — `generate_exam()` doesn't accept a `history` argument yet.

- [ ] **Step 3: Update `generator.py`**

Two changes:

**a)** Remove `\nCourse material:\n` from the end of `_GENERATION_PROMPT` (it will be added by `generate_exam`). Change the last line of `_GENERATION_PROMPT` from:

```python
Course material:
"""
```

to:

```python
"""
```

(i.e., the string now ends after the closing line of the JSON schema example and the blank line before "Course material")

**b)** Update `generate_exam` to accept `history` and assemble the full prompt:

```python
from history import build_exclusion_list


def generate_exam(
    notebook_text: str,
    client: anthropic.Anthropic,
    history: list[dict] | None = None,
) -> dict:
    exclusion_section = ""
    if history:
        exclusions = build_exclusion_list(history)
        if exclusions:
            lines = "\n".join(f"- {q}" for q in exclusions)
            exclusion_section = (
                "\nRECENTLY USED QUESTIONS — do not repeat these or very close variants.\n"
                "You MAY revisit the same topics from a different angle:\n"
                f"{lines}\n"
            )

    for _ in range(2):
        response = client.messages.create(
            model="claude-sonnet-4-5",
            max_tokens=8000,
            messages=[{
                "role": "user",
                "content": _GENERATION_PROMPT + exclusion_section + "\nCourse material:\n" + notebook_text,
            }],
        )
        text = response.content[0].text.strip()
        if text.startswith("```"):
            lines = text.split("\n")
            text = "\n".join(lines[1:-1])
        try:
            exam = json.loads(text)
            if len(exam.get("mcq", [])) == 20 and len(exam.get("code", [])) == 6:
                return exam
        except json.JSONDecodeError:
            pass
    raise ValueError("Claude returned invalid exam JSON after 2 attempts")
```

- [ ] **Step 4: Run all generator and history tests**

```
pytest tests/test_generator.py tests/test_history.py -v
```

Expected: all tests PASS (including existing ones — the `\nCourse material:\n` move is transparent to callers)

---

### Task 3: Update `exam.ipynb` — wire history into the notebook

**Files:**
- Modify: `exam.ipynb` (Cell 1, Cell 6)

- [ ] **Step 1: Write Cell 1 content to a helper file**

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
from history import load_history, save_exam_to_history

load_dotenv()
_client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
_notebook_text = load_notebooks()  # cached once at startup
_history = load_history()          # persisted across sessions
```

- [ ] **Step 2: Apply Cell 1 update via nbformat**

Run this Python script from the project root:

```python
import nbformat, ast

with open("_cell1_new.py", encoding="utf-8") as f:
    src = f.read()
ast.parse(src)  # validate syntax
nb = nbformat.read("exam.ipynb", as_version=4)
nb.cells[0].source = src
nbformat.write(nb, "exam.ipynb")
print("Cell 1 updated")
```

Delete `_cell1_new.py` after applying.

- [ ] **Step 3: Write Cell 6 content to a helper file**

Create `_cell6_new.py` in the project root with this exact content:

```python
def _on_generate(btn):
    _generate_btn.disabled = True
    _generate_btn.description = "Generating\u2026"
    _status.value = "<i>Generating exam, please wait (30\u201360 seconds)\u2026</i>"
    _results.children = []
    _state["mcq_widgets"] = []
    _state["code_widgets"] = []
    _state["running"] = False

    try:
        exam = generate_exam(_notebook_text, _client, _history)
    except Exception as e:
        _status.value = f"<span style='color:red'>Generation failed: {e} \u2014 try again.</span>"
        _generate_btn.disabled = False
        _generate_btn.description = "Generate New Exam"
        return

    _state["exam"] = exam
    _state["seconds_left"] = 105 * 60
    _state["running"] = True

    _mcq_section.children = (
        [widgets.HTML("<h2>Multiple Choice Questions</h2>")]
        + [_make_mcq_widget(i, q) for i, q in enumerate(exam["mcq"])]
    )
    _code_section.children = (
        [widgets.HTML("<h2>Code Questions</h2>")]
        + [_make_code_widget(i, q) for i, q in enumerate(exam["code"])]
    )

    _submit_btn.disabled = False
    _generate_btn.disabled = False
    _generate_btn.description = "Generate New Exam"
    save_exam_to_history(exam)
    _history[:] = load_history()
    _status.value = (
        f"<span style='color:green;font-size:13px'>"
        f"New exam generated at {time.strftime('%H:%M:%S')} "
        f"&#8212; {len(exam['mcq'])} MCQ + {len(exam['code'])} code questions</span>"
    )
    _start_timer()


_generate_btn.on_click(_on_generate)
```

- [ ] **Step 4: Apply Cell 6 update via nbformat**

Run this Python script from the project root:

```python
import nbformat, ast

with open("_cell6_new.py", encoding="utf-8") as f:
    src = f.read()
ast.parse(src)  # validate syntax
nb = nbformat.read("exam.ipynb", as_version=4)
nb.cells[5].source = src
nbformat.write(nb, "exam.ipynb")
print("Cell 6 updated")
```

Delete `_cell6_new.py` after applying.

- [ ] **Step 3: Validate all notebook cells parse cleanly**

```python
import nbformat, ast
nb = nbformat.read("exam.ipynb", as_version=4)
for i, cell in enumerate(nb.cells):
    ast.parse(cell.source)
    print(f"Cell {i+1}: OK")
```

Expected: all 9 cells print OK.

- [ ] **Step 4: Run the full test suite**

```
pytest tests/ -v
```

Expected: all tests PASS (22 existing + 13 new history + 2 new generator = 37 total).

---

## Verification

1. `pytest tests/ -v` — 37 tests pass
2. Restart Voila: `voila exam.ipynb`
3. Generate an exam — green confirmation appears, `question_history.json` is created in the project root with 1 entry
4. Generate a second exam — `question_history.json` has 2 entries; second exam questions differ from first
5. Close and reopen Voila — `question_history.json` still has 2 entries (persistence confirmed)
