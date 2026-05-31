# Question History Design

**Goal:** Prevent repetitive exam questions across sessions by maintaining a rolling history of the last 10 exams and injecting previously-used questions into the generation prompt as exclusions.

**Architecture:** A new `history.py` module manages a JSON file on disk. `generator.py` receives the history as an optional parameter and appends an exclusion section to the prompt. The notebook loads history at startup and saves after each successful generation.

**Tech Stack:** Python stdlib (`json`, `random`, `datetime`, `pathlib`), existing `generator.py` and `exam.ipynb`.

---

## Data Storage — `question_history.json`

Stored in the project root alongside `generator.py`. A JSON array of up to 10 exam entries, oldest first:

```json
[
  {
    "generated_at": "2026-04-18T14:32:05",
    "questions": [
      "What does the 'immutable' property of tuples mean?",
      "What does the following code output?",
      "6",
      "..."
    ]
  }
]
```

**What goes into `questions`:**
- MCQ: the `question` field text
- Code: the `expected_output` string (the prompt sentence is always identical, so the expected output is the unique identifier)

**Rolling window:** The list is capped at 10 entries. When an 11th exam is saved, the oldest entry is dropped.

---

## New Module — `history.py`

Three functions with no side effects outside their stated purpose:

### `load_history(path: Path = HISTORY_PATH) -> list[dict]`
Reads `question_history.json`. Returns `[]` if the file does not exist or cannot be parsed.

### `save_exam_to_history(exam: dict, path: Path = HISTORY_PATH) -> None`
Extracts question texts from `exam["mcq"]` (the `question` field) and `exam["code"]` (the `expected_output` field). Loads existing history, appends the new entry with a current timestamp, trims to the last 10, writes back to disk atomically (write to temp file, rename).

### `build_exclusion_list(history: list[dict], shuffle_factor: float = 0.2) -> list[str]`
Flattens all `questions` arrays from all history entries into one list. Randomly drops `shuffle_factor` (20%) of the entries so those questions become eligible again — this produces the requested "shuffle and regenerate" effect. Returns the remaining list.

---

## Changes to `generator.py`

`generate_exam` signature becomes:

```python
def generate_exam(notebook_text: str, client: anthropic.Anthropic, history: list[dict] | None = None) -> dict:
```

When `history` is provided and non-empty, `build_exclusion_list(history)` is called. If the exclusion list is non-empty, the following section is prepended to the prompt (before the course material):

```
RECENTLY USED QUESTIONS — do not repeat these or very close variants.
You MAY revisit the same topics from a different angle:
- <question text>
- <question text>
...

```

The `history` parameter defaults to `None`, so existing tests and calls without history continue to work unchanged.

---

## Changes to `exam.ipynb`

**Cell 1** — add imports and load history at startup:
```python
from history import load_history, save_exam_to_history, build_exclusion_list
_history = load_history()
```

**Cell 6** (`_on_generate`) — pass history to generation and save on success:
```python
exam = generate_exam(_notebook_text, _client, _history)
# ... (after successful generation, before _start_timer())
save_exam_to_history(exam)
_history[:] = load_history()  # reload from disk so in-memory list stays in sync
```

---

## Testing — `tests/test_history.py`

- `test_load_history_missing_file` — returns `[]` when file does not exist
- `test_save_creates_file` — saving to a non-existent path creates the file
- `test_save_trims_to_ten` — saving an 11th exam drops the oldest
- `test_save_extracts_question_texts` — MCQ `question` and code `expected_output` are stored
- `test_build_exclusion_list_empty` — returns `[]` for empty history
- `test_build_exclusion_list_shuffle` — with `shuffle_factor=0`, returns all questions; with `shuffle_factor=1.0`, returns `[]`
- `test_generate_exam_with_history` — mocks the client, verifies exclusion section appears in the prompt

---

## Verification

1. Run `pytest tests/` — all tests pass including new `test_history.py`
2. Restart Voila and generate 2 exams — questions differ noticeably between them
3. Inspect `question_history.json` — two entries present with correct timestamps
4. Restart Voila again — history persists (file still has 2 entries)
5. Generate 11 exams total — file has exactly 10 entries (oldest dropped)
