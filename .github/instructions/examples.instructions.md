---
name: "Examples"
description: "How to write the runnable examples of each Advanced Automation Utilities controller."
applyTo: "examples/**/*.py"
---

# Examples

- Give each controller its own file, `{controller}_examples.py`, and cover all of its actions in it.
- An action does not need its own example. Combine several actions in one example when the result is not forced or unnatural. For example, `mouse_examples.py` has no `move()` example, because the click examples already move the pointer.
- Follow the structure of the existing files: the `sys.path` setup, a `main()` function that shows the menu and runs the selected option, and one `test_{name}()` function per option.
- Run an example through `start_stop_script()` from `examples_utilities.py` when the user needs time to prepare before it starts, as in the mouse examples.
- When you add an example, add its option to the menu and to the `match` statement in `main()`.