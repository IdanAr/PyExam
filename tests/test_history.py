import json
import pytest
from pathlib import Path
from history import (
    load_history, save_exam_to_history, build_exclusion_list,
    save_correct_answers, normalize_concept,
)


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


def test_load_history_missing_file(tmp_path):
    result = load_history(tmp_path / "nonexistent.json")
    assert result == []


def test_load_history_corrupt_file(tmp_path):
    p = tmp_path / "history.json"
    p.write_text("not valid json")
    assert load_history(p) == []


def test_save_creates_file(tmp_path):
    p = tmp_path / "history.json"
    save_exam_to_history(_make_exam(), p)
    assert p.exists()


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


def test_save_stores_timestamp(tmp_path):
    from datetime import datetime
    p = tmp_path / "history.json"
    save_exam_to_history(_make_exam(), p)
    history = load_history(p)
    assert "generated_at" in history[0]
    # Must be parseable as ISO datetime
    dt = datetime.fromisoformat(history[0]["generated_at"])
    assert dt.year >= 2024


def test_save_trims_to_ten(tmp_path):
    p = tmp_path / "history.json"
    for _ in range(11):
        save_exam_to_history(_make_exam(), p)
    history = load_history(p)
    assert len(history) == 10


def test_save_drops_oldest(tmp_path):
    p = tmp_path / "history.json"
    first_exam = _make_exam(mcq_questions=["UNIQUE FIRST QUESTION"])
    save_exam_to_history(first_exam, p)
    for _ in range(10):
        save_exam_to_history(_make_exam(), p)
    history = load_history(p)
    assert len(history) == 10
    all_questions = [q for e in history for q in e["questions"]]
    assert "UNIQUE FIRST QUESTION" not in all_questions


def test_build_exclusion_list_empty_history():
    assert build_exclusion_list([]) == []


def test_build_exclusion_list_no_shuffle():
    history = [{"questions": ["q1", "q2", "q3"], "mastered": ["q1", "q2", "q3"]}]
    result = build_exclusion_list(history, shuffle_factor=0.0)
    assert sorted(result) == ["q1", "q2", "q3"]


def test_build_exclusion_list_full_shuffle():
    history = [{"questions": ["q1", "q2", "q3"], "mastered": ["q1", "q2", "q3"]}]
    result = build_exclusion_list(history, shuffle_factor=1.0)
    assert result == []


def test_build_exclusion_list_partial_shuffle():
    mastered = [f"q{i}" for i in range(100)]
    history = [{"questions": mastered, "mastered": mastered}]
    result = build_exclusion_list(history, shuffle_factor=0.2)
    assert len(result) == 80  # round(100 * 0.8)


def test_build_exclusion_list_flattens_multiple_exams():
    history = [
        {"questions": ["q1", "q2"], "mastered": ["q1", "q2"]},
        {"questions": ["q3", "q4"], "mastered": ["q3", "q4"]},
    ]
    result = build_exclusion_list(history, shuffle_factor=0.0)
    assert sorted(result) == ["q1", "q2", "q3", "q4"]


def test_save_exam_stores_code_snippet_with_question(tmp_path):
    p = tmp_path / "history.json"
    exam = {
        "mcq": [
            {
                "subject": "Test",
                "question": "What does the following code output?",
                "code_snippet": "x = [1, 2, 3]\nprint(x[1])",
                "options": {"A": "1", "B": "2", "C": "3", "D": "Error"},
                "correct": "B",
            }
        ],
        "code": [],
    }
    save_exam_to_history(exam, p)
    history = load_history(p)
    expected = "What does the following code output?\nx = [1, 2, 3]\nprint(x[1])"
    assert expected in history[0]["questions"]


def test_save_exam_theory_question_no_snippet(tmp_path):
    p = tmp_path / "history.json"
    exam = {
        "mcq": [
            {
                "subject": "Test",
                "question": "What is the difference between a list and a tuple?",
                "code_snippet": "",
                "options": {"A": "a", "B": "b", "C": "c", "D": "d"},
                "correct": "A",
            }
        ],
        "code": [],
    }
    save_exam_to_history(exam, p)
    history = load_history(p)
    stored = history[0]["questions"]
    assert "What is the difference between a list and a tuple?" in stored
    stored_q = next(q for q in stored if "difference" in q)
    assert "\n" not in stored_q


def test_save_exam_entry_has_mastered_field(tmp_path):
    p = tmp_path / "history.json"
    save_exam_to_history(_make_exam(), p)
    history = load_history(p)
    assert "mastered" in history[0]
    assert history[0]["mastered"] == []


# ---------------------------------------------------------------------------
# Helpers for save_correct_answers tests
# ---------------------------------------------------------------------------

def _make_mcq_result(correct: bool) -> dict:
    return {"correct": correct, "chosen": "A", "explanation": ""}


def _make_code_result(score: int) -> dict:
    return {"score": score, "feedback": ""}


# ---------------------------------------------------------------------------
# save_correct_answers tests
# ---------------------------------------------------------------------------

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


def test_save_correct_answers_excludes_wrong_answers(tmp_path):
    p = tmp_path / "history.json"
    exam = _make_exam(
        mcq_questions=["What is a tuple?"],
        code_outputs=["42"],
        code_snippets=[""],
    )
    save_exam_to_history(exam, p)
    save_correct_answers(exam, [_make_mcq_result(False)], [_make_code_result(5)], p)
    history = load_history(p)
    assert history[-1]["mastered"] == []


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


def test_save_correct_answers_updates_last_entry(tmp_path):
    p = tmp_path / "history.json"
    exam1 = _make_exam(mcq_questions=["Q1"], code_snippets=[""])
    exam2 = _make_exam(mcq_questions=["Q2"], code_snippets=[""])
    save_exam_to_history(exam1, p)
    save_exam_to_history(exam2, p)
    save_correct_answers(exam2, [_make_mcq_result(True)], [], p)
    history = load_history(p)
    assert "Q2" in history[-1]["mastered"]
    assert history[-2]["mastered"] == []


def test_save_correct_answers_empty_history(tmp_path):
    p = tmp_path / "history.json"
    exam = _make_exam()
    save_correct_answers(exam, [_make_mcq_result(True)], [], p)
    # no file created, no error
    assert not p.exists()


# ---------------------------------------------------------------------------
# build_exclusion_list — new semantics (mastered-only)
# ---------------------------------------------------------------------------

def test_build_exclusion_list_full_shuffle_returns_empty():
    history = [{"questions": ["q1", "q2"], "mastered": ["q1", "q2"]}]
    result = build_exclusion_list(history, shuffle_factor=1.0)
    assert result == []


def test_build_exclusion_list_no_duplicates():
    history = [{"questions": ["shared", "m2"], "mastered": ["shared", "m2"]}]
    result = build_exclusion_list(history, shuffle_factor=0.0)
    assert result.count("shared") == 1
    assert "m2" in result


def test_build_exclusion_list_mastered_in_result_with_zero_shuffle():
    history = [{"questions": ["always_here"], "mastered": ["always_here"]}]
    result = build_exclusion_list(history, shuffle_factor=0.0)
    assert "always_here" in result


def test_load_history_rejects_non_dict_items(tmp_path):
    """A JSON file containing non-dict items is treated as corrupt and returns []."""
    import json
    p = tmp_path / "bad.json"
    p.write_text(json.dumps([1, 2, 3]))
    assert load_history(p) == []


def test_load_history_rejects_non_list_root(tmp_path):
    """A JSON file whose root is not a list is treated as corrupt and returns []."""
    import json
    p = tmp_path / "bad.json"
    p.write_text(json.dumps({"key": "value"}))
    assert load_history(p) == []


def test_build_exclusion_list_deduplicates_mastered():
    """The same mastered fingerprint in multiple entries is included only once."""
    history = [
        {"questions": ["shared_q", "unique_q1"], "mastered": ["shared_q", "unique_q1"]},
        {"questions": ["shared_q", "unique_q2"], "mastered": ["shared_q", "unique_q2"]},
    ]
    result = build_exclusion_list(history, shuffle_factor=0.0)
    assert result.count("shared_q") == 1
    assert "unique_q1" in result
    assert "unique_q2" in result


# ---------------------------------------------------------------------------
# New fingerprint and exclusion list behaviour tests
# ---------------------------------------------------------------------------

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


# ---------------------------------------------------------------------------
# normalize_concept tests
# ---------------------------------------------------------------------------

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
