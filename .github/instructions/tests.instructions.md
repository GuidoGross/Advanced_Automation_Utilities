---
name: "Tests"
description: "Where tests go in Advanced Automation Utilities and how to keep them isolated from the real computer."
applyTo: "tests/**/*.py"
---

# Tests

- Give each controller its own folder in `tests/`. Test the controller and its features in `test_{controller}.py`, and its backend in `test_{controller}_windows_backend.py`.
- Put tests of shared backend code in `tests/test_windows_backend.py`, and tests of shared utilities in `tests/test_utilities.py`.
- Never let a test act on the real computer. Replace backend functions and Windows APIs with `monkeypatch` or with the existing fixtures, such as `fake_windows_apis` in `tests/conftest.py` or `fake_mouse` in `tests/mouse/test_mouse.py`. An action such as `Power().shutdown()` would otherwise really run.
- Simulate waits instead of waiting in real time, unless the test is about the timing itself.
- When you add a test file, register it in `TEST_FILES_BY_MODULE` in `scripts/run_tests.py`. Otherwise, the script does not select it when related code changes.