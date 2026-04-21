# Code Question Context & Aggregation Design

**Date:** 2026-04-21
**Status:** Approved

## Problem

Code questions for Pandas and Matplotlib subjects had no data context. The `prompt` was a single task sentence with no DataFrame definition, so students didn't know what data to work with or which columns were available. Additionally, Pandas aggregation operations (groupby, agg, mean, count) were absent from the generation scope, and question variety was limited.

## Goals

1. Every Pandas and Matplotlib code question shows the student their starting data.
2. The evaluator runs student code in the correct data context automatically.
3. Aggregation questions appear as a natural rotation within the existing Pandas slots.
4. Score stays at exactly 100 (6 code questions × 10 pts + 20 MCQ × 2 pts).

## JSON Schema Change

Add `setup_code` field to every code question object:

```json
{
  "subject": "Pandas A",
  "prompt": "Group df by City and compute the average Salary per city. Print the result sorted descending:",
  "setup_code": "import pandas as pd\n# Northwind Employees\ndf = pd.DataFrame({\n    'EmployeeID': [1,2,3,4,5],\n    'City': ['London','Seattle','London','Tacoma','Seattle'],\n    'Salary': [3200,4100,2900,3800,4400]\n})",
  "expected_output": "City\nSeattle    4250.0\nTacoma     3800.0\nLondon     3050.0\nName: Salary, dtype: float64",
  "solution_code": "print(df.groupby('City')['Salary'].mean().sort_values(ascending=False))"
}
```

Rules:
- `setup_code` is **non-empty** for Pandas A, Pandas B, and Matplotlib questions.
- `setup_code` is **empty string** for Variables & Data Types, Data Structures, and Control Flow questions.
- `setup_code` always includes all required imports.
- Pandas questions include a comment naming the Northwind table (e.g. `# Northwind Products`).
- `solution_code` must not redefine variables already declared in `setup_code`.
- `prompt` must reference the exact column/variable names defined in `setup_code`.
- For aggregation+plot questions: `setup_code` provides the raw DataFrame; the student writes the full pipeline (aggregate then plot) in their answer. The `prompt` makes this explicit (e.g. "Group df by Category, then plot the result as a bar chart:").

## Generator Changes (`generator.py`)

### 1. Expand Pandas scope — add aggregation

New block added to `_GENERATION_PROMPT` after the existing PANDAS section:

```
PANDAS AGGREGATION (valid for Pandas A or B slot):
df.groupby('col').agg({'col2': 'sum'/'mean'/'count'/'max'/'min'});
df.groupby('col')['col2'].mean(); df['col'].value_counts();
df.groupby(['col1','col2']).size(); result printed with print()
```

Pandas A and Pandas B each draw from the full menu: column ops, aggregation, filtering, sorting, string ops. Every exam varies naturally.

### 2. Add setup_code generation rules

New rules in the EXAM FORMAT section:

```
setup_code rules:
- Pandas and Matplotlib questions MUST include setup_code with:
    a) all required imports
    b) a comment naming the Northwind table (# Northwind Products / Employees / etc.)
    c) a df = pd.DataFrame({...}) with 4-6 rows using Northwind-style column names,
       OR named data variables (lists/dicts) for pure Matplotlib questions
- Variables/Data Structures/Control Flow questions use empty string for setup_code
- solution_code must NOT redefine variables already in setup_code
- prompt must reference the exact column/variable names defined in setup_code
```

### 3. Update JSON example in prompt

The `"code"` array example in the prompt includes `setup_code` so Claude knows the field exists.

### 4. `_fix_code_expected_outputs`

Prepend `setup_code` before running `solution_code`:

```python
full_code = (q.get("setup_code", "") + "\n" + solution).strip()
output, success = run_code(full_code)
```

## Evaluator Changes (`evaluator.py`)

### Student code execution

Prepend `setup_code` before running the student's answer:

```python
setup = exam["code"][i].get("setup_code", "")
full_code = (setup + "\n" + code).strip() if setup else code
output, success = run_code(full_code)
```

### Grading prompt

Include `setup_code` in the code section string passed to Claude Haiku:

```
Code Q{n} [{subject}]: {prompt}
  Setup code: {setup_code}
  Expected output: {expected_output}
  User code: {user_code}
  Actual output: {actual_output}
```

## Frontend Changes (`Pyxam.html`)

For each code question where `setup_code` is non-empty, render a read-only "Given:" block above the answer textarea:

- Element: `<pre>` styled with `--bg-inset` background and `--f-mono` font (matches existing dark theme tokens).
- Label: "Given:" in `--fg-2` color above the block.
- Hidden entirely when `setup_code` is `""`.

## Scoring

No change. 6 code questions × 10 pts + 20 MCQ × 2 pts = 100.

## Files Affected

| File | Change |
|------|--------|
| `generator.py` | Expand Pandas scope; add `setup_code` rules to prompt; update JSON example; fix `_fix_code_expected_outputs` to prepend setup_code |
| `evaluator.py` | Prepend `setup_code` in student code execution; include `setup_code` in grading prompt string |
| `Pyxam.html` | Render read-only "Given:" block when `setup_code` is non-empty |
| `server.py` | No changes |
| `tests/test_generator.py` | Update fixtures and assertions for new `setup_code` field |
| `tests/test_evaluator.py` | Update tests to cover setup_code prepend behavior |
