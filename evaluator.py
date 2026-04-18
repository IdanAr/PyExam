import subprocess
import sys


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
