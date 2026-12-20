# Advanced Automation Utilities

This is a native Windows automation library for Python 3.15 or higher, published on PyPI. The code itself is the product: users call the public API directly and read its docstrings in their IDE.

## Project structure

Each controller, such as `Mouse` or `Power`, has its own files in these places:

- `advanced_automation_utilities/{controller}/`: the controller's folder.
    - `{controller}.py`: the public facade, with one typed and documented method or property per operation.
    - `_{controller}_action.py`: the abstract base class of the controller's actions.
    - `_{action}.py`: one file per action, with a private class that validates its arguments and implements `execute()`.
- `advanced_automation_utilities/backend/windows/{controller}/`: the code that calls Windows for that controller.
- `tests/{controller}/`: `test_{controller}.py` tests the controller and its features, and `test_{controller}_windows_backend.py` tests its backend.
- `examples/{controller}_examples.py`: runnable examples that cover all of its actions.
- `wiki/{Controller}.md`: its Wiki page.

Put everything that is specific to an operating system in `advanced_automation_utilities/backend/`, inside the folder of that system. Windows is the only supported system for now. Backend code for a single controller goes in that controller's folder. Backend code that several controllers share goes directly in `backend/windows/`, such as the input structures in `_windows_input.py`.

Code that several actions of one controller share goes in its own private file in the controller's folder, such as `mouse/_run_until.py`. Each action keeps its whole implementation in its own file.

To add a controller or an action, use the `add-controller-or-action` skill.

## Project conventions

- Separate the thousands of integer literals with underscores: `1_000`.
- In public annotations, use `Optional` and `Union` from `typing` instead of `|`.
- In backend modules, call `_ensure_windows()` right after importing it and before the external imports. In examples, keep the `sys.path` setup above the project imports. Both are intentional exceptions to the import rules.

## Scripts

Use these scripts instead of doing their work by hand. Run them from the repository root. When you change or add functionality that a script covers, update the script too.

- **`python scripts/run_tests.py --changed-files <paths>`** runs only the tests related to the files you pass, so pass the files you changed. Without `--changed-files`, it runs the whole suite. `--hypothesis-profile` accepts `development` (the default), `pre_commit` and `post_commit`.
- **`python scripts/synchronize_documentation.py`** updates the docstrings, Wiki, README and other documents from the code and `pyproject.toml`. Run it after changing a public signature, a docstring, the README or the project metadata. Add `--check` to report differences without writing them.
- **`python scripts/run_coverage_analysis.py`** runs the whole suite with line and branch coverage.
- **`python scripts/delete_temporary_folders.py`** deletes temporary folders, such as `__pycache__` and `.pytest_cache`.
- **`python scripts/delete_trailing_whitespace_and_final_blank_lines.py <paths>`** deletes trailing whitespace, final blank lines and final newlines. Without paths, it cleans the whole project. It also stages every file it cleans with `git add`.
- **`python scripts/delete_commit_message.py`** deletes `commit_message.txt`, which Git ignores. The pre-commit hook runs it on every commit, so do not run it yourself.

## Documentation

- `wiki/Home.md` and `wiki/_Footer.md` are generated from `README.md`. Edit the README and run the synchronization script.
- The entries for methods, properties, types and presets in the Wiki are generated from the docstrings. Edit the docstring and run the synchronization script.
- `wiki/Exceptions.md` is not generated. Update it by hand when `exceptions.py` changes.

## Commits

Before every commit I ask for a `commit_message.txt`. Use the `write-commit-message` skill to create it.