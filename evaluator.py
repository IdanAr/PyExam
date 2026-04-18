import subprocess
import sys


def run_code(code: str, timeout: int = 10) -> tuple[str, bool]:
    """Execute code in an isolated subprocess. Returns (output, success).

    output is stdout on success, stderr/traceback on failure, or a timeout message.
    """
    try:
        result = subprocess.run(
            [sys.executable, "-c", code],
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        if result.returncode == 0:
            return result.stdout.strip(), True
        return result.stderr.strip(), False
    except subprocess.TimeoutExpired:
        return f"TimeoutError: code exceeded {timeout}s limit", False
