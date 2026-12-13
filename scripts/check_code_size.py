"""Check the AGENTS.md size limits: source files <= 200 lines, Python functions <= 50 lines.

Frontend function length is checked by ESLint (max-lines-per-function).
Run from the repository root: python3 scripts/check_code_size.py
"""

import ast
import subprocess
import sys
from pathlib import Path

MAX_FILE_LINES = 200
MAX_FUNCTION_LINES = 50
SOURCE_PATTERNS = ["*.py", "*.ts", "*.tsx", "*.js", "*.mjs"]


def tracked_sources() -> list[Path]:
    result = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard", *SOURCE_PATTERNS],
        capture_output=True, text=True, check=True,
    )
    return [Path(name) for name in result.stdout.split() if Path(name).is_file()]


def function_problems(path: Path, source: str) -> list[str]:
    problems = []
    for node in ast.walk(ast.parse(source, filename=str(path))):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            start = min([node.lineno, *(decorator.lineno for decorator in node.decorator_list)])
            length = node.end_lineno - start + 1
            if length > MAX_FUNCTION_LINES:
                problems.append(f"{path}:{start}: function {node.name} has {length} lines (max {MAX_FUNCTION_LINES})")
    return problems


def main() -> int:
    problems = []
    for path in tracked_sources():
        source = path.read_text(encoding="utf-8")
        lines = len(source.splitlines())
        if lines > MAX_FILE_LINES:
            problems.append(f"{path}: {lines} lines (max {MAX_FILE_LINES})")
        if path.suffix == ".py":
            problems.extend(function_problems(path, source))
    print("\n".join(problems) or "All source files are within the size limits.")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
