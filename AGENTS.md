# Codex instructions

Keep changes small and easy to review. Add further conventions only as the project needs them.

## Tests

- After any source-code change, run the relevant tests before reporting the work as complete.
- If tests cannot run, report the exact blocker and do not claim the code change is verified.
- Documentation-only changes do not require running tests.

## Secrets

- Never read, print, search, parse, or otherwise inspect `.env` or secret-bearing environment files.
- Never copy secret values into prompts, command arguments, logs, or generated files. Use `.env.example` for configuration names and placeholder values.
- When the user authorizes an application integration, the application may load its configured secret and send it only as the intended authentication credential to that provider; do not expose or log it.
- It is allowed to create `.env` by copying `.env.example`; do not open the resulting file.

## Code size

- Keep every source code file at or below 200 physical lines, including blank lines and comments.
- Keep every function, method, and React component at or below 50 physical lines. Count from its declaration through its closing line, including decorators, docstrings, comments, and blank lines.
- Split code into focused modules or small helper functions when needed. Do not compress formatting just to meet a line limit.
- When modifying existing code, bring any over-limit file or function you touch within these limits. Avoid unrelated repository-wide refactors.
