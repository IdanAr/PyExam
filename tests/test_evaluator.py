import pytest
from evaluator import run_code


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
