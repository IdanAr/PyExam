# Python Exam Platform Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a local Voila-based Python exam platform that AI-generates timed exams from course notebooks and evaluates answers with scores and per-question feedback.

**Architecture:** A Voila notebook (`exam.ipynb`) serves as the UI-only entry point, delegating all logic to `generator.py` (Claude-powered question generation from the 16 source notebooks) and `evaluator.py` (subprocess code execution + Claude-powered grading). State is held in Python dicts during the session; nothing is persisted to disk.

**Tech Stack:** Python 3.x, `anthropic` SDK (`claude-opus-4-7` for generation, `claude-sonnet-4-6` for grading), `voila`, `ipywidgets`, `python-dotenv`, `pytest`, `unittest.mock`

---

## File Map

| File | Role |
|------|------|
| `requirements.txt` | All pip dependencies |
| `.env.example` | API key template (committed) |
| `.env` | Real API key (gitignored) |
| `.gitignore` | Excludes `.env`, caches, checkpoints |
| `generator.py` | `load_notebooks()` + `generate_exam()` |
| `evaluator.py` | `run_code()` + `evaluate_exam()` |
| `exam.ipynb` | Voila UI — widgets only, no business logic |
| `tests/__init__.py` | Empty package marker |
| `tests/test_generator.py` | Tests for generator.py |
| `tests/test_evaluator.py` | Tests for evaluator.py |

---

### Task 1: Project Setup

**Files:**
- Create: `requirements.txt`
- Create: `.env.example`
- Create: `.gitignore`
- Create: `tests/__init__.py`

- [ ] **Step 1: Initialise git repo**

```bash
cd "C:/Users/idan/Desktop/Idan/Personal/Claude/CoWork/Python Exam Prep"
git init
```

Expected output: `Initialized empty Git repository in .../Python Exam Prep/.git/`

- [ ] **Step 2: Create requirements.txt**

```
anthropic>=0.40.0
voila>=0.5.0
ipywidgets>=8.0.0
python-dotenv>=1.0.0
pytest>=8.0.0
notebook>=7.0.0
```

- [ ] **Step 3: Create .env.example**

```
ANTHROPIC_API_KEY=sk-ant-...
```

- [ ] **Step 4: Create .gitignore**

```
.env
__pycache__/
*.pyc
.ipynb_checkpoints/
.pytest_cache/
```

- [ ] **Step 5: Create tests/__init__.py**

Empty file.

- [ ] **Step 6: Install dependencies**

```bash
pip install -r requirements.txt
```

Expected: All packages install without errors.

- [ ] **Step 7: Create .env with your real API key**

Copy `.env.example` to `.env` and set `ANTHROPIC_API_KEY=sk-ant-YOUR-KEY-HERE`.

- [ ] **Step 8: Commit**

```bash
git add requirements.txt .env.example .gitignore tests/__init__.py
git commit -m "chore: project setup"
```

---

### Task 2: Notebook Reader

**Files:**
- Create: `generator.py` (load_notebooks only)
- Create: `tests/test_generator.py` (reader tests only)

- [ ] **Step 1: Write failing tests**

`tests/test_generator.py`:
```python
from pathlib import Path
from generator import load_notebooks

SUBJECTS = Path(__file__).parent.parent / "Subjects"


def test_load_notebooks_returns_non_empty_string():
    text = load_notebooks(SUBJECTS)
    assert isinstance(text, str)
    assert len(text) > 500


def test_load_notebooks_includes_key_subjects():
    text = load_notebooks(SUBJECTS)
    assert "Pandas" in text
    assert "Variables" in text


def test_load_notebooks_handles_missing_dir():
    text = load_notebooks(Path("/nonexistent/path"))
    assert text == ""


def test_load_notebooks_skips_unreadable_files(tmp_path):
    bad = tmp_path / "bad.ipynb"
    bad.write_bytes(b"\x90\x91\x92")  # invalid JSON bytes
    text = load_notebooks(tmp_path)
    assert text == ""
```

- [ ] **Step 2: Run tests to confirm they fail**

```bash
pytest tests/test_generator.py -v
```

Expected: `ImportError` — `generator.py` does not exist yet.

- [ ] **Step 3: Create generator.py with load_notebooks**

`generator.py`:
```python
import json
from pathlib import Path

SUBJECTS_DIR = Path(__file__).parent / "Subjects"


def load_notebooks(subjects_dir: Path = SUBJECTS_DIR) -> str:
    """Read all .ipynb files in subjects_dir and return concatenated text."""
    if not subjects_dir.exists():
        return ""
    parts = []
    for nb_path in sorted(subjects_dir.glob("*.ipynb")):
        try:
            with open(nb_path, encoding="utf-8", errors="replace") as f:
                nb = json.load(f)
        except Exception:
            continue
        parts.append(f"\n\n=== {nb_path.stem} ===")
        for cell in nb.get("cells", []):
            src = "".join(cell.get("source", []))
            if src.strip():
                parts.append(src)
    return "\n".join(parts)
```

- [ ] **Step 4: Run tests to confirm they pass**

```bash
pytest tests/test_generator.py -v
```

Expected: 4 PASSED

- [ ] **Step 5: Commit**

```bash
git add generator.py tests/test_generator.py
git commit -m "feat: notebook reader — load_notebooks()"
```

---

### Task 3: Exam Generator

**Files:**
- Modify: `generator.py` (add generate_exam)
- Modify: `tests/test_generator.py` (add generator tests)

- [ ] **Step 1: Write failing tests**

Append to `tests/test_generator.py`:
```python
import json
from unittest.mock import MagicMock
from generator import generate_exam


def _make_mock_exam():
    mcq = [
        {
            "subject": "Test", "question": f"Q{i}?",
            "options": {"A": "a", "B": "b", "C": "c", "D": "d"},
            "correct": "A",
        }
        for i in range(20)
    ]
    code = [
        {
            "subject": "Test", "prompt": "Write code:",
            "expected_output": "5", "solution_code": "print(5)",
        }
        for _ in range(6)
    ]
    return {"mcq": mcq, "code": code}


def _make_client(response_text):
    client = MagicMock()
    response = MagicMock()
    response.content = [MagicMock(text=response_text)]
    client.messages.create.return_value = response
    return client


def test_generate_exam_returns_correct_counts():
    client = _make_client(json.dumps(_make_mock_exam()))
    result = generate_exam("notebook text", client)
    assert len(result["mcq"]) == 20
    assert len(result["code"]) == 6


def test_generate_exam_mcq_structure():
    client = _make_client(json.dumps(_make_mock_exam()))
    result = generate_exam("notebook text", client)
    for q in result["mcq"]:
        assert q["correct"] in ("A", "B", "C", "D")
        assert set(q["options"].keys()) == {"A", "B", "C", "D"}
        assert "question" in q and "subject" in q


def test_generate_exam_code_structure():
    client = _make_client(json.dumps(_make_mock_exam()))
    result = generate_exam("notebook text", client)
    for q in result["code"]:
        assert "expected_output" in q
        assert "solution_code" in q
        assert "prompt" in q
        assert "subject" in q


def test_generate_exam_retries_on_bad_json():
    client = MagicMock()
    bad = MagicMock()
    bad.content = [MagicMock(text="not json at all")]
    good = MagicMock()
    good.content = [MagicMock(text=json.dumps(_make_mock_exam()))]
    client.messages.create.side_effect = [bad, good]

    result = generate_exam("text", client)
    assert len(result["mcq"]) == 20
    assert client.messages.create.call_count == 2


def test_generate_exam_raises_after_two_failures():
    import pytest
    client = _make_client("bad json")
    with pytest.raises(ValueError):
        generate_exam("text", client)


def test_generate_exam_handles_markdown_wrapped_json():
    wrapped = "```json\n" + json.dumps(_make_mock_exam()) + "\n```"
    client = _make_client(wrapped)
    result = generate_exam("text", client)
    assert len(result["mcq"]) == 20
```

- [ ] **Step 2: Run tests to confirm they fail**

```bash
pytest tests/test_generator.py::test_generate_exam_returns_correct_counts -v
```

Expected: `ImportError: cannot import name 'generate_exam'`

- [ ] **Step 3: Append generate_exam to generator.py**

```python
import anthropic

_GENERATION_PROMPT = """You are an expert Python instructor. Generate a Python exam from the course material below.

Requirements:
- Exactly 20 multiple choice questions, each with 4 options (A/B/C/D) and one correct answer
- Exactly 6 code writing questions
- Distribute questions proportionally across all subjects in the material
- MCQ should test real understanding: code output prediction, common mistakes, syntax
- Code questions: specify an expected output string; user must write code that prints it

Return ONLY valid JSON — no markdown fences, no extra text — in this exact structure:
{
  "mcq": [
    {
      "subject": "<subject name>",
      "question": "<question text>",
      "options": {"A": "...", "B": "...", "C": "...", "D": "..."},
      "correct": "<A|B|C|D>"
    }
  ],
  "code": [
    {
      "subject": "<subject name>",
      "prompt": "Write code that produces the following output:",
      "expected_output": "<exact string the code should print, without trailing newline>",
      "solution_code": "<working Python code that prints expected_output>"
    }
  ]
}

Course material:
"""


def generate_exam(notebook_text: str, client: anthropic.Anthropic) -> dict:
    """Call Claude to generate a 26-question exam from notebook content.

    Retries once on malformed JSON. Raises ValueError after two failures.
    """
    for attempt in range(2):
        response = client.messages.create(
            model="claude-opus-4-7",
            max_tokens=8000,
            messages=[{"role": "user", "content": _GENERATION_PROMPT + notebook_text}],
        )
        text = response.content[0].text.strip()
        if text.startswith("```"):
            lines = text.split("\n")
            text = "\n".join(lines[1:-1])
        try:
            exam = json.loads(text)
            if len(exam.get("mcq", [])) == 20 and len(exam.get("code", [])) == 6:
                return exam
        except (json.JSONDecodeError, KeyError):
            pass
    raise ValueError("Claude returned invalid exam JSON after 2 attempts")
```

- [ ] **Step 4: Run all generator tests**

```bash
pytest tests/test_generator.py -v
```

Expected: All tests PASSED

- [ ] **Step 5: Commit**

```bash
git add generator.py tests/test_generator.py
git commit -m "feat: exam generator — generate_exam()"
```

---

### Task 4: Code Executor

**Files:**
- Create: `evaluator.py` (run_code only)
- Create: `tests/test_evaluator.py` (executor tests only)

- [ ] **Step 1: Write failing tests**

`tests/test_evaluator.py`:
```python
from evaluator import run_code


def test_run_code_captures_print_output():
    output, success = run_code("print('hello world')")
    assert output == "hello world"
    assert success is True


def test_run_code_multiline_output():
    output, success = run_code("print(1)\nprint(2)\nprint(3)")
    assert output == "1\n2\n3"
    assert success is True


def test_run_code_exception_returns_traceback():
    output, success = run_code("raise ValueError('oops')")
    assert "ValueError" in output
    assert "oops" in output
    assert success is False


def test_run_code_syntax_error():
    output, success = run_code("def (bad syntax):")
    assert success is False
    assert len(output) > 0


def test_run_code_timeout():
    output, success = run_code("import time; time.sleep(30)", timeout=2)
    assert success is False
    assert "timeout" in output.lower()


def test_run_code_empty_string():
    output, success = run_code("")
    assert success is True
    assert output == ""


def test_run_code_imports_work():
    output, success = run_code("import json; print(json.dumps({'a': 1}))")
    assert output == '{"a": 1}'
    assert success is True
```

- [ ] **Step 2: Run tests to confirm they fail**

```bash
pytest tests/test_evaluator.py -v
```

Expected: `ImportError: cannot import name 'run_code'`

- [ ] **Step 3: Create evaluator.py with run_code**

`evaluator.py`:
```python
import subprocess
import sys
import json


def run_code(code: str, timeout: int = 10) -> tuple[str, bool]:
    """Execute code in an isolated subprocess. Returns (output, success).

    output is stdout on success, stderr/traceback on failure, or a timeout message.
    """
    try:
        result = subprocess.run(
            [sys.executable, "-c", code],
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        if result.returncode == 0:
            return result.stdout.strip(), True
        return result.stderr.strip(), False
    except subprocess.TimeoutExpired:
        return f"TimeoutError: code exceeded {timeout}s limit", False
```

- [ ] **Step 4: Run tests to confirm they pass**

```bash
pytest tests/test_evaluator.py -v
```

Expected: 7 PASSED

- [ ] **Step 5: Commit**

```bash
git add evaluator.py tests/test_evaluator.py
git commit -m "feat: code executor — run_code()"
```

---

### Task 5: Exam Evaluator

**Files:**
- Modify: `evaluator.py` (add evaluate_exam)
- Modify: `tests/test_evaluator.py` (add evaluator tests)

- [ ] **Step 1: Write failing tests**

Append to `tests/test_evaluator.py`:
```python
import json
from unittest.mock import MagicMock
from evaluator import evaluate_exam


def _make_exam():
    mcq = [
        {
            "subject": "Python", "question": f"Q{i}?",
            "options": {"A": "a", "B": "b", "C": "c", "D": "d"},
            "correct": "A",
        }
        for i in range(20)
    ]
    code = [
        {
            "subject": "Python", "prompt": "Write code:",
            "expected_output": "5", "solution_code": "print(5)",
        }
        for _ in range(6)
    ]
    return {"mcq": mcq, "code": code}


def _make_eval_response(score=80):
    return {
        "score": score,
        "mcq_results": [
            {"correct": True, "correct_answer": "A", "explanation": ""}
            for _ in range(20)
        ],
        "code_results": [
            {"score": 8, "actual_output": "5", "explanation": "Output matched."}
            for _ in range(6)
        ],
    }


def _make_client(response_dict):
    client = MagicMock()
    response = MagicMock()
    response.content = [MagicMock(text=json.dumps(response_dict))]
    client.messages.create.return_value = response
    return client


def test_evaluate_exam_returns_score():
    client = _make_client(_make_eval_response(score=75))
    result = evaluate_exam(_make_exam(), {i: "A" for i in range(20)}, {i: "print(5)" for i in range(6)}, client)
    assert result["score"] == 75


def test_evaluate_exam_returns_20_mcq_results():
    client = _make_client(_make_eval_response())
    result = evaluate_exam(_make_exam(), {}, {}, client)
    assert len(result["mcq_results"]) == 20
    assert "correct" in result["mcq_results"][0]
    assert "explanation" in result["mcq_results"][0]


def test_evaluate_exam_returns_6_code_results():
    client = _make_client(_make_eval_response())
    result = evaluate_exam(_make_exam(), {}, {}, client)
    assert len(result["code_results"]) == 6
    assert "score" in result["code_results"][0]
    assert "explanation" in result["code_results"][0]


def test_evaluate_exam_includes_code_output_in_claude_prompt():
    client = _make_client(_make_eval_response())
    evaluate_exam(_make_exam(), {}, {0: "print(5)"}, client)
    prompt = client.messages.create.call_args[1]["messages"][0]["content"]
    assert "5" in prompt  # actual output of print(5)


def test_evaluate_exam_handles_empty_answers():
    client = _make_client(_make_eval_response())
    result = evaluate_exam(_make_exam(), {}, {}, client)
    assert result["score"] >= 0  # should not raise
```

- [ ] **Step 2: Run tests to confirm they fail**

```bash
pytest tests/test_evaluator.py::test_evaluate_exam_returns_score -v
```

Expected: `ImportError: cannot import name 'evaluate_exam'`

- [ ] **Step 3: Append evaluate_exam to evaluator.py**

```python
import anthropic

_EVAL_PROMPT = """You are a Python exam grader. Evaluate the following exam answers.

SCORING:
- 20 MCQ questions × 2 points each = 40 points total. Correct = 2, wrong = 0.
- 6 code questions × 0-10 points each = 60 points total. Award based on output match and code quality.
- Overall score = MCQ points + code points (max 100).

MCQ ANSWERS:
{mcq_section}

CODE ANSWERS:
{code_section}

Return ONLY valid JSON — no markdown, no extra text:
{{
  "score": <integer 0-100>,
  "mcq_results": [
    {{"correct": <true|false>, "correct_answer": "<A|B|C|D>", "explanation": "<empty if correct, brief explanation if wrong>"}}
  ],
  "code_results": [
    {{"score": <integer 0-10>, "actual_output": "<what the user code produced>", "explanation": "<what was right/wrong and how to fix>"}}
  ]
}}"""


def evaluate_exam(
    exam: dict,
    mcq_answers: dict,
    code_answers: dict,
    client: anthropic.Anthropic,
) -> dict:
    """Evaluate all exam answers via code execution + Claude.

    Args:
        exam: dict from generate_exam()
        mcq_answers: {question_index: "A"/"B"/"C"/"D"}
        code_answers: {question_index: "user code string"}
        client: anthropic.Anthropic instance

    Returns:
        {"score": int, "mcq_results": [...x20], "code_results": [...x6]}
    """
    # Run all code answers in subprocesses first
    code_execution = []
    for i in range(len(exam["code"])):
        code = code_answers.get(i, "")
        if not code.strip():
            code_execution.append({"actual_output": "(no answer)", "success": False})
        else:
            output, success = run_code(code)
            code_execution.append({"actual_output": output, "success": success})

    # Build MCQ section for the prompt
    mcq_lines = []
    for i, q in enumerate(exam["mcq"]):
        user_ans = mcq_answers.get(i, "(no answer)")
        mcq_lines.append(
            f"Q{i + 1} [{q['subject']}]: {q['question']}\n"
            f"  A={q['options']['A']}  B={q['options']['B']}  "
            f"C={q['options']['C']}  D={q['options']['D']}\n"
            f"  Correct: {q['correct']} | User answered: {user_ans}"
        )

    # Build code section for the prompt
    code_lines = []
    for i, q in enumerate(exam["code"]):
        exec_result = code_execution[i]
        user_code = code_answers.get(i, "(no answer)")
        code_lines.append(
            f"Code Q{i + 1} [{q['subject']}]: {q['prompt']}\n"
            f"  Expected output: {q['expected_output']}\n"
            f"  User code:\n{user_code}\n"
            f"  Actual output: {exec_result['actual_output']}"
        )

    prompt = _EVAL_PROMPT.format(
        mcq_section="\n\n".join(mcq_lines),
        code_section="\n\n".join(code_lines),
    )
    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=4000,
        messages=[{"role": "user", "content": prompt}],
    )
    text = response.content[0].text.strip()
    if text.startswith("```"):
        lines = text.split("\n")
        text = "\n".join(lines[1:-1])
    return json.loads(text)
```

- [ ] **Step 4: Run all evaluator tests**

```bash
pytest tests/test_evaluator.py -v
```

Expected: All tests PASSED

- [ ] **Step 5: Commit**

```bash
git add evaluator.py tests/test_evaluator.py
git commit -m "feat: exam evaluator — evaluate_exam()"
```

---

### Task 6: Voila UI Notebook

**Files:**
- Create: `exam.ipynb`

No automated tests — verify manually by running `voila exam.ipynb`.

Create `exam.ipynb` as a Jupyter notebook with the following cells **in order**. Each step below is one notebook cell.

- [ ] **Step 1: Cell 1 — Imports and startup**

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

load_dotenv()
_client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
_notebook_text = load_notebooks()  # cached once — reading 16 notebooks takes ~1s
```

- [ ] **Step 2: Cell 2 — Shared state and widget factory helpers**

```python
_state = {
    "exam": None,
    "mcq_widgets": [],   # RadioButtons, one per MCQ question
    "code_widgets": [],  # Textarea, one per code question
    "timer_thread": None,
    "seconds_left": 105 * 60,  # 1h45m in seconds
    "running": False,
}


def _fmt_time(seconds: int) -> str:
    h, m = divmod(seconds, 3600)
    m, s = divmod(m, 60)
    return f"{h}:{m:02d}:{s:02d}"


def _make_mcq_widget(i: int, q: dict) -> widgets.VBox:
    label = widgets.HTML(f"<b>Q{i + 1}. [{q['subject']}] {q['question']}</b>")
    radio = widgets.RadioButtons(
        options=[f"{k}. {v}" for k, v in q["options"].items()],
        value=None,
        layout=widgets.Layout(width="100%"),
    )
    _state["mcq_widgets"].append(radio)
    return widgets.VBox([label, radio], layout=widgets.Layout(margin="0 0 16px 0"))


def _make_code_widget(i: int, q: dict) -> widgets.VBox:
    label = widgets.HTML(f"<b>Code Q{i + 1}. [{q['subject']}]</b> {q['prompt']}")
    output_box = widgets.HTML(
        f"<pre style='background:#f5f5f5;padding:10px;border-radius:4px;"
        f"border:1px solid #ddd'>{q['expected_output']}</pre>"
    )
    textarea = widgets.Textarea(
        placeholder="# Write your Python code here",
        layout=widgets.Layout(width="100%", height="150px"),
    )
    _state["code_widgets"].append(textarea)
    return widgets.VBox(
        [label, widgets.HTML("<b>Expected output:</b>"), output_box, textarea],
        layout=widgets.Layout(margin="0 0 24px 0"),
    )
```

- [ ] **Step 3: Cell 3 — Header widgets**

```python
_title = widgets.HTML("<h1 style='margin:0'>Python Exam</h1>")
_timer_label = widgets.HTML(
    f"<h2 style='margin:0;color:black'>{_fmt_time(_state['seconds_left'])}</h2>"
)
_generate_btn = widgets.Button(
    description="Generate New Exam",
    button_style="primary",
    layout=widgets.Layout(height="40px"),
)
_header = widgets.HBox(
    [_title, _timer_label, _generate_btn],
    layout=widgets.Layout(
        justify_content="space-between",
        align_items="center",
        padding="12px",
        border="solid 1px #ddd",
        margin="0 0 24px 0",
    ),
)
```

- [ ] **Step 4: Cell 4 — Content, submit, and results widgets**

```python
_mcq_section = widgets.VBox([], layout=widgets.Layout(margin="0 0 24px 0"))
_code_section = widgets.VBox([], layout=widgets.Layout(margin="0 0 24px 0"))
_submit_btn = widgets.Button(
    description="Submit Exam",
    button_style="success",
    disabled=True,
    layout=widgets.Layout(width="200px", height="40px"),
)
_status = widgets.HTML("")
_results = widgets.VBox([])
_main = widgets.VBox(
    [_header, _mcq_section, _code_section, _submit_btn, _status, _results],
    layout=widgets.Layout(max_width="900px", margin="0 auto", padding="0 20px"),
)
```

- [ ] **Step 5: Cell 5 — Timer logic**

```python
def _start_timer():
    def _tick():
        while _state["running"] and _state["seconds_left"] > 0:
            time.sleep(1)
            _state["seconds_left"] -= 1
            color = "red" if _state["seconds_left"] < 600 else "black"
            _timer_label.value = (
                f"<h2 style='margin:0;color:{color}'>"
                f"{_fmt_time(_state['seconds_left'])}</h2>"
            )
        if _state["seconds_left"] == 0 and _state["running"]:
            _on_submit(None)  # auto-submit when time expires

    _state["timer_thread"] = threading.Thread(target=_tick, daemon=True)
    _state["timer_thread"].start()
```

- [ ] **Step 6: Cell 6 — Generate button callback**

```python
def _on_generate(btn):
    _generate_btn.disabled = True
    _generate_btn.description = "Generating…"
    _status.value = "<i>Generating exam, please wait (30–60 seconds)…</i>"
    _results.children = []
    _state["mcq_widgets"] = []
    _state["code_widgets"] = []
    _state["running"] = False

    try:
        exam = generate_exam(_notebook_text, _client)
    except Exception as e:
        _status.value = f"<span style='color:red'>Generation failed: {e} — try again.</span>"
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
    _generate_btn.description = "Generate New Exam"
    _status.value = ""
    _start_timer()


_generate_btn.on_click(_on_generate)
```

- [ ] **Step 7: Cell 7 — Results renderer**

```python
def _render_results(results: dict):
    rows = [widgets.HTML(f"<h2>Results — Score: {results['score']} / 100</h2>")]

    rows.append(widgets.HTML("<h3>Multiple Choice</h3>"))
    for i, (q, r) in enumerate(zip(_state["exam"]["mcq"], results["mcq_results"])):
        icon = "✓" if r["correct"] else "✗"
        color = "green" if r["correct"] else "red"
        extra = ""
        if not r["correct"]:
            extra = (
                f"<br><small style='color:#555'>Correct answer: <b>{r['correct_answer']}</b>. "
                f"{r['explanation']}</small>"
            )
        rows.append(widgets.HTML(
            f"<p style='color:{color};margin:4px 0'>"
            f"<b>{icon} Q{i + 1}.</b> {q['question']}{extra}</p>"
        ))

    rows.append(widgets.HTML("<h3>Code Questions</h3>"))
    for i, (q, r) in enumerate(zip(_state["exam"]["code"], results["code_results"])):
        icon = "✓" if r["score"] >= 8 else "✗"
        color = "green" if r["score"] >= 8 else "red"
        rows.append(widgets.HTML(
            f"<p style='color:{color};margin:4px 0'>"
            f"<b>{icon} Code Q{i + 1}. [{q['subject']}]</b> Score: {r['score']}/10<br>"
            f"<small style='color:#555'>"
            f"Your output: <code>{r['actual_output']}</code><br>"
            f"Expected: <code>{q['expected_output']}</code><br>"
            f"{r['explanation']}</small></p>"
        ))

    _results.children = rows
```

- [ ] **Step 8: Cell 8 — Submit button callback**

```python
def _on_submit(btn):
    if _state["exam"] is None:
        return
    _state["running"] = False
    _submit_btn.disabled = True
    _status.value = "<i>Grading your exam… this may take 30–60 seconds.</i>"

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
        return

    _status.value = ""
    _render_results(results)


_submit_btn.on_click(_on_submit)
```

- [ ] **Step 9: Cell 9 — Display**

```python
display(_main)
```

- [ ] **Step 10: Launch and manually verify**

```bash
voila exam.ipynb
```

Open `http://localhost:8866`. Check:
1. Header renders with timer showing `1:45:00` and "Generate New Exam" button
2. Click Generate — spinner appears, questions render after ~30–60s
3. Timer counts down; turns red under 10 minutes
4. Fill in a few MCQ answers and one code answer, click Submit
5. Results panel shows score out of 100, ✓/✗ per question, explanations for wrong answers

- [ ] **Step 11: Commit**

```bash
git add exam.ipynb
git commit -m "feat: Voila exam UI — exam.ipynb"
```

---

## Full Test Run

After all tasks are complete, run the full test suite:

```bash
pytest tests/ -v
```

Expected: All tests PASSED (no failures, no errors).
