import json
import subprocess
import sys

import anthropic


def run_code(code: str, timeout: int = 10) -> tuple[str, bool]:
    """Execute code in an isolated subprocess. Returns (output, success).

    output is stdout on success, stderr/traceback on failure, or a timeout message.
    """
    process = None
    try:
        process = subprocess.Popen(
            [sys.executable, "-c", code],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        stdout, stderr = process.communicate(timeout=timeout)
        if process.returncode == 0:
            return stdout.strip(), True
        return (stdout + stderr).strip(), False
    except subprocess.TimeoutExpired:
        if process:
            process.kill()
            process.wait()
        return f"TimeoutError: code exceeded {timeout}s limit", False


_EVAL_PROMPT = """You are a Python exam grader. Evaluate the following exam answers.

SCORING:
- 20 MCQ questions × 2 points each = 40 points total. Correct = 2, wrong = 0.
- 6 code questions × 0-10 points each = 60 points total. Award based on whether output matches and code quality.
- Overall score = MCQ points + code points (max 100).

MCQ ANSWERS:
{mcq_section}

CODE ANSWERS:
{code_section}

Return ONLY valid JSON — no markdown, no extra text:
{{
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
    # Execute all code answers in subprocesses first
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
        setup = q.get("setup_code", "")
        setup_line = f"  Setup code:\n{setup}\n" if setup else ""
        code_lines.append(
            f"Code Q{i + 1} [{q['subject']}]: {q['prompt']}\n"
            + setup_line
            + f"  Expected output: {q['expected_output']}\n"
            f"  User code:\n{user_code}\n"
            f"  Actual output: {exec_result['actual_output']}"
        )

    prompt = _EVAL_PROMPT.format(
        mcq_section="\n\n".join(mcq_lines),
        code_section="\n\n".join(code_lines),
    )
    response = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=4000,
        messages=[{"role": "user", "content": prompt}],
    )
    text = response.content[0].text.strip()
    if text.startswith("```"):
        lines = text.split("\n")
        text = "\n".join(lines[1:-1])
    # Find first '{' to skip any leading prose Claude may have prepended
    start = text.find("{")
    if start == -1:
        preview = text[:200].replace("\n", " ")
        raise ValueError(
            f"Claude returned no JSON object in grading response. Response preview: {preview!r}"
        )
    try:
        # raw_decode tolerates trailing text after the JSON object; json.loads would raise
        results, _ = json.JSONDecoder().raw_decode(text, start)
    except json.JSONDecodeError as e:
        raise ValueError(f"Claude returned invalid grading JSON: {e}") from e
    mcq_points = sum(2 for r in results["mcq_results"] if r.get("correct"))
    code_points = sum(r.get("score", 0) for r in results["code_results"])
    results["score"] = mcq_points + code_points
    return results
