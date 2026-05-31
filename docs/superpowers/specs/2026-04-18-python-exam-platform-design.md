# Python Exam Platform — Design Spec
**Date:** 2026-04-18
**Status:** Approved

---

## Overview

A local, Jupyter-based Python exam platform rendered as a clean web app via Voila. The platform AI-generates timed exams from 16 subject notebooks, lets the user answer multiple-choice and code-writing questions, then evaluates all answers and returns a score with per-question guidance.

---

## Architecture

```
Python Exam Prep/
├── Subjects/              # Existing notebooks — read-only source material
├── exam.ipynb             # Voila entry point — UI only, no business logic
├── generator.py           # Reads notebooks, calls Claude, returns exam JSON
├── evaluator.py           # Runs user code, calls Claude, returns score + feedback
├── .env                   # ANTHROPIC_API_KEY (not committed)
└── requirements.txt       # anthropic, voila, ipywidgets, python-dotenv
```

**Launch command:** `voila exam.ipynb`
**Access:** `http://localhost:8866`

---

## Exam Structure

Each generated exam contains **26 questions** targeting approximately **1 hour 45 minutes**.

### Multiple Choice — 20 questions
- 4 options each (A / B / C / D), one correct answer
- Distributed proportionally across all subjects from the 16 source notebooks
- Claude generates questions from notebook content: code snippets, concepts, common mistakes
- JSON shape per question:
  ```json
  {
    "type": "mcq",
    "subject": "Pandas 1",
    "question": "...",
    "options": {"A": "...", "B": "...", "C": "...", "D": "..."},
    "correct": "B"
  }
  ```

### Code Writing — 6 questions
- Each shows an **expected output** in a read-only box
- User writes Python code in a multi-line text area to reproduce that output
- Covers a mix of subjects (Pandas, NumPy, Matplotlib, Functions, etc.)
- `solution_code` is stored in the exam JSON but **never shown to the user** — used at evaluation time to produce the canonical expected output
- JSON shape per question:
  ```json
  {
    "type": "code",
    "subject": "NumPy",
    "prompt": "Write code that produces the following output:",
    "expected_output": "...",
    "solution_code": "..."
  }
  ```

---

## UI Layout (Voila)

Single scrollable page with these sections, in order:

### Header Bar
- Title: "Python Exam"
- Countdown timer — turns red when under 10 minutes remaining
- "Generate New Exam" button — disabled once the exam has started

### Multiple Choice Section (Questions 1–20)
- Question text + 4 radio buttons (A / B / C / D)
- No feedback shown until after submission

### Code Section (Questions 21–26)
- Question prompt
- Expected output in a read-only, styled box
- Multi-line code text area for the user's answer

### Submit Button
- Fixed at the bottom of the page
- Becomes disabled on click and shows a "Grading…" spinner

### Results Panel (appears after submission)
- Overall score: `Score: 74 / 100`
- Per-question breakdown:
  - **MCQ:** ✓ Correct / ✗ Wrong — shows correct answer + brief explanation if wrong
  - **Code:** ✓ Output matched / ✗ Mismatch — shows expected vs actual output + Claude's explanation and fix guidance

---

## Claude API Integration

### Call 1 — Generation
- **Trigger:** "Generate New Exam" button click
- **Model:** `claude-opus-4-7`
- **Input:** Concatenated text of all 16 notebooks (markdown + code cells, stripped to essentials); cached at startup
- **Output:** JSON object with 20 MCQ questions + 6 code questions (schema above)
- **Retry:** On malformed JSON, retries once; on second failure shows error with "Try Again" button

### Call 2 — Evaluation
- **Trigger:** "Submit" button click (after local code execution)
- **Model:** `claude-sonnet-4-6`
- **Input:** All 26 questions + user answers + code execution results (actual vs expected output per code question)
- **Output:** Per-question verdict + explanation + overall score 0–100
- **Scoring:**
  - MCQ: 2 points each × 20 questions = 40 points
  - Code: 0–10 per question × 6 questions = 60 points
  - Total: 100 points (no normalisation needed)

---

## Code Execution

- User code runs in an isolated `subprocess` with a **10-second timeout**
- Stdout is captured and compared to `expected_output`
- If the process times out or raises an exception, the error/traceback is passed to Claude as the "actual output" for that question
- No file system or network sandboxing required (personal local use)

---

## Error Handling

| Scenario | Behaviour |
|---|---|
| Claude returns malformed JSON | Retry once; show "Try Again" on second failure |
| User code times out (>10s) | Captured as timeout error, passed to evaluator |
| User code raises exception | Traceback captured, passed to evaluator |
| Unanswered MCQ | Counted as wrong |
| Empty code answer | Score 0; Claude notes "no answer provided" |
| Timer reaches 0:00 | Auto-submits current state |

---

## Dependencies

```
anthropic
voila
ipywidgets
python-dotenv
```

API key stored in `.env` as `ANTHROPIC_API_KEY=sk-...`

---

## Out of Scope

- User accounts or persistence of past exam results
- Selecting specific subjects (all subjects always included)
- Hosting or deployment beyond local machine
- Plot/image comparison for Matplotlib questions (output compared as text description)
