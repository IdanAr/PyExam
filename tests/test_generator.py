import json
import pytest
from pathlib import Path
from unittest.mock import MagicMock, patch
from generator import load_notebooks, generate_exam, _fix_mcq_code_answers, _fix_code_expected_outputs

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


def _make_client(response_text):
    client = MagicMock()
    response = MagicMock()
    response.content = [MagicMock(text=response_text)]
    client.messages.create.return_value = response
    return client


def _make_exam_with_empty_correct():
    exam = _make_mock_exam()
    exam["mcq"][0]["correct"] = ""
    return exam


def _make_exam_with_empty_option():
    exam = _make_mock_exam()
    exam["mcq"][0]["options"]["A"] = ""
    return exam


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
        assert "setup_code" in q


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
    client = _make_client("bad json")
    with pytest.raises(ValueError):
        generate_exam("text", client)


def test_generate_exam_handles_markdown_wrapped_json():
    wrapped = "```json\n" + json.dumps(_make_mock_exam()) + "\n```"
    client = _make_client(wrapped)
    result = generate_exam("text", client)
    assert len(result["mcq"]) == 20


class TestFixMcqCodeAnswers:
    def test_correct_option_text_replaced_when_output_mismatches(self):
        """When the marked correct option text doesn't match actual output, replace its text."""
        q = {
            "subject": "Variables",
            "question": "What does this print?",
            "code_snippet": "x = 'Python'\ny = x[1:5:2]\nprint(y)",
            "options": {"A": "Pyth", "B": "yt", "C": "yto", "D": "Pto"},
            "correct": "A",
        }
        _fix_mcq_code_answers([q])
        assert q["options"] == {"A": "yh", "B": "yt", "C": "yto", "D": "Pto"}
        assert q["correct"] == "A"

    def test_correct_letter_updated_when_output_already_in_options(self):
        """When actual output already exists as a different option, only the correct letter changes."""
        q = {
            "subject": "Variables",
            "question": "What does this print?",
            "code_snippet": "x = 'Python'\ny = x[1:5:2]\nprint(y)",
            "options": {"A": "Pyth", "B": "yh", "C": "yto", "D": "Pto"},
            "correct": "A",
        }
        _fix_mcq_code_answers([q])
        assert q["correct"] == "B"
        assert q["options"] == {"A": "Pyth", "B": "yh", "C": "yto", "D": "Pto"}

    def test_no_change_when_already_correct(self):
        """Questions where the correct option already matches actual output are untouched."""
        q = {
            "subject": "Math",
            "question": "What does this print?",
            "code_snippet": "print(2 + 2)",
            "options": {"A": "2", "B": "4", "C": "22", "D": "None"},
            "correct": "B",
        }
        _fix_mcq_code_answers([q])
        assert q["correct"] == "B"
        assert q["options"]["B"] == "4"

    def test_skips_questions_without_code_snippet(self):
        """Theory questions (empty code_snippet) are not touched."""
        q = {
            "subject": "OOP",
            "question": "What is polymorphism?",
            "code_snippet": "",
            "options": {"A": "Many forms", "B": "One form", "C": "No form", "D": "Some forms"},
            "correct": "A",
        }
        _fix_mcq_code_answers([q])
        assert q["correct"] == "A"

    def test_skips_questions_without_options_key(self):
        """Questions missing the options dict are skipped gracefully."""
        q = {
            "subject": "X",
            "question": "What does this print?",
            "code_snippet": "print(1)",
            "correct": "A",
        }
        _fix_mcq_code_answers([q])  # must not raise KeyError
        assert "options" not in q

    def test_skips_on_code_execution_error(self):
        """If the snippet raises an exception, the question is left unchanged."""
        q = {
            "subject": "Errors",
            "question": "What does this print?",
            "code_snippet": "raise ValueError('oops')",
            "options": {"A": "oops", "B": "None", "C": "Error", "D": "ValueError"},
            "correct": "A",
        }
        _fix_mcq_code_answers([q])
        assert q["correct"] == "A"  # unchanged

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


class TestFixCodeExpectedOutputs:
    def test_expected_output_overwritten_when_solution_differs(self):
        """When solution_code prints something different from expected_output, fix it."""
        q = {
            "subject": "Strings",
            "prompt": "Write code that produces the following output:",
            "expected_output": "Hello World",
            "solution_code": "print('hello world')",
        }
        _fix_code_expected_outputs([q])
        assert q["expected_output"] == "hello world"

    def test_no_change_when_solution_matches_expected(self):
        """When solution_code output already matches expected_output, leave it alone."""
        q = {
            "subject": "Math",
            "prompt": "Write code that produces the following output:",
            "expected_output": "4",
            "solution_code": "print(2 + 2)",
        }
        _fix_code_expected_outputs([q])
        assert q["expected_output"] == "4"

    def test_skips_on_solution_code_error(self):
        """If solution_code raises an exception, expected_output is left unchanged."""
        q = {
            "subject": "Errors",
            "prompt": "Write code that produces the following output:",
            "expected_output": "42",
            "solution_code": "raise RuntimeError('bad')",
        }
        _fix_code_expected_outputs([q])
        assert q["expected_output"] == "42"

    def test_multiline_output_preserved(self):
        """Multiline outputs are stored correctly (run_code strips only outer whitespace)."""
        q = {
            "subject": "Loops",
            "prompt": "Write code that produces the following output:",
            "expected_output": "wrong",
            "solution_code": "for i in range(3):\n    print(i)",
        }
        _fix_code_expected_outputs([q])
        assert q["expected_output"] == "0\n1\n2"

    def test_skips_questions_without_solution_code(self):
        """Questions with empty solution_code are not touched."""
        q = {
            "subject": "X",
            "prompt": "Write code:",
            "expected_output": "42",
            "solution_code": "",
        }
        _fix_code_expected_outputs([q])
        assert q["expected_output"] == "42"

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


def test_generate_exam_calls_both_fixers():
    """generate_exam() calls both fixers on the generated exam."""
    fake_exam = {
        "mcq": [
            {
                "subject": "X", "question": "q", "code_snippet": "",
                "options": {"A": "1", "B": "2", "C": "3", "D": "4"}, "correct": "A",
            }
        ] * 20,
        "code": [
            {"subject": "X", "prompt": "p", "expected_output": "1", "solution_code": "print(1)"}
        ] * 6,
    }
    client = _make_client(json.dumps(fake_exam))

    with patch("generator._fix_mcq_code_answers") as mock_fix_mcq, \
         patch("generator._fix_code_expected_outputs") as mock_fix_code:
        result = generate_exam("notebook text", client)

    mock_fix_mcq.assert_called_once_with(fake_exam["mcq"])
    mock_fix_code.assert_called_once_with(fake_exam["code"])
    assert result == fake_exam


def test_generate_exam_empty_history_no_exclusions():
    client = _make_client(json.dumps(_make_mock_exam()))
    result = generate_exam("notebook text", client, history=[])
    assert len(result["mcq"]) == 20
    call_content = client.messages.create.call_args[1]["messages"][0]["content"]
    assert "RECENTLY USED QUESTIONS" not in call_content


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
    # Verify bullet format
    assert "- What does list.append return?" in content
    assert "- Hello World" in content
    # Verify exclusions appear before course material
    exclusion_pos = content.index("MASTERED QUESTIONS")
    course_pos = content.index("Course material:")
    assert exclusion_pos < course_pos


def test_generate_exam_no_history_unchanged():
    client = _make_client(json.dumps(_make_mock_exam()))
    result = generate_exam("notebook text", client)
    assert len(result["mcq"]) == 20
    assert len(result["code"]) == 6
    call_content = client.messages.create.call_args[1]["messages"][0]["content"]
    assert "RECENTLY USED QUESTIONS" not in call_content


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
