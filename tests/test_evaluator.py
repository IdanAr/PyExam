import json
from unittest.mock import MagicMock
from evaluator import run_code, evaluate_exam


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


def _make_client_raw(text: str):
    client = MagicMock()
    response = MagicMock()
    response.content = [MagicMock(text=text)]
    client.messages.create.return_value = response
    return client


def test_evaluate_exam_returns_score():
    client = _make_client(_make_eval_response(score=75))
    result = evaluate_exam(_make_exam(), {i: "A" for i in range(20)}, {i: "print(5)" for i in range(6)}, client)
    # score is computed from individual results (20 correct MCQ × 2 + 6 code × 8), not from Claude's value
    assert result["score"] == 88


def test_evaluate_exam_score_computed_from_results():
    response = {
        "score": 999,  # Claude's value should be ignored
        "mcq_results": [{"correct": True, "correct_answer": "A", "explanation": ""}] * 18
                     + [{"correct": False, "correct_answer": "A", "explanation": "wrong"}] * 2,
        "code_results": [{"score": 10, "actual_output": "5", "explanation": ""}] * 5
                      + [{"score": 0, "actual_output": "bad", "explanation": "wrong"}] * 1,
    }
    client = _make_client(response)
    result = evaluate_exam(_make_exam(), {}, {}, client)
    assert result["score"] == 86  # 18×2 + 5×10 + 1×0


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


def test_evaluate_exam_handles_trailing_text_after_json():
    """Claude sometimes appends a note after the JSON — must not raise."""
    exam = _make_exam()
    payload = _make_eval_response()
    raw_json = json.dumps(payload)
    # Simulate Claude adding trailing commentary after valid JSON
    dirty_text = raw_json + "\n\nNote: all answers evaluated successfully."

    client = _make_client_raw(dirty_text)

    result = evaluate_exam(exam, {i: "A" for i in range(20)}, {i: "print(5)" for i in range(6)}, client)
    # score recomputed from results: 20 correct MCQ × 2 + 6 code × 8 = 88
    assert result["score"] == 88


def test_evaluate_exam_handles_json_after_leading_text():
    """Claude sometimes returns text before the JSON object."""
    exam = _make_exam()
    payload = _make_eval_response()
    raw_json = json.dumps(payload)
    dirty_text = "Here is the grading result:\n" + raw_json

    client = _make_client_raw(dirty_text)

    result = evaluate_exam(exam, {i: "A" for i in range(20)}, {i: "print(5)" for i in range(6)}, client)
    # score recomputed from results: 20 correct MCQ × 2 + 6 code × 8 = 88
    assert result["score"] == 88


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
