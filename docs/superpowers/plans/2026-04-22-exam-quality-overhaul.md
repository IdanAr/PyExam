# Exam Quality Overhaul Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Fix the MCQ empty-answer bug, add concept-tag adaptive difficulty, and restructure the history exclusion logic so only mastered questions are excluded.

**Architecture:** Eight sequential tasks across `generator.py` and `history.py`. Issues 1 and 2 are independent; Issue 3 feeds data into Issue 2, so Tasks 3–7 (history restructure + new history functions) run before Task 8 (prompt injection). All tasks follow TDD: tests written and confirmed failing before implementation.

**Tech Stack:** Python 3.11+, pytest, anthropic SDK, `difflib` (stdlib)

---

## File Map

| File | What changes |
|------|-------------|
| `generator.py` | Add `_validate_mcq_structure`; empty-output guard in `_fix_mcq_code_answers`; MCQ validation + history injection in `generate_exam`; `concept` field in `_GENERATION_PROMPT` |
| `history.py` | Add `import difflib`; new: `normalize_concept`, `_collect_known_concepts`, `build_mastered_concepts`, `compute_difficulty_targets`, `compute_difficulty_distribution`; updated: `save_exam_to_history`, `save_correct_answers`, `build_exclusion_list` |
| `tests/test_generator.py` | 4 new MCQ bug tests; 3 new injection tests; 1 updated existing test |
| `tests/test_history.py` | Update `_make_exam` helper; 8 updated exclusion list tests; ~16 new tests for new functions |

---

## Task 1: Guard against empty output in `_fix_mcq_code_answers`

**Files:**
- Modify: `generator.py` (inside `_fix_mcq_code_answers`, lines 214–217)
- Test: `tests/test_generator.py` (inside `class TestFixMcqCodeAnswers`)

- [ ] **Step 1: Write the failing tests**

Add inside `class TestFixMcqCodeAnswers` in `tests/test_generator.py`:

```python
def test_skips_when_snippet_produces_no_output(self):
    """A snippet that runs successfully but prints nothing must not modify the question."""
    q = {
        "subject": "Variables",
        "question": "What does this evaluate to?",
        "code_snippet": "x = 2 + 2",  # no print()
        "options": {"A": "4", "B": "2", "C": "None", "D": "Error"},
        "correct": "A",
    }
    original_options = q["options"].copy()
    _fix_mcq_code_answers([q])
    assert q["correct"] == "A"
    assert q["options"] == original_options

def test_skips_when_snippet_produces_only_whitespace(self):
    """run_code strips output, so a snippet printing only spaces produces '' and must be skipped."""
    q = {
        "subject": "Variables",
        "question": "What does this print?",
        "code_snippet": "print('   ')",
        "options": {"A": "4", "B": "   ", "C": "None", "D": "Error"},
        "correct": "A",
    }
    original_options = q["options"].copy()
    original_correct = q["correct"]
    _fix_mcq_code_answers([q])
    assert q["correct"] == original_correct
    assert q["options"] == original_options
```

- [ ] **Step 2: Run tests to confirm they fail**

```
pytest tests/test_generator.py::TestFixMcqCodeAnswers::test_skips_when_snippet_produces_no_output tests/test_generator.py::TestFixMcqCodeAnswers::test_skips_when_snippet_produces_only_whitespace -v
```

Expected: both FAIL — option A gets overwritten with `""`.

- [ ] **Step 3: Add the guard**

In `generator.py`, in `_fix_mcq_code_answers`, add one line immediately after `actual = output`:

```python
        output, success = run_code(snippet)
        if not success:
            continue

        actual = output
        if not actual:          # snippet ran but produced no output — skip
            continue
        correct_letter = q.get("correct", "A")
```

- [ ] **Step 4: Run tests to confirm they pass**

```
pytest tests/test_generator.py::TestFixMcqCodeAnswers -v
```

Expected: all pass.

- [ ] **Step 5: Commit**

```bash
git add generator.py tests/test_generator.py
git commit -m "fix: skip MCQ reconciliation when code snippet produces no output"
```

---

## Task 2: Add MCQ structural validation to `generate_exam`

**Files:**
- Modify: `generator.py` (add `_validate_mcq_structure`; update retry loop in `generate_exam`)
- Test: `tests/test_generator.py` (top-level functions)

- [ ] **Step 1: Write the failing tests**

Add to `tests/test_generator.py` after `_make_mock_exam`:

```python
def _make_exam_with_empty_correct():
    exam = _make_mock_exam()
    exam["mcq"][0]["correct"] = ""
    return exam

def _make_exam_with_empty_option():
    exam = _make_mock_exam()
    exam["mcq"][0]["options"]["A"] = ""
    return exam

def test_generate_exam_rejects_empty_correct_field():
    """If Claude returns correct='' on any MCQ, treat as malformed and raise ValueError."""
    client = _make_client(json.dumps(_make_exam_with_empty_correct()))
    with pytest.raises(ValueError):
        generate_exam("text", client)
    assert client.messages.create.call_count == 2

def test_generate_exam_rejects_empty_option_text():
    """If Claude returns an option with empty text on any MCQ, treat as malformed and raise ValueError."""
    client = _make_client(json.dumps(_make_exam_with_empty_option()))
    with pytest.raises(ValueError):
        generate_exam("text", client)
    assert client.messages.create.call_count == 2
```

- [ ] **Step 2: Run tests to confirm they fail**

```
pytest tests/test_generator.py::test_generate_exam_rejects_empty_correct_field tests/test_generator.py::test_generate_exam_rejects_empty_option_text -v
```

Expected: both FAIL — the malformed exam is returned instead of raising.

- [ ] **Step 3: Add `_validate_mcq_structure` and wire into `generate_exam`**

Add this function to `generator.py` between `_fix_code_expected_outputs` and `generate_exam`:

```python
def _validate_mcq_structure(mcq_list: list[dict]) -> bool:
    """Return False if any MCQ has an invalid correct letter or an empty option text."""
    valid_letters = {"A", "B", "C", "D"}
    for q in mcq_list:
        if q.get("correct") not in valid_letters:
            return False
        options = q.get("options", {})
        if not all(options.get(letter, "").strip() for letter in valid_letters):
            return False
    return True
```

In `generate_exam`, inside the retry loop, add the validation call:

```python
            if len(exam.get("mcq", [])) == 20 and len(exam.get("code", [])) == 6:
                if not _validate_mcq_structure(exam["mcq"]):
                    continue
                _fix_mcq_code_answers(exam["mcq"])
                _fix_code_expected_outputs(exam["code"])
                return exam
```

- [ ] **Step 4: Run the full test suite**

```
pytest -v
```

Expected: all pass.

- [ ] **Step 5: Commit**

```bash
git add generator.py tests/test_generator.py
git commit -m "fix: reject exams with empty correct letter or empty option text"
```

---

## Task 3: Fix code question fingerprint and restructure `build_exclusion_list`

This task changes the code question fingerprint from `expected_output` to `subject + "\n" + prompt`, restructures `build_exclusion_list` to include only mastered fingerprints (not failed ones), and updates all existing tests that break as a result.

**Files:**
- Modify: `history.py` (`save_exam_to_history`, `save_correct_answers`, `build_exclusion_list`)
- Modify: `tests/test_history.py` (update `_make_exam` helper + 10 updated tests + 5 new tests)
- Modify: `tests/test_generator.py` (1 updated test)

- [ ] **Step 1: Write the new failing tests**

Add to `tests/test_history.py`:

```python
def test_save_exam_uses_subject_prompt_fingerprint_for_code(tmp_path):
    """Code questions are fingerprinted as 'subject\\nprompt', not expected_output."""
    p = tmp_path / "history.json"
    exam = {
        "mcq": [],
        "code": [{
            "subject": "Control Flow",
            "prompt": "Print numbers 1 to 5:",
            "expected_output": "1\n2\n3\n4\n5",
            "solution_code": "for i in range(1, 6): print(i)",
            "setup_code": "",
        }],
    }
    save_exam_to_history(exam, p)
    history = load_history(p)
    assert "Control Flow\nPrint numbers 1 to 5:" in history[0]["questions"]
    assert "1\n2\n3\n4\n5" not in history[0]["questions"]


def test_save_correct_answers_uses_subject_prompt_fingerprint_for_code(tmp_path):
    """save_correct_answers uses subject+prompt fingerprint for mastered code questions."""
    p = tmp_path / "history.json"
    exam = {
        "mcq": [],
        "code": [{
            "subject": "Variables & Data Types",
            "prompt": "Print the value of x:",
            "expected_output": "42",
            "solution_code": "print(42)",
            "setup_code": "",
        }],
    }
    save_exam_to_history(exam, p)
    save_correct_answers(exam, [], [_make_code_result(9)], p)
    history = load_history(p)
    assert "Variables & Data Types\nPrint the value of x:" in history[-1]["mastered"]
    assert "42" not in history[-1]["mastered"]


def test_build_exclusion_list_only_includes_mastered():
    """Failed questions (seen but not mastered) must never appear in the exclusion list."""
    history = [{"questions": ["failed_q", "mastered_q"], "mastered": ["mastered_q"]}]
    result = build_exclusion_list(history, shuffle_factor=0.0)
    assert "mastered_q" in result
    assert "failed_q" not in result


def test_build_exclusion_list_all_mastered_no_shuffle():
    """With shuffle_factor=0.0, all mastered fingerprints are returned."""
    history = [{"questions": ["q1", "q2"], "mastered": ["q1", "q2"]}]
    result = build_exclusion_list(history, shuffle_factor=0.0)
    assert sorted(result) == ["q1", "q2"]


def test_build_exclusion_list_shuffle_reduces_mastered_count():
    """shuffle_factor=0.5 keeps ~50% of mastered fingerprints."""
    mastered = [f"q{i}" for i in range(100)]
    history = [{"questions": mastered, "mastered": mastered}]
    result = build_exclusion_list(history, shuffle_factor=0.5)
    assert len(result) == 50


def test_build_exclusion_list_mastered_deduped_across_sessions():
    """Same mastered fingerprint in multiple entries appears only once."""
    history = [
        {"questions": ["shared"], "mastered": ["shared"]},
        {"questions": ["shared", "other"], "mastered": ["shared", "other"]},
    ]
    result = build_exclusion_list(history, shuffle_factor=0.0)
    assert result.count("shared") == 1
    assert "other" in result
```

- [ ] **Step 2: Update `_make_exam` and existing broken tests in `tests/test_history.py`**

The `_make_exam` helper gives all code questions the same `prompt`, which would produce identical fingerprints. Update it so each code question gets a unique prompt:

```python
def _make_exam(mcq_questions=None, code_outputs=None, code_snippets=None):
    mcq_questions = mcq_questions or ["MCQ question 0", "MCQ question 1"]
    code_outputs = code_outputs or ["output 0"]
    code_snippets = code_snippets or [""] * len(mcq_questions)
    return {
        "mcq": [
            {
                "subject": "Test",
                "question": q,
                "code_snippet": s,
                "options": {"A": "a", "B": "b", "C": "c", "D": "d"},
                "correct": "A",
            }
            for q, s in zip(mcq_questions, code_snippets)
        ],
        "code": [
            {
                "subject": "Test",
                "prompt": f"Write code that produces {o}:",
                "expected_output": o,
                "solution_code": "print(1)",
            }
            for o in code_outputs
        ],
    }
```

Now update the tests that depended on `expected_output` being stored as the fingerprint. Replace these existing tests:

```python
# REPLACE test_save_extracts_mcq_and_code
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
    assert "Test\nWrite code that produces Hello World:" in history[0]["questions"]


# REPLACE test_save_correct_answers_creates_mastered_list
def test_save_correct_answers_creates_mastered_list(tmp_path):
    p = tmp_path / "history.json"
    exam = _make_exam(
        mcq_questions=["What is a list?"],
        code_outputs=["Hello World"],
        code_snippets=[""],
    )
    save_exam_to_history(exam, p)
    save_correct_answers(exam, [_make_mcq_result(True)], [_make_code_result(9)], p)
    history = load_history(p)
    assert "What is a list?" in history[-1]["mastered"]
    assert "Test\nWrite code that produces Hello World:" in history[-1]["mastered"]


# REPLACE test_save_correct_answers_code_threshold
def test_save_correct_answers_code_threshold(tmp_path):
    p = tmp_path / "history.json"
    exam = _make_exam(
        mcq_questions=[],
        code_outputs=["score7", "score8", "score10"],
        code_snippets=[],
    )
    save_exam_to_history(exam, p)
    save_correct_answers(
        exam,
        [],
        [_make_code_result(7), _make_code_result(8), _make_code_result(10)],
        p,
    )
    history = load_history(p)
    assert "Test\nWrite code that produces score7:" not in history[-1]["mastered"]
    assert "Test\nWrite code that produces score8:" in history[-1]["mastered"]
    assert "Test\nWrite code that produces score10:" in history[-1]["mastered"]


# REPLACE test_build_exclusion_list_no_shuffle
def test_build_exclusion_list_no_shuffle():
    history = [{"questions": ["q1", "q2", "q3"], "mastered": ["q1", "q2", "q3"]}]
    result = build_exclusion_list(history, shuffle_factor=0.0)
    assert sorted(result) == ["q1", "q2", "q3"]


# REPLACE test_build_exclusion_list_full_shuffle
def test_build_exclusion_list_full_shuffle():
    history = [{"questions": ["q1", "q2", "q3"], "mastered": ["q1", "q2", "q3"]}]
    result = build_exclusion_list(history, shuffle_factor=1.0)
    assert result == []


# REPLACE test_build_exclusion_list_partial_shuffle
def test_build_exclusion_list_partial_shuffle():
    mastered = [f"q{i}" for i in range(100)]
    history = [{"questions": mastered, "mastered": mastered}]
    result = build_exclusion_list(history, shuffle_factor=0.2)
    assert len(result) == 80


# REPLACE test_build_exclusion_list_flattens_multiple_exams
def test_build_exclusion_list_flattens_multiple_exams():
    history = [
        {"questions": ["q1", "q2"], "mastered": ["q1", "q2"]},
        {"questions": ["q3", "q4"], "mastered": ["q3", "q4"]},
    ]
    result = build_exclusion_list(history, shuffle_factor=0.0)
    assert sorted(result) == ["q1", "q2", "q3", "q4"]


# REPLACE test_build_exclusion_list_mastered_always_included
# (behavior changed: shuffle_factor=1.0 now returns [] since shuffle applies to mastered too)
def test_build_exclusion_list_full_shuffle_returns_empty():
    history = [{"questions": ["q1", "q2"], "mastered": ["q1", "q2"]}]
    result = build_exclusion_list(history, shuffle_factor=1.0)
    assert result == []


# REPLACE test_build_exclusion_list_no_duplicates
def test_build_exclusion_list_no_duplicates():
    history = [{"questions": ["shared", "m2"], "mastered": ["shared", "m2"]}]
    result = build_exclusion_list(history, shuffle_factor=0.0)
    assert result.count("shared") == 1
    assert "m2" in result


# REPLACE test_build_exclusion_list_mastered_not_shuffled_out
def test_build_exclusion_list_mastered_in_result_with_zero_shuffle():
    history = [{"questions": ["always_here"], "mastered": ["always_here"]}]
    result = build_exclusion_list(history, shuffle_factor=0.0)
    assert "always_here" in result


# REPLACE test_build_exclusion_list_deduplicates_questions
def test_build_exclusion_list_deduplicates_mastered():
    history = [
        {"questions": ["shared_q", "unique_q1"], "mastered": ["shared_q", "unique_q1"]},
        {"questions": ["shared_q", "unique_q2"], "mastered": ["shared_q", "unique_q2"]},
    ]
    result = build_exclusion_list(history, shuffle_factor=0.0)
    assert result.count("shared_q") == 1
    assert "unique_q1" in result
    assert "unique_q2" in result
```

Also update `tests/test_generator.py` — the existing test `test_generate_exam_injects_exclusions_when_history_provided` checks for `"RECENTLY USED QUESTIONS"` which we're renaming to `"MASTERED QUESTIONS"`. Update its history fixture to include a `mastered` field and update the heading assertion:

```python
# REPLACE test_generate_exam_injects_exclusions_when_history_provided
def test_generate_exam_injects_exclusions_when_history_provided():
    history = [
        {
            "questions": ["What does list.append return?", "Hello World"],
            "mastered": ["What does list.append return?", "Hello World"],
        }
    ]
    captured_content = []

    client = MagicMock()
    response = MagicMock()
    response.content = [MagicMock(text=json.dumps(_make_mock_exam()))]

    def capture_call(**kwargs):
        captured_content.append(kwargs["messages"][0]["content"])
        return response

    client.messages.create.side_effect = capture_call

    generate_exam("notebook text", client, history)

    assert len(captured_content) == 1
    content = captured_content[0]
    assert "MASTERED QUESTIONS" in content
    assert "- What does list.append return?" in content
    assert "- Hello World" in content
    exclusion_pos = content.index("MASTERED QUESTIONS")
    course_pos = content.index("Course material:")
    assert exclusion_pos < course_pos
```

- [ ] **Step 3: Run tests to confirm the new and updated tests fail**

```
pytest tests/test_history.py tests/test_generator.py -v
```

Expected: multiple failures on the new/updated tests; all old (untouched) tests still pass.

- [ ] **Step 4: Implement the fingerprint fix in `save_exam_to_history`**

Replace `save_exam_to_history` in `history.py`:

```python
def save_exam_to_history(exam: dict, path: Path = HISTORY_PATH) -> None:
    mcq_fingerprints = [
        (q["question"] + "\n" + q["code_snippet"]).strip()
        if q.get("code_snippet", "").strip()
        else q["question"]
        for q in exam.get("mcq", [])
        if q.get("question")
    ]
    code_fingerprints = [
        q.get("subject", "") + "\n" + q.get("prompt", "")
        for q in exam.get("code", [])
        if q.get("prompt")
    ]
    entry = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "questions": mcq_fingerprints + code_fingerprints,
        "concepts": [],
        "mastered": [],
        "mastered_concepts": [],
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

- [ ] **Step 5: Implement the fingerprint fix in `save_correct_answers`**

Replace `save_correct_answers` in `history.py`:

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

    mastered: list[str] = []
    for q, r in zip(exam.get("mcq", []), mcq_results):
        if r.get("correct") is True:
            fingerprint = (
                (q["question"] + "\n" + q["code_snippet"]).strip()
                if q.get("code_snippet", "").strip()
                else q["question"]
            )
            mastered.append(fingerprint)
    for q, r in zip(exam.get("code", []), code_results):
        if r.get("score", 0) >= 8:
            mastered.append(q.get("subject", "") + "\n" + q.get("prompt", ""))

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

- [ ] **Step 6: Replace `build_exclusion_list` in `history.py`**

```python
def build_exclusion_list(history: list[dict], shuffle_factor: float = 0.2) -> list[str]:
    """Return mastered question fingerprints for the exclusion prompt section.

    Failed questions (seen but not mastered) are intentionally excluded from this
    list so Claude can naturally revisit them. shuffle_factor controls what fraction
    of mastered questions are withheld to allow occasional reinforcement of known topics.
    """
    shuffle_factor = max(0.0, min(1.0, shuffle_factor))

    seen: set[str] = set()
    all_mastered: list[str] = []
    for entry in history:
        for q in entry.get("mastered", []):
            if q not in seen:
                seen.add(q)
                all_mastered.append(q)

    if not all_mastered or shuffle_factor >= 1.0:
        return []

    keep_count = round(len(all_mastered) * (1 - shuffle_factor))
    if keep_count <= 0:
        return []
    return random.sample(all_mastered, keep_count)
```

- [ ] **Step 7: Run the full test suite**

```
pytest -v
```

Expected: all pass.

- [ ] **Step 8: Commit**

```bash
git add history.py tests/test_history.py tests/test_generator.py
git commit -m "fix: use subject+prompt fingerprint for code questions; restructure build_exclusion_list to mastered-only"
```

---

## Task 4: Add `normalize_concept` to `history.py`

**Files:**
- Modify: `history.py` (add `import difflib`; add `normalize_concept`)
- Test: `tests/test_history.py`

- [ ] **Step 1: Write the failing tests**

Add to `tests/test_history.py` (add `normalize_concept` to the import at the top):

```python
from history import (
    load_history, save_exam_to_history, build_exclusion_list,
    save_correct_answers, normalize_concept,
)
```

Add the tests:

```python
def test_normalize_concept_lowercases_and_hyphenates():
    known: set[str] = set()
    result = normalize_concept("List Append vs Extend", known)
    assert result == "list-append-vs-extend"
    assert "list-append-vs-extend" in known


def test_normalize_concept_replaces_underscores():
    known: set[str] = set()
    result = normalize_concept("dict_pop_return", known)
    assert result == "dict-pop-return"


def test_normalize_concept_matches_close_existing_slug():
    known = {"list-append-vs-extend"}
    result = normalize_concept("list append vs extend", known)
    assert result == "list-append-vs-extend"
    assert len(known) == 1  # no new entry added


def test_normalize_concept_adds_new_when_no_match():
    known: set[str] = {"dataframe-groupby-mean"}
    result = normalize_concept("set-uniqueness", known)
    assert result == "set-uniqueness"
    assert "set-uniqueness" in known
    assert len(known) == 2


def test_normalize_concept_dissimilar_tag_treated_as_new():
    known = {"list-append-vs-extend"}
    result = normalize_concept("dict-pop-return", known)
    assert result == "dict-pop-return"
    assert "dict-pop-return" in known
    assert "list-append-vs-extend" in known
```

- [ ] **Step 2: Run tests to confirm they fail**

```
pytest tests/test_history.py::test_normalize_concept_lowercases_and_hyphenates -v
```

Expected: FAIL (ImportError).

- [ ] **Step 3: Add `import difflib` and implement `normalize_concept`**

Add `import difflib` at the top of `history.py` alongside the existing imports.

Add the function immediately after the `MAX_HISTORY = 10` constant:

```python
def normalize_concept(tag: str, known_concepts: set[str], threshold: float = 0.8) -> str:
    """Normalize a concept slug and resolve it to the nearest canonical form if close enough.

    Mutates known_concepts by adding the normalized tag when no match is found.
    """
    normalized = tag.lower().strip().replace(" ", "-").replace("_", "-")
    matches = difflib.get_close_matches(normalized, known_concepts, n=1, cutoff=threshold)
    if matches:
        return matches[0]
    known_concepts.add(normalized)
    return normalized
```

- [ ] **Step 4: Run tests to confirm they pass**

```
pytest tests/test_history.py::test_normalize_concept_lowercases_and_hyphenates tests/test_history.py::test_normalize_concept_replaces_underscores tests/test_history.py::test_normalize_concept_matches_close_existing_slug tests/test_history.py::test_normalize_concept_adds_new_when_no_match tests/test_history.py::test_normalize_concept_dissimilar_tag_treated_as_new -v
```

Expected: all pass.

- [ ] **Step 5: Commit**

```bash
git add history.py tests/test_history.py
git commit -m "feat: add normalize_concept with difflib fuzzy matching"
```

---

## Task 5: Store concept slugs in `save_exam_to_history` and `save_correct_answers`

Concepts are stored as `{"slug": "...", "subject": "..."}` dicts so that subject context is available for per-topic difficulty calculations in later tasks.

**Files:**
- Modify: `history.py` (add `_collect_known_concepts`; update both save functions)
- Test: `tests/test_history.py`

- [ ] **Step 1: Write the failing tests**

Add to `tests/test_history.py`:

```python
def test_save_exam_stores_concepts(tmp_path):
    p = tmp_path / "history.json"
    exam = {
        "mcq": [{
            "subject": "Data Structures",
            "concept": "list-append-vs-extend",
            "question": "Q?", "code_snippet": "",
            "options": {"A": "a", "B": "b", "C": "c", "D": "d"}, "correct": "A",
        }],
        "code": [{
            "subject": "Pandas A",
            "concept": "dataframe-computed-column",
            "prompt": "Create a computed column:",
            "setup_code": "", "expected_output": "10", "solution_code": "print(10)",
        }],
    }
    save_exam_to_history(exam, p)
    history = load_history(p)
    slugs = [c["slug"] for c in history[0]["concepts"]]
    subjects = [c["subject"] for c in history[0]["concepts"]]
    assert "list-append-vs-extend" in slugs
    assert "dataframe-computed-column" in slugs
    assert "Data Structures" in subjects
    assert "Pandas A" in subjects


def test_save_exam_normalizes_concept_slugs_across_sessions(tmp_path):
    p = tmp_path / "history.json"
    exam1 = {
        "mcq": [{
            "subject": "Data Structures", "concept": "list-append-vs-extend",
            "question": "Q1?", "code_snippet": "",
            "options": {"A": "a", "B": "b", "C": "c", "D": "d"}, "correct": "A",
        }],
        "code": [],
    }
    exam2 = {
        "mcq": [{
            "subject": "Data Structures", "concept": "List Append vs Extend",
            "question": "Q2?", "code_snippet": "",
            "options": {"A": "a", "B": "b", "C": "c", "D": "d"}, "correct": "A",
        }],
        "code": [],
    }
    save_exam_to_history(exam1, p)
    save_exam_to_history(exam2, p)
    history = load_history(p)
    slugs_session2 = [c["slug"] for c in history[1]["concepts"]]
    assert slugs_session2 == ["list-append-vs-extend"]


def test_save_exam_skips_questions_without_concept(tmp_path):
    p = tmp_path / "history.json"
    exam = {
        "mcq": [{
            "subject": "Data Structures", "question": "Q?", "code_snippet": "",
            "options": {"A": "a", "B": "b", "C": "c", "D": "d"}, "correct": "A",
        }],
        "code": [],
    }
    save_exam_to_history(exam, p)
    history = load_history(p)
    assert history[0]["concepts"] == []


def test_save_correct_answers_stores_mastered_concepts(tmp_path):
    p = tmp_path / "history.json"
    exam = {
        "mcq": [{
            "subject": "Data Structures", "concept": "list-append-vs-extend",
            "question": "Q?", "code_snippet": "",
            "options": {"A": "a", "B": "b", "C": "c", "D": "d"}, "correct": "A",
        }],
        "code": [{
            "subject": "Pandas A", "concept": "dataframe-computed-column",
            "prompt": "Create a computed column:",
            "setup_code": "", "expected_output": "10", "solution_code": "print(10)",
        }],
    }
    save_exam_to_history(exam, p)
    save_correct_answers(exam, [_make_mcq_result(True)], [_make_code_result(9)], p)
    history = load_history(p)
    mc = history[-1]["mastered_concepts"]
    slugs = [c["slug"] for c in mc]
    assert "list-append-vs-extend" in slugs
    assert "dataframe-computed-column" in slugs


def test_save_correct_answers_excludes_wrong_concepts(tmp_path):
    p = tmp_path / "history.json"
    exam = {
        "mcq": [{
            "subject": "Data Structures", "concept": "set-uniqueness",
            "question": "Q?", "code_snippet": "",
            "options": {"A": "a", "B": "b", "C": "c", "D": "d"}, "correct": "A",
        }],
        "code": [],
    }
    save_exam_to_history(exam, p)
    save_correct_answers(exam, [_make_mcq_result(False)], [], p)
    history = load_history(p)
    assert history[-1]["mastered_concepts"] == []
```

- [ ] **Step 2: Run tests to confirm they fail**

```
pytest tests/test_history.py::test_save_exam_stores_concepts tests/test_history.py::test_save_correct_answers_stores_mastered_concepts -v
```

Expected: both FAIL.

- [ ] **Step 3: Add `_collect_known_concepts` helper to `history.py`**

Add immediately after `normalize_concept`:

```python
def _collect_known_concepts(history: list[dict]) -> set[str]:
    """Extract all concept slugs from history to seed the normalization set."""
    return {
        c.get("slug", "")
        for entry in history
        for c in entry.get("concepts", [])
        if isinstance(c, dict) and c.get("slug")
    }
```

- [ ] **Step 4: Update `save_exam_to_history` to populate `concepts`**

Replace `save_exam_to_history` in `history.py`:

```python
def save_exam_to_history(exam: dict, path: Path = HISTORY_PATH) -> None:
    history = load_history(path)
    known_concepts = _collect_known_concepts(history)

    mcq_fingerprints = [
        (q["question"] + "\n" + q["code_snippet"]).strip()
        if q.get("code_snippet", "").strip()
        else q["question"]
        for q in exam.get("mcq", [])
        if q.get("question")
    ]
    code_fingerprints = [
        q.get("subject", "") + "\n" + q.get("prompt", "")
        for q in exam.get("code", [])
        if q.get("prompt")
    ]

    concepts: list[dict] = []
    for q in exam.get("mcq", []) + exam.get("code", []):
        raw = q.get("concept", "").strip()
        if raw:
            slug = normalize_concept(raw, known_concepts)
            concepts.append({"slug": slug, "subject": q.get("subject", "")})

    entry = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "questions": mcq_fingerprints + code_fingerprints,
        "concepts": concepts,
        "mastered": [],
        "mastered_concepts": [],
    }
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

- [ ] **Step 5: Update `save_correct_answers` to populate `mastered_concepts`**

Replace `save_correct_answers` in `history.py`:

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
    known_concepts = _collect_known_concepts(history)

    mastered: list[str] = []
    mastered_concepts: list[dict] = []

    for q, r in zip(exam.get("mcq", []), mcq_results):
        if r.get("correct") is True:
            fingerprint = (
                (q["question"] + "\n" + q["code_snippet"]).strip()
                if q.get("code_snippet", "").strip()
                else q["question"]
            )
            mastered.append(fingerprint)
            raw = q.get("concept", "").strip()
            if raw:
                slug = normalize_concept(raw, known_concepts)
                mastered_concepts.append({"slug": slug, "subject": q.get("subject", "")})

    for q, r in zip(exam.get("code", []), code_results):
        if r.get("score", 0) >= 8:
            mastered.append(q.get("subject", "") + "\n" + q.get("prompt", ""))
            raw = q.get("concept", "").strip()
            if raw:
                slug = normalize_concept(raw, known_concepts)
                mastered_concepts.append({"slug": slug, "subject": q.get("subject", "")})

    history[-1]["mastered"] = mastered
    history[-1]["mastered_concepts"] = mastered_concepts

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

- [ ] **Step 6: Run the full test suite**

```
pytest -v
```

Expected: all pass.

- [ ] **Step 7: Commit**

```bash
git add history.py tests/test_history.py
git commit -m "feat: store concept slugs in history with normalization"
```

---

## Task 6: Add `build_mastered_concepts`

**Files:**
- Modify: `history.py` (add function after `build_exclusion_list`)
- Test: `tests/test_history.py`

- [ ] **Step 1: Write the failing tests**

Add `build_mastered_concepts` to the import at the top of `tests/test_history.py`:

```python
from history import (
    load_history, save_exam_to_history, build_exclusion_list,
    save_correct_answers, normalize_concept, build_mastered_concepts,
)
```

Add the tests:

```python
def test_build_mastered_concepts_empty_history():
    assert build_mastered_concepts([]) == []


def test_build_mastered_concepts_returns_slugs_as_strings():
    history = [{
        "mastered_concepts": [
            {"slug": "list-append-vs-extend", "subject": "Data Structures"},
            {"slug": "dict-pop-return", "subject": "Data Structures"},
        ]
    }]
    result = build_mastered_concepts(history)
    assert "list-append-vs-extend" in result
    assert "dict-pop-return" in result


def test_build_mastered_concepts_deduplicates_across_sessions():
    history = [
        {"mastered_concepts": [{"slug": "list-append-vs-extend", "subject": "DS"}]},
        {"mastered_concepts": [{"slug": "list-append-vs-extend", "subject": "DS"}]},
    ]
    result = build_mastered_concepts(history)
    assert result.count("list-append-vs-extend") == 1


def test_build_mastered_concepts_handles_missing_field():
    history = [{"questions": ["q1"], "mastered": ["q1"]}]
    assert build_mastered_concepts(history) == []
```

- [ ] **Step 2: Run tests to confirm they fail**

```
pytest tests/test_history.py::test_build_mastered_concepts_empty_history -v
```

Expected: FAIL (ImportError).

- [ ] **Step 3: Implement `build_mastered_concepts`**

Add to `history.py` after `build_exclusion_list`:

```python
def build_mastered_concepts(history: list[dict]) -> list[str]:
    """Return a deduplicated list of mastered concept slugs across all history entries."""
    seen: set[str] = set()
    result: list[str] = []
    for entry in history:
        for c in entry.get("mastered_concepts", []):
            slug = c.get("slug", "") if isinstance(c, dict) else str(c)
            if slug and slug not in seen:
                seen.add(slug)
                result.append(slug)
    return result
```

- [ ] **Step 4: Run tests to confirm they pass**

```
pytest tests/test_history.py::test_build_mastered_concepts_empty_history tests/test_history.py::test_build_mastered_concepts_returns_slugs_as_strings tests/test_history.py::test_build_mastered_concepts_deduplicates_across_sessions tests/test_history.py::test_build_mastered_concepts_handles_missing_field -v
```

Expected: all pass.

- [ ] **Step 5: Commit**

```bash
git add history.py tests/test_history.py
git commit -m "feat: add build_mastered_concepts"
```

---

## Task 7: Add `compute_difficulty_targets` and `compute_difficulty_distribution`

**Files:**
- Modify: `history.py` (add constant `_EXAM_TOPICS` and two new functions)
- Test: `tests/test_history.py`

- [ ] **Step 1: Write the failing tests**

Add `compute_difficulty_targets, compute_difficulty_distribution` to the import in `tests/test_history.py`:

```python
from history import (
    load_history, save_exam_to_history, build_exclusion_list, save_correct_answers,
    normalize_concept, build_mastered_concepts,
    compute_difficulty_targets, compute_difficulty_distribution,
)
```

Add the tests:

```python
_TOPICS = [
    "Variables & Data Types", "Data Structures", "Control Flow",
    "Pandas A", "Pandas B", "Matplotlib",
]


def test_compute_difficulty_targets_empty_history_all_easy_medium():
    result = compute_difficulty_targets([])
    for topic in _TOPICS:
        assert result[topic] == "easy and medium"


def test_compute_difficulty_targets_low_mastery_returns_easy_medium():
    history = [{
        "concepts": [
            {"slug": "c1", "subject": "Data Structures"},
            {"slug": "c2", "subject": "Data Structures"},
            {"slug": "c3", "subject": "Data Structures"},
        ],
        "mastered_concepts": [{"slug": "c1", "subject": "Data Structures"}],
    }]
    result = compute_difficulty_targets(history)
    assert result["Data Structures"] == "easy and medium"  # 1/3 = 33%


def test_compute_difficulty_targets_medium_mastery_returns_medium_hard():
    history = [{
        "concepts": [
            {"slug": "c1", "subject": "Control Flow"},
            {"slug": "c2", "subject": "Control Flow"},
        ],
        "mastered_concepts": [{"slug": "c1", "subject": "Control Flow"}],
    }]
    result = compute_difficulty_targets(history)
    assert result["Control Flow"] == "medium and hard"  # 1/2 = 50%


def test_compute_difficulty_targets_high_mastery_returns_hard_only():
    concepts = [{"slug": f"c{i}", "subject": "Pandas A"} for i in range(3)]
    history = [{"concepts": concepts, "mastered_concepts": concepts}]
    result = compute_difficulty_targets(history)
    assert result["Pandas A"] == "hard only"  # 3/3 = 100%


def test_compute_difficulty_targets_untested_topic_defaults_easy_medium():
    history = [{
        "concepts": [{"slug": "c1", "subject": "Data Structures"}],
        "mastered_concepts": [{"slug": "c1", "subject": "Data Structures"}],
    }]
    result = compute_difficulty_targets(history)
    assert result["Matplotlib"] == "easy and medium"


def test_compute_difficulty_distribution_no_history():
    assert compute_difficulty_distribution([]) == (6, 10, 4)


def test_compute_difficulty_distribution_low_mastery():
    seen = [{"slug": f"c{i}", "subject": "Data Structures"} for i in range(10)]
    mastered = [{"slug": "c0", "subject": "Data Structures"}]  # 10%
    history = [{"concepts": seen, "mastered_concepts": mastered}]
    assert compute_difficulty_distribution(history) == (6, 10, 4)


def test_compute_difficulty_distribution_medium_mastery():
    seen = [{"slug": f"c{i}", "subject": "Data Structures"} for i in range(10)]
    mastered = [{"slug": f"c{i}", "subject": "Data Structures"} for i in range(5)]  # 50%
    history = [{"concepts": seen, "mastered_concepts": mastered}]
    assert compute_difficulty_distribution(history) == (4, 9, 7)


def test_compute_difficulty_distribution_high_mastery():
    seen = [{"slug": f"c{i}", "subject": "Pandas A"} for i in range(10)]
    mastered = [{"slug": f"c{i}", "subject": "Pandas A"} for i in range(7)]  # 70%
    history = [{"concepts": seen, "mastered_concepts": mastered}]
    assert compute_difficulty_distribution(history) == (2, 8, 10)


def test_compute_difficulty_distribution_very_high_mastery():
    seen = [{"slug": f"c{i}", "subject": "Control Flow"} for i in range(10)]
    mastered = [{"slug": f"c{i}", "subject": "Control Flow"} for i in range(9)]  # 90%
    history = [{"concepts": seen, "mastered_concepts": mastered}]
    assert compute_difficulty_distribution(history) == (0, 5, 15)
```

- [ ] **Step 2: Run tests to confirm they fail**

```
pytest tests/test_history.py::test_compute_difficulty_targets_empty_history_all_easy_medium tests/test_history.py::test_compute_difficulty_distribution_no_history -v
```

Expected: FAIL (ImportError).

- [ ] **Step 3: Implement both functions in `history.py`**

Add after `build_mastered_concepts`:

```python
_EXAM_TOPICS = [
    "Variables & Data Types",
    "Data Structures",
    "Control Flow",
    "Pandas A",
    "Pandas B",
    "Matplotlib",
]


def compute_difficulty_targets(history: list[dict]) -> dict[str, str]:
    """Return a per-topic difficulty directive based on concept mastery ratios.

    Ratio thresholds: <40% → easy and medium, 40-70% → medium and hard, ≥70% → hard only.
    Topics with no history default to 'easy and medium'.
    """
    seen: dict[str, set[str]] = {t: set() for t in _EXAM_TOPICS}
    mastered: dict[str, set[str]] = {t: set() for t in _EXAM_TOPICS}

    for entry in history:
        for c in entry.get("concepts", []):
            if isinstance(c, dict):
                topic, slug = c.get("subject", ""), c.get("slug", "")
                if topic in seen and slug:
                    seen[topic].add(slug)
        for c in entry.get("mastered_concepts", []):
            if isinstance(c, dict):
                topic, slug = c.get("subject", ""), c.get("slug", "")
                if topic in mastered and slug:
                    mastered[topic].add(slug)

    targets: dict[str, str] = {}
    for topic in _EXAM_TOPICS:
        total = len(seen[topic])
        if total == 0:
            targets[topic] = "easy and medium"
        else:
            ratio = len(mastered[topic]) / total
            if ratio >= 0.70:
                targets[topic] = "hard only"
            elif ratio >= 0.40:
                targets[topic] = "medium and hard"
            else:
                targets[topic] = "easy and medium"
    return targets


def compute_difficulty_distribution(history: list[dict]) -> tuple[int, int, int]:
    """Return (easy, medium, hard) MCQ counts based on overall concept mastery.

    Uses concept-level mastery (not raw question fingerprints) to compute the ratio.
    Thresholds: <30% → (6,10,4), 30-60% → (4,9,7), 60-80% → (2,8,10), ≥80% → (0,5,15).
    """
    seen: set[str] = set()
    mastered: set[str] = set()

    for entry in history:
        for c in entry.get("concepts", []):
            if isinstance(c, dict):
                slug, subject = c.get("slug", ""), c.get("subject", "")
                if slug:
                    seen.add(f"{subject}:{slug}")
        for c in entry.get("mastered_concepts", []):
            if isinstance(c, dict):
                slug, subject = c.get("slug", ""), c.get("subject", "")
                if slug:
                    mastered.add(f"{subject}:{slug}")

    if not seen:
        return (6, 10, 4)

    ratio = len(mastered) / len(seen)
    if ratio >= 0.80:
        return (0, 5, 15)
    elif ratio >= 0.60:
        return (2, 8, 10)
    elif ratio >= 0.30:
        return (4, 9, 7)
    return (6, 10, 4)
```

- [ ] **Step 4: Run the full test suite**

```
pytest -v
```

Expected: all pass.

- [ ] **Step 5: Commit**

```bash
git add history.py tests/test_history.py
git commit -m "feat: add compute_difficulty_targets and compute_difficulty_distribution"
```

---

## Task 8: Update prompt schema and wire adaptive injection into `generate_exam`

**Files:**
- Modify: `generator.py` (`_GENERATION_PROMPT`, `generate_exam` import line, `generate_exam` body)
- Test: `tests/test_generator.py`

- [ ] **Step 1: Write the failing tests**

Add to `tests/test_generator.py`:

```python
def _make_exam_with_concepts():
    """Like _make_mock_exam but with concept fields on every question."""
    exam = _make_mock_exam()
    for i, q in enumerate(exam["mcq"]):
        q["concept"] = f"test-concept-mcq-{i}"
    for i, q in enumerate(exam["code"]):
        q["concept"] = f"test-concept-code-{i}"
    return exam


def test_generate_exam_injects_mastered_concepts_section():
    history = [{
        "questions": [], "mastered": [],
        "concepts": [{"slug": "list-append-vs-extend", "subject": "Data Structures"}],
        "mastered_concepts": [{"slug": "list-append-vs-extend", "subject": "Data Structures"}],
    }]
    captured = []
    client = MagicMock()
    response = MagicMock()
    response.content = [MagicMock(text=json.dumps(_make_exam_with_concepts()))]

    def capture(**kwargs):
        captured.append(kwargs["messages"][0]["content"])
        return response

    client.messages.create.side_effect = capture
    generate_exam("text", client, history)
    content = captured[0]
    assert "MASTERED CONCEPTS" in content
    assert "- list-append-vs-extend" in content


def test_generate_exam_injects_difficulty_targets_section():
    concepts = [{"slug": f"c{i}", "subject": "Data Structures"} for i in range(3)]
    history = [{"questions": [], "mastered": [], "concepts": concepts, "mastered_concepts": concepts}]
    captured = []
    client = MagicMock()
    response = MagicMock()
    response.content = [MagicMock(text=json.dumps(_make_exam_with_concepts()))]

    def capture(**kwargs):
        captured.append(kwargs["messages"][0]["content"])
        return response

    client.messages.create.side_effect = capture
    generate_exam("text", client, history)
    content = captured[0]
    assert "DIFFICULTY TARGETS" in content
    assert "Data Structures: hard only" in content


def test_generate_exam_injects_difficulty_distribution_section():
    seen = [{"slug": f"c{i}", "subject": "Pandas A"} for i in range(10)]
    mastered = [{"slug": f"c{i}", "subject": "Pandas A"} for i in range(9)]  # 90% → (0,5,15)
    history = [{"questions": [], "mastered": [], "concepts": seen, "mastered_concepts": mastered}]
    captured = []
    client = MagicMock()
    response = MagicMock()
    response.content = [MagicMock(text=json.dumps(_make_exam_with_concepts()))]

    def capture(**kwargs):
        captured.append(kwargs["messages"][0]["content"])
        return response

    client.messages.create.side_effect = capture
    generate_exam("text", client, history)
    content = captured[0]
    assert "DIFFICULTY DISTRIBUTION" in content
    assert "Easy: 0" in content
    assert "Hard: 15" in content
```

- [ ] **Step 2: Run tests to confirm they fail**

```
pytest tests/test_generator.py::test_generate_exam_injects_mastered_concepts_section tests/test_generator.py::test_generate_exam_injects_difficulty_targets_section tests/test_generator.py::test_generate_exam_injects_difficulty_distribution_section -v
```

Expected: all FAIL.

- [ ] **Step 3: Update the import in `generator.py`**

Replace:

```python
from history import build_exclusion_list
```

With:

```python
from history import (
    build_exclusion_list,
    build_mastered_concepts,
    compute_difficulty_targets,
    compute_difficulty_distribution,
)
```

- [ ] **Step 4: Update `_GENERATION_PROMPT` — add `concept` field to both schemas**

Find the JSON schema block near the bottom of `_GENERATION_PROMPT` (around line 181). Replace the MCQ entry:

```python
  "mcq": [
    {
      "subject": "<subject name>",
      "concept": "<hyphenated-slug naming the single specific concept tested, e.g. list-append-vs-extend>",
      "question": "<question text>",
      "code_snippet": "<Python code to display using \\n for newlines, or empty string>",
      "options": {"A": "...", "B": "...", "C": "...", "D": "..."},
      "correct": "<A|B|C|D>"
    }
  ],
  "code": [
    {
      "subject": "<subject name>",
      "concept": "<hyphenated-slug naming the single specific concept tested, e.g. dataframe-groupby-mean>",
      "prompt": "<one clear task sentence referencing the exact variables/columns in setup_code>",
      "setup_code": "<imports + DataFrame/data definition, or empty string for non-Pandas/Matplotlib>",
      "expected_output": "<exact string the code should print, without trailing newline>",
      "solution_code": "<working Python code that uses setup_code variables and prints expected_output>"
    }
  ]
```

Also find the VARIETY RULES block (around line 173) and replace the difficulty line:

```
VARIETY RULES:
- Each question tests a DIFFERENT specific concept, function, or scenario
- Do NOT generate two questions testing the same method or operator
- Difficulty distribution and per-topic targets are injected at runtime in the sections below.
```

- [ ] **Step 5: Replace `generate_exam` with the adaptive injection version**

Replace the entire `generate_exam` function in `generator.py`:

```python
def generate_exam(
    notebook_text: str,
    client: anthropic.Anthropic,
    history: list[dict] | None = None,
) -> dict:
    """Call Claude to generate a 26-question exam from notebook content.

    Retries once on malformed JSON. Raises ValueError after two failures.
    """
    history_section = ""
    if history:
        exclusions = build_exclusion_list(history)
        if exclusions:
            exclusion_lines = "\n".join(f"- {q}" for q in exclusions)
            history_section += (
                "\nMASTERED QUESTIONS — do not repeat these or very close variants:\n"
                f"{exclusion_lines}\n"
            )

        mastered_concepts = build_mastered_concepts(history)
        if mastered_concepts:
            concept_lines = "\n".join(f"- {c}" for c in mastered_concepts)
            history_section += (
                "\nMASTERED CONCEPTS — do not generate questions for any of these:\n"
                f"{concept_lines}\n"
            )

        targets = compute_difficulty_targets(history)
        target_lines = "\n".join(f"- {topic}: {level}" for topic, level in targets.items())
        history_section += (
            "\nDIFFICULTY TARGETS — use the specified level for each topic:\n"
            f"{target_lines}\n"
        )

        easy, medium, hard = compute_difficulty_distribution(history)
        history_section += (
            f"\nDIFFICULTY DISTRIBUTION — for this session's 20 MCQs:\n"
            f"- Easy: {easy}, Medium: {medium}, Hard: {hard}\n"
        )

    for _ in range(2):
        response = client.messages.create(
            model="claude-sonnet-4-5",
            max_tokens=8000,
            messages=[{
                "role": "user",
                "content": _GENERATION_PROMPT + history_section + "\nCourse material:\n" + notebook_text,
            }],
        )
        text = response.content[0].text.strip()
        if text.startswith("```"):
            lines_list = text.split("\n")
            text = "\n".join(lines_list[1:-1])
        try:
            exam = json.loads(text)
            if len(exam.get("mcq", [])) == 20 and len(exam.get("code", [])) == 6:
                if not _validate_mcq_structure(exam["mcq"]):
                    continue
                _fix_mcq_code_answers(exam["mcq"])
                _fix_code_expected_outputs(exam["code"])
                return exam
        except json.JSONDecodeError:
            pass
    raise ValueError("Claude returned invalid exam JSON after 2 attempts")
```

- [ ] **Step 6: Run the full test suite**

```
pytest -v
```

Expected: all pass.

- [ ] **Step 7: Commit**

```bash
git add generator.py tests/test_generator.py
git commit -m "feat: inject mastered concepts and adaptive difficulty into generation prompt"
```
