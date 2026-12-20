---
name: "Public API docstrings"
description: "Docstring format for the public API of Advanced Automation Utilities, including the wording of argument clarifications."
applyTo: "advanced_automation_utilities/**/*.py"
---

# Public API docstrings

Every public entity has a docstring in the format below. Before you add or change one, compare it with the docstrings of similar entities and check that it follows the format, especially its argument clarifications. `scripts/synchronize_documentation.py` reads this format to generate the Wiki.

Private entities have no docstrings.

## Format

````python
def shutdown(self, delay: int = 0) -> Self:
    """
    **`Power().shutdown()`:** Turns off the computer.

    **Description:**

    Requests that the computer shut down immediately or after the specified delay. A delay allows time to finish current activity before shutdown begins.

    **Arguments:**

    - **`delay` (`int`):** Seconds. Must be ≥ 0.

    **Returns:**

    **`Self`**

    **Example:**

    ```python
    Power().shutdown(delay = 60)
    ```
    """
````

- Keep the sections in this order: title, `Description`, `Arguments`, `Returns`, `Example`. Leave out `Arguments` when there are none.
- After the example, add a `Note`, `Tip`, `Warning` or `Important` section only when the user needs it. The Wiki shows these sections as alerts.
- In examples, pass every argument by keyword. This project convention takes precedence over the general rule about naming arguments, so that each example shows the name of every parameter.

## Titles and sections by entity

| Entity | Title | Sections |
| --- | --- | --- |
| Controller class | `Power` | `Description` |
| Physics class | `MousePhysics` | `Description`, `Arguments`, `Example` |
| Method | `Power().shutdown()` | All |
| Property | `Mouse().x` | `Description`, `Returns`, `Example` |
| Function | `lock()` | All |
| Decorator | `@measure_time` | All |
| Special method, such as `__init__` | None: start at `Description` | `Description`, `Arguments`, `Returns` |
| Type alias | `MouseButton` | `Description` |
| Preset | `MOUSE_NORMAL` | `Description`, `Example` |
| Exception | `WindowNotFoundError` | `Description`, `Inherits from` |

Write the docstring of a type alias or a preset as a string right after its assignment. `__post_init__` is the only special method without a docstring.

## Argument clarifications

A clarification is the text after an argument's type. It states only the unit, the accepted values or the format. Explain what the argument does in `Description`.

Reuse the existing wording:

| Case | Text |
| --- | --- |
| Nothing to clarify | ``- **`x` (`int`)**``, with no colon |
| Minimum | `Must be ≥ 0.`, `Must be > 0.` or `Must be ≥ 1.` |
| Range | `Must be ≥ 0 and ≤ 1.` |
| Duration | `Seconds. Must be ≥ 0.` |
| Fixed options | ``Valid options: `"left"`, `"right"`, `"middle"`. Matching is case-insensitive.`` |
| Region | `Format: (left, top, right, bottom).` |
| File path | `Must be a valid file path.` |

The unit always comes before the limits. Make sure that the clarification matches what the code validates.

## Synchronization

After changing a public signature or docstring, run `python scripts/synchronize_documentation.py`. It copies argument names, types and return types from the signature into the docstring, and then updates the Wiki. It does not write summaries, descriptions, clarifications or examples, so write those yourself.