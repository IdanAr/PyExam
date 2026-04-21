import json
from pathlib import Path
import anthropic
from evaluator import run_code
from history import build_exclusion_list

SUBJECTS_DIR = Path(__file__).parent / "Subjects"


def load_notebooks(subjects_dir: Path = SUBJECTS_DIR) -> str:
    """Read all .ipynb files in subjects_dir and return concatenated text.

All cell types (markdown, code, raw) are included; empty cells are skipped.
Returns an empty string if subjects_dir does not exist or all files fail to parse.
"""
    if not subjects_dir.exists():
        return ""
    parts = []
    for nb_path in sorted(subjects_dir.glob("*.ipynb")):
        try:
            with open(nb_path, encoding="utf-8", errors="replace") as f:
                nb = json.load(f)
        except Exception:
            continue
        parts.append(f"=== {nb_path.stem} ===")
        for cell in nb.get("cells", []):
            src = "".join(cell.get("source", []))
            if src.strip():
                parts.append(src)
    return "\n\n".join(parts)


_GENERATION_PROMPT = """You are an expert Python instructor. Generate a Python exam from the course material below.

Requirements:
- Exactly 20 multiple choice questions, each with 4 options (A/B/C/D) and one correct answer
- Exactly 6 code writing questions
- Distribute questions proportionally across all subjects in the material
- Code questions: specify an expected output string; user must write code that prints it

MCQ QUESTION TYPE DISTRIBUTION — strictly follow this breakdown across the 20 questions:
- 6 code output / behavior questions: show a snippet, ask what it prints, returns, or evaluates to
- 7 theory and concept questions: definitions, purposes, properties, when to use X vs Y — NO code snippet
- 4 error and exception questions: which code raises an error, what error type, common pitfalls
- 3 best practice questions: which approach is preferred and why, trade-offs between two options

Theory question examples (no code snippet):
- "What does the 'immutable' property of tuples mean in Python?"
- "Which pandas method is used to select rows by label?"
- "What is the main difference between append() and extend() on a list?"
- "When should you use a generator instead of a list comprehension?"

VARIETY RULES:
- Each question must test a different specific concept, function, or scenario
- Do NOT generate two questions that both test the same method or operator
- Spread questions across all subjects in the material; do not over-represent one subject
- Vary difficulty: roughly 6 easy, 10 medium, 4 hard

For MCQ questions that involve reading or analyzing code (e.g. "What does this print?", "What is the output?", "What is the value of x?"):
- Put the code in the "code_snippet" field (use \\n for newlines)
- Keep "question" as a clean sentence like "What does the following code output?"
For purely conceptual MCQ questions (no code to read), omit "code_snippet" or set it to ""

Return ONLY valid JSON — no markdown fences, no extra text — in this exact structure:
{
  "mcq": [
    {
      "subject": "<subject name>",
      "question": "<question text>",
      "code_snippet": "<optional: Python code to display, use \\n for newlines, or empty string>",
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
}"""


def _fix_mcq_code_answers(mcq_list: list[dict]) -> None:
    """Execute each MCQ code snippet and reconcile the correct answer with actual output."""
    for q in mcq_list:
        snippet = q.get("code_snippet", "").strip()
        if not snippet:
            continue

        if not q.get("options"):
            continue

        output, success = run_code(snippet)
        if not success:
            continue

        actual = output
        correct_letter = q.get("correct", "A")

        if q["options"].get(correct_letter, "").strip() == actual:
            continue

        for letter, text in q["options"].items():
            if text.strip() == actual:
                q["correct"] = letter
                break
        else:
            q["options"][correct_letter] = actual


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


def generate_exam(
    notebook_text: str,
    client: anthropic.Anthropic,
    history: list[dict] | None = None,
) -> dict:
    """Call Claude to generate a 26-question exam from notebook content.

    Retries once on malformed JSON. Raises ValueError after two failures.
    """
    exclusion_section = ""
    if history:
        exclusions = build_exclusion_list(history)
        if exclusions:
            exclusion_lines = "\n".join(f"- {q}" for q in exclusions)
            exclusion_section = (
                "\nRECENTLY USED QUESTIONS — do not repeat these or very close variants.\n"
                "You MAY revisit the same topics from a different angle:\n"
                f"{exclusion_lines}\n"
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
            lines_list = text.split("\n")
            text = "\n".join(lines_list[1:-1])
        try:
            exam = json.loads(text)
            if len(exam.get("mcq", [])) == 20 and len(exam.get("code", [])) == 6:
                _fix_mcq_code_answers(exam["mcq"])
                _fix_code_expected_outputs(exam["code"])
                return exam
        except json.JSONDecodeError:
            pass
    raise ValueError("Claude returned invalid exam JSON after 2 attempts")
