import json
from pathlib import Path
import anthropic
from evaluator import run_code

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

        output, success = run_code(solution)
        if not success:
            continue

        if q.get("expected_output", "") != output:
            q["expected_output"] = output


def generate_exam(notebook_text: str, client: anthropic.Anthropic) -> dict:
    """Call Claude to generate a 26-question exam from notebook content.

    Retries once on malformed JSON. Raises ValueError after two failures.
    """
    for _ in range(2):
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
                _fix_mcq_code_answers(exam["mcq"])
                _fix_code_expected_outputs(exam["code"])
                return exam
        except json.JSONDecodeError:
            pass
    raise ValueError("Claude returned invalid exam JSON after 2 attempts")
