---
name: add-controller-or-action
description: "Steps to add, rename or remove a controller or an action in Advanced Automation Utilities, covering its backend, facade, tests, examples, Wiki page and script registration. Use it when creating a new controller, adding a method or property to an existing one, or renaming or removing either."
---

# Add a controller or an action

Use an existing controller as a reference. `Power` is the simplest one. `Mouse` shows physics, long-running actions and properties.

## Add an action

1. **Backend:** put the code that calls Windows in `advanced_automation_utilities/backend/windows/{controller}/`. Start each new module that uses Windows APIs with the platform check:

    ```python
    from .._windows_backend_utilities import _ensure_windows

    _ensure_windows()

    import ctypes
    ```

2. **Action:** create `advanced_automation_utilities/{controller}/_{action}.py`, with a private class that extends `_{Controller}Action`. Validate the arguments in `__init__` with the helpers in `_utilities.py`, such as `_validate_key()` for keys, and call the backend in `execute()`. If the action can take a long time, accept a `stop_event` argument and check `_should_stop(stop_event)` from `task.py` before each step, like `mouse/_scroll.py` does. Measure elapsed time with `_get_active_time()`, which excludes the time a scheduled task spends paused.

3. **Facade:** add the typed and documented method or property to `{controller}.py`, in a logical position among the others. In classes that extend `Controller`, return `self._execute_action(...)` for actions that can be chained, and `self._execute_query(...)` for those that return a value. `Screen`, `Timing` and `Scheduler` do not extend `Controller`, so follow what their other methods do.

4. **Tests:** test the action in `tests/{controller}/test_{controller}.py` and the backend code in `tests/{controller}/test_{controller}_windows_backend.py`. If you added a backend module with the platform check, add it to the list in `test_windows_backend_platform_guard_rejects_non_windows` in `tests/test_windows_backend.py`.

5. **Example:** cover the action in `examples/{controller}_examples.py`, either in its own example or in one that uses it naturally.

6. **Public names:** if you added a public type, exception, preset or function, export it, add it to the `Import` section of `README.md`, and register it in the constants at the top of `scripts/synchronize_documentation.py`. Exceptions are not registered there: document them by hand in `wiki/Exceptions.md`.

7. **Validate:** follow the last section of this skill.

## Add a controller

Follow the steps above for each of its actions, and also do the following:

1. Create `advanced_automation_utilities/{controller}/` with `__init__.py`, `{controller}.py` and `_{controller}_action.py`.

2. Export the class in `advanced_automation_utilities/__init__.py`, both in the imports and in `__all__`.

3. Add the controller to `README.md`, in the `Import` and `Features` sections. The synchronization script copies both to `wiki/Home.md`.

4. Add a keyword for it to `pyproject.toml`, in alphabetical order.

5. Register it in `scripts/synchronize_documentation.py`: `CLASS_SOURCE_TO_WIKI`, `PRIMARY_CLASS_SOURCE_BY_WIKI` and `SOURCE_FILES`.

6. Register it in `scripts/run_tests.py`: `TEST_FILES_BY_MODULE`, `COMMON_MODULE_TEST_MODULES`, `CONTROLLER_TEST_MODULES` and the two path patterns in `_select_tests()`, one for the controller and one for its backend. If other controllers depend on the new code, also add their tests in the `match` statement below each pattern.

7. Create `wiki/{Controller}.md` with only the header and the heading of the first method. The synchronization script skips pages that do not exist, but it completes this one from the docstrings:

    ```markdown
    **[Home](Home)** ➔ **[Power](Power)**

    <div align = "center">

    # **Power**

    **Description**

    </div>

    ---

    ### **`Power().lock_screen()`**
    ```

## Rename or remove

Search the whole repository for the old name, including `README.md`, `wiki/`, `examples/`, `tests/` and `scripts/`, and update every use.

- **After renaming a method:** leave the old name in the title of its docstring and run the synchronization script. The script uses that title to find the Wiki section, and then updates both.
- **After removing a method:** delete its Wiki section by hand, because the script does not delete it.

## Validate

```powershell
python scripts/synchronize_documentation.py
python scripts/run_tests.py --changed-files <paths of the files you changed>
```

Review the Wiki changes that the first script made. Tell the user which parts you could not test, such as the examples, which act on the real computer.