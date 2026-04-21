# Code Question Context & Aggregation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a `setup_code` field to code questions so Pandas and Matplotlib questions always show students their starting data, auto-prepend it during execution, and expand the generator to produce aggregation questions.

**Architecture:** `setup_code` is a new optional string field on every code question object. For Pandas/Matplotlib questions it holds imports + DataFrame definition; for other topics it is `""`. The generator prompt instructs Claude to populate it. The evaluator prepends it before running student code and includes it in the grading prompt. The frontend renders it as a read-only "Given:" block.

**Tech Stack:** Python, FastAPI, Anthropic SDK, React (Babel in-browser), pytest

---

## File Map

| File | Change |
|------|--------|
| `generator.py` | Expand `_GENERATION_PROMPT` (aggregation scope + `setup_code` rules + JSON example); fix `_fix_code_expected_outputs` to prepend `setup_code` |
| `evaluator.py` | Prepend `setup_code` when running student code; include it in grading prompt string |
| `Pyxam.html` | Add conditional "Given:" read-only block in `CodeCard` component |
| `tests/test_generator.py` | Add `setup_code` to fixtures; add `_fix_code_expected_outputs` test with setup_code; update structure assertion |
| `tests/test_evaluator.py` | Add `setup_code` to `_make_exam` fixture; add tests for prepend behavior and prompt inclusion |

---

## Task 1: Update test fixtures and structure assertion for `setup_code`

**Files:**
- Modify: `tests/test_generator.py`
- Modify: `tests/test_evaluator.py`

- [ ] **Step 1: Update `_make_mock_exam` in `tests/test_generator.py`**

Find `_make_mock_exam` (line ~34) and add `"setup_code": ""` to each code question:

```python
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
            "setup_code": "",
            "expected_output": "5", "solution_code": "print(5)",
        }
        for _ in range(6)
    ]
    return {"mcq": mcq, "code": code}
```

- [ ] **Step 2: Update `test_generate_exam_code_structure` to assert `setup_code` key exists**

Replace the existing `test_generate_exam_code_structure` body with:

```python
def test_generate_exam_code_structure():
    client = _make_client(json.dumps(_make_mock_exam()))
    result = generate_exam("notebook text", client)
    for q in result["code"]:
        assert "expected_output" in q
        assert "solution_code" in q
        assert "prompt" in q
        assert "subject" in q
        assert "setup_code" in q
```

- [ ] **Step 3: Update `_make_exam` in `tests/test_evaluator.py`**

Find `_make_exam` (line ~49) and add `"setup_code": ""` to each code question:

```python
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
            "setup_code": "",
            "expected_output": "5", "solution_code": "print(5)",
        }
        for _ in range(6)
    ]
    return {"mcq": mcq, "code": code}
```

- [ ] **Step 4: Run all existing tests to confirm they still pass**

```
pytest tests/test_generator.py tests/test_evaluator.py -v
```

Expected: all tests PASS (fixture change is backward-compatible; `setup_code: ""` is ignored by current code).

- [ ] **Step 5: Commit**

```bash
git add tests/test_generator.py tests/test_evaluator.py
git commit -m "test: add setup_code field to exam fixtures and structure assertion"
```

---

## Task 2: Make `_fix_code_expected_outputs` prepend `setup_code`

**Files:**
- Modify: `tests/test_generator.py`
- Modify: `generator.py`

- [ ] **Step 1: Write the failing test**

Add to `tests/test_generator.py` inside `class TestFixCodeExpectedOutputs`:

```python
def test_uses_setup_code_when_running_solution(self):
    """setup_code is prepended so solution_code can reference its variables."""
    q = {
        "subject": "Pandas A",
        "prompt": "Print the sum of x:",
        "setup_code": "import pandas as pd\ndf = pd.DataFrame({'x': [10, 20, 30]})",
        "expected_output": "wrong",
        "solution_code": "print(df['x'].sum())",
    }
    _fix_code_expected_outputs([q])
    assert q["expected_output"] == "60"

def test_empty_setup_code_still_works(self):
    """Empty setup_code behaves the same as before — solution runs standalone."""
    q = {
        "subject": "Variables",
        "prompt": "Write code:",
        "setup_code": "",
        "expected_output": "wrong",
        "solution_code": "print(42)",
    }
    _fix_code_expected_outputs([q])
    assert q["expected_output"] == "42"
```

- [ ] **Step 2: Run the new tests to confirm they fail**

```
pytest tests/test_generator.py::TestFixCodeExpectedOutputs::test_uses_setup_code_when_running_solution tests/test_generator.py::TestFixCodeExpectedOutputs::test_empty_setup_code_still_works -v
```

Expected: `test_uses_setup_code_when_running_solution` FAILS (NameError: df not defined). `test_empty_setup_code_still_works` PASSES already (empty setup_code path is unchanged).

- [ ] **Step 3: Update `_fix_code_expected_outputs` in `generator.py`**

Replace the current implementation (around line 208):

```python
def _fix_code_expected_outputs(code_list: list[dict]) -> None:
    """Run each code question's solution_code and sync expected_output to actual output."""
    for q in code_list:
        solution = q.get("solution_code", "").strip()
        if not solution:
            continue

        setup = q.get("setup_code", "")
        full_code = (setup + "\n" + solution).strip() if setup else solution
        output, success = run_code(full_code)
        if not success:
            continue

        if q.get("expected_output", "") != output:
            q["expected_output"] = output
```

- [ ] **Step 4: Run all generator tests**

```
pytest tests/test_generator.py -v
```

Expected: all PASS.

- [ ] **Step 5: Commit**

```bash
git add generator.py tests/test_generator.py
git commit -m "feat: prepend setup_code in _fix_code_expected_outputs"
```

---

## Task 3: Make `evaluate_exam` prepend `setup_code` when running student code

**Files:**
- Modify: `tests/test_evaluator.py`
- Modify: `evaluator.py`

- [ ] **Step 1: Write the failing test**

Add to `tests/test_evaluator.py`:

```python
def test_evaluate_exam_prepends_setup_code_for_student_execution():
    """setup_code is prepended so student code can reference its variables."""
    exam = _make_exam()
    exam["code"][0] = {
        "subject": "Pandas A",
        "prompt": "Print the sum of x:",
        "setup_code": "import pandas as pd\ndf = pd.DataFrame({'x': [10, 20, 30]})",
        "expected_output": "60",
        "solution_code": "print(df['x'].sum())",
    }
    # Student writes only the logic — NOT the setup
    student_answers = {0: "print(df['x'].sum())"}
    client = _make_client(_make_eval_response())
    evaluate_exam(exam, {i: "A" for i in range(20)}, student_answers, client)
    # Actual output in the grading prompt must be "60", not a NameError
    prompt = client.messages.create.call_args[1]["messages"][0]["content"]
    assert "NameError" not in prompt
    assert "60" in prompt
```

- [ ] **Step 2: Run the new test to confirm it fails**

```
pytest tests/test_evaluator.py::test_evaluate_exam_prepends_setup_code_for_student_execution -v
```

Expected: FAIL — prompt contains "NameError" because `df` is not defined.

- [ ] **Step 3: Update the code execution loop in `evaluate_exam` in `evaluator.py`**

Find the loop (around line 76):

```python
    code_execution = []
    for i in range(len(exam["code"])):
        code = code_answers.get(i, "")
        if not code.strip():
            code_execution.append({"actual_output": "(no answer)", "success": False})
        else:
            output, success = run_code(code)
            code_execution.append({"actual_output": output, "success": success})
```

Replace with:

```python
    code_execution = []
    for i in range(len(exam["code"])):
        code = code_answers.get(i, "")
        if not code.strip():
            code_execution.append({"actual_output": "(no answer)", "success": False})
        else:
            setup = exam["code"][i].get("setup_code", "")
            full_code = (setup + "\n" + code).strip() if setup else code
            output, success = run_code(full_code)
            code_execution.append({"actual_output": output, "success": success})
```

- [ ] **Step 4: Run all evaluator tests**

```
pytest tests/test_evaluator.py -v
```

Expected: all PASS.

- [ ] **Step 5: Commit**

```bash
git add evaluator.py tests/test_evaluator.py
git commit -m "feat: prepend setup_code before running student code in evaluate_exam"
```

---

## Task 4: Include `setup_code` in the grading prompt

**Files:**
- Modify: `tests/test_evaluator.py`
- Modify: `evaluator.py`

- [ ] **Step 1: Write the failing test**

Add to `tests/test_evaluator.py`:

```python
def test_evaluate_exam_includes_setup_code_in_grading_prompt():
    """setup_code is included in the Claude Haiku grading prompt for full context."""
    exam = _make_exam()
    exam["code"][0] = {
        "subject": "Pandas A",
        "prompt": "Print the sum of x:",
        "setup_code": "import pandas as pd\ndf = pd.DataFrame({'x': [1, 2, 3]})",
        "expected_output": "6",
        "solution_code": "print(df['x'].sum())",
    }
    client = _make_client(_make_eval_response())
    evaluate_exam(exam, {}, {}, client)
    prompt = client.messages.create.call_args[1]["messages"][0]["content"]
    assert "import pandas as pd" in prompt
    assert "Setup code:" in prompt

def test_evaluate_exam_omits_setup_code_line_when_empty():
    """When setup_code is empty, the grading prompt has no 'Setup code:' line."""
    exam = _make_exam()  # all questions have setup_code: ""
    client = _make_client(_make_eval_response())
    evaluate_exam(exam, {}, {}, client)
    prompt = client.messages.create.call_args[1]["messages"][0]["content"]
    assert "Setup code:" not in prompt
```

- [ ] **Step 2: Run the new tests to confirm they fail**

```
pytest tests/test_evaluator.py::test_evaluate_exam_includes_setup_code_in_grading_prompt tests/test_evaluator.py::test_evaluate_exam_omits_setup_code_line_when_empty -v
```

Expected: both FAIL — "Setup code:" not yet in prompt.

- [ ] **Step 3: Update the code section builder in `evaluate_exam` in `evaluator.py`**

Find the code_lines loop (around line 96):

```python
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
```

Replace with:

```python
    code_lines = []
    for i, q in enumerate(exam["code"]):
        exec_result = code_execution[i]
        user_code = code_answers.get(i, "(no answer)")
        setup = q.get("setup_code", "")
        setup_line = f"  Setup code:\n{setup}\n" if setup else ""
        code_lines.append(
            f"Code Q{i + 1} [{q['subject']}]: {q['prompt']}\n"
            + setup_line
            + f"  Expected output: {q['expected_output']}\n"
            f"  User code:\n{user_code}\n"
            f"  Actual output: {exec_result['actual_output']}"
        )
```

- [ ] **Step 4: Run all evaluator tests**

```
pytest tests/test_evaluator.py -v
```

Expected: all PASS.

- [ ] **Step 5: Commit**

```bash
git add evaluator.py tests/test_evaluator.py
git commit -m "feat: include setup_code in grading prompt for Claude Haiku context"
```

---

## Task 5: Expand `_GENERATION_PROMPT` with aggregation scope, `setup_code` rules, and updated JSON example

**Files:**
- Modify: `generator.py`

- [ ] **Step 1: Add aggregation scope after the existing PANDAS section**

Find the line in `_GENERATION_PROMPT`:
```
df.sort_values(by=, ascending=); df.head(n); df.iloc[n]; df.loc[cond]
```

Insert the following block immediately after it:

```
PANDAS AGGREGATION (valid for any Pandas A or Pandas B slot):
df.groupby('col')['col2'].mean()/sum()/count()/max()/min();
df.groupby('col').agg({'col2': 'sum', 'col3': 'mean'});
df['col'].value_counts();
df.groupby(['col1', 'col2']).size();
Results must be printed with print(). Pandas A or B may be an aggregation question.
```

- [ ] **Step 2: Update the Pandas slot descriptions in the EXAM FORMAT section**

Find:
```
  4. Pandas A (column ops, no filtering)  5. Pandas B (filtering/sorting)  6. Matplotlib
```

Replace with:
```
  4. Pandas A (column ops, computed columns, or aggregation)
  5. Pandas B (filtering, sorting, string ops, or aggregation)
  6. Matplotlib
```

- [ ] **Step 3: Add a SETUP CODE RULES section to `_GENERATION_PROMPT`**

Find the line:
```
═══════════════════════════════════════════════════════
PANDAS DATA STYLE — always use Northwind-style column names & small inline DataFrames
═══════════════════════════════════════════════════════
```

Insert the following new section immediately before it:

```
═══════════════════════════════════════════════════════
SETUP CODE RULES — required for Pandas and Matplotlib questions
═══════════════════════════════════════════════════════
Every Pandas A, Pandas B, and Matplotlib code question MUST include a non-empty setup_code field:
  a) All required imports (import pandas as pd / import matplotlib.pyplot as plt / import numpy as np)
  b) A comment naming the Northwind dataset (e.g. # Northwind Products / Employees / Customers)
  c) A df = pd.DataFrame({...}) with 4–6 rows using Northwind-style columns,
     OR named data variables (Python lists/dicts) for pure Matplotlib questions
  - solution_code must NOT redefine any variable already declared in setup_code
  - prompt must reference the exact column and variable names declared in setup_code
  - For aggregation + plot questions: setup_code provides the raw DataFrame;
    the prompt tells the student to aggregate it and then plot the result
Variables & Data Types, Data Structures, Control Flow: use "" (empty string) for setup_code

```

- [ ] **Step 4: Update the JSON structure example in `_GENERATION_PROMPT`**

Find the `"code"` array example at the bottom of the prompt:

```
  "code": [
    {
      "subject": "<subject name>",
      "prompt": "Write code that produces the following output:",
      "expected_output": "<exact string the code should print, without trailing newline>",
      "solution_code": "<working Python code that prints expected_output>"
    }
  ]
```

Replace with:

```
  "code": [
    {
      "subject": "<subject name>",
      "prompt": "<one clear task sentence referencing the exact variables/columns in setup_code>",
      "setup_code": "<imports + DataFrame/data definition, or empty string for non-Pandas/Matplotlib>",
      "expected_output": "<exact string the code should print, without trailing newline>",
      "solution_code": "<working Python code that uses setup_code variables and prints expected_output>"
    }
  ]
```

- [ ] **Step 5: Run all generator tests**

```
pytest tests/test_generator.py -v
```

Expected: all PASS (prompt changes don't affect unit tests; fixture already has `setup_code`).

- [ ] **Step 6: Commit**

```bash
git add generator.py
git commit -m "feat: add aggregation scope and setup_code rules to generation prompt"
```

---

## Task 6: Render "Given:" block in the frontend

**Files:**
- Modify: `Pyxam.html`

- [ ] **Step 1: Find the `CodeCard` component**

In `Pyxam.html`, find the `CodeCard` component (around line 546). The relevant section looks like:

```jsx
      <div style={{ padding: "22px 26px 26px" }}>
        <p style={{ margin: "0 0 14px", fontSize: 16, color: "var(--fg-0)", fontWeight: 500 }}>{q.prompt}</p>
        <div style={{ marginBottom: 8, display: "flex", alignItems: "center", gap: 8 }}>
          <span style={{ fontSize: 11, color: "var(--fg-3)", fontFamily: "var(--f-mono)", letterSpacing: 0.5, textTransform: "uppercase" }}>Expected stdout</span>
```

- [ ] **Step 2: Insert the "Given:" block between the prompt and the "Expected stdout" divider**

Replace:

```jsx
        <p style={{ margin: "0 0 14px", fontSize: 16, color: "var(--fg-0)", fontWeight: 500 }}>{q.prompt}</p>
        <div style={{ marginBottom: 8, display: "flex", alignItems: "center", gap: 8 }}>
          <span style={{ fontSize: 11, color: "var(--fg-3)", fontFamily: "var(--f-mono)", letterSpacing: 0.5, textTransform: "uppercase" }}>Expected stdout</span>
```

With:

```jsx
        <p style={{ margin: "0 0 14px", fontSize: 16, color: "var(--fg-0)", fontWeight: 500 }}>{q.prompt}</p>
        {q.setup_code && (
          <div style={{ marginBottom: 14 }}>
            <div style={{ marginBottom: 6, display: "flex", alignItems: "center", gap: 8 }}>
              <span style={{ fontSize: 11, color: "var(--fg-3)", fontFamily: "var(--f-mono)", letterSpacing: 0.5, textTransform: "uppercase" }}>Given</span>
              <span style={{ flex: 1, height: 1, background: "var(--line-soft)" }} />
            </div>
            <pre style={{
              margin: 0, padding: "10px 14px",
              background: "var(--bg-inset)",
              border: "1px solid var(--line)",
              borderRadius: "var(--r-md)", fontFamily: "var(--f-mono)", fontSize: 13,
              color: "var(--fg-1)", lineHeight: 1.55, overflow: "auto",
            }}>{q.setup_code}</pre>
          </div>
        )}
        <div style={{ marginBottom: 8, display: "flex", alignItems: "center", gap: 8 }}>
          <span style={{ fontSize: 11, color: "var(--fg-3)", fontFamily: "var(--f-mono)", letterSpacing: 0.5, textTransform: "uppercase" }}>Expected stdout</span>
```

- [ ] **Step 3: Run the full test suite to confirm no regressions**

```
pytest tests/ -v
```

Expected: all PASS.

- [ ] **Step 4: Commit**

```bash
git add Pyxam.html
git commit -m "feat: show setup_code as read-only Given block in CodeCard"
```

---

## Task 7: End-to-end smoke test

- [ ] **Step 1: Start the server**

```
uvicorn server:app --reload
```

- [ ] **Step 2: Open the app and generate an exam**

Open `http://localhost:8000` in a browser. Click **Generate Exam**.

- [ ] **Step 3: Verify Pandas and Matplotlib code questions show a "Given:" block**

Navigate to a Pandas A, Pandas B, and Matplotlib code question. Each should display a read-only "Given:" block with imports and DataFrame/data variables above the answer textarea.

- [ ] **Step 4: Verify Variables/DS/CF code questions do NOT show "Given:" block**

Navigate to code questions 1–3 (Variables, Data Structures, Control Flow). No "Given:" block should appear.

- [ ] **Step 5: Submit an answer using only the logic (no setup code)**

For a Pandas question, write only `print(df.groupby('City')['Salary'].mean())` (no `import pandas` or `df = ...`). Submit. The score screen should show a valid actual output, not a NameError.

- [ ] **Step 6: Commit (if any fixes were made)**

```bash
git add -p
git commit -m "fix: <describe any smoke test fix>"
```
