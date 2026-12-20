**[Home](Home)** ➔ **[Scheduler](Scheduler)**

<div align = "center">

# **Scheduler**

**Executes arbitrary functions on background threads, returning `Task` objects that support waiting, pausing, resuming, and cancellation. Supports individual task control via `Task` methods and bulk control across all active tasks managed by a `Scheduler` instance.**

</div>

---

### **`Scheduler().once()`**

Schedules a function to run once asynchronously.

**Description:**

Runs the callback on a background thread immediately or after an optional delay in seconds, returning a `Task` to inspect its result, pause, resume, wait, or cancel.

**Arguments:**

- **`callback` (`Callable[[], Any]`)**
- **`delay` (`float`):** Seconds. Must be ≥ 0.

**Returns:**

**`Task`**

**Example:**

```python
scheduler = Scheduler()
task = scheduler.once(callback = lambda: Mouse().click(x = 250, y = 500), delay = 2.5)
```

---

### **`Scheduler().every()`**

Schedules a function to run repeatedly at a fixed interval.

**Description:**

Runs the callback repeatedly on a background thread until cancelled, stopped by the kill switch, or terminated by an unhandled exception. Set `times` to limit the total number of callback executions; the task completes after its final execution without waiting for another interval. Supports choosing whether `interval` starts counting when each execution begins (`"from_start"`) or after it finishes (`"after_completion"`).

**Arguments:**

- **`interval` (`float`):** Seconds. Must be > 0.
- **`callback` (`Callable[[], Any]`)**
- **`delay` (`float`):** Seconds. Must be ≥ 0.
- **`times` (`Optional[int]`):** Must be > 0.
- **`interval_mode` (`IntervalMode`):** Valid options: `"from_start"`, `"after_completion"`. Matching is case-insensitive.

**Returns:**

**`Task`**

**Example:**

```python
scheduler = Scheduler()
task = scheduler.every(
    interval = 5,
    callback = lambda: Mouse().click(x = 250, y = 500),
    delay = 0,
    times = None,
    interval_mode = "after_completion"
)
```

---

### **`Scheduler().pause()`**

Pauses all active tasks managed by this scheduler.

**Description:**

Requests cooperative pausing for every active task scheduled by this `Scheduler` instance.

**Returns:**

**`None`**

**Example:**

```python
scheduler = Scheduler()
task = scheduler.every(
    interval = 5,
    callback = lambda: Mouse().click(x = 250, y = 500),
    delay = 0,
    times = None,
    interval_mode = "after_completion"
)
scheduler.pause()
```

---

### **`Scheduler().resume()`**

Resumes all paused tasks managed by this scheduler.

**Description:**

Resumes every previously paused task scheduled by this `Scheduler` instance.

**Returns:**

**`None`**

**Example:**

```python
scheduler = Scheduler()
task = scheduler.every(
    interval = 5,
    callback = lambda: Mouse().click(x = 250, y = 500),
    delay = 0,
    times = None,
    interval_mode = "after_completion"
)
scheduler.pause()
Timing().wait(2.5)
scheduler.resume()
```

---

### **`Scheduler().wait()`**

Waits for active tasks managed by this scheduler.

**Description:**

Waits for the tasks active when called; tasks scheduled afterwards are not included. The optional timeout applies to the entire wait, and the method returns False if it expires before all selected tasks finish. Once all selected tasks finish, the first task exception encountered is raised. When called from one of this scheduler's tasks, the calling task is excluded to avoid waiting for itself.

**Arguments:**

- **`timeout` (`Optional[float]`):** Seconds. Must be ≥ 0.

**Returns:**

**`bool`**

**Example:**

```python
scheduler = Scheduler()
scheduler.once(lambda: Mouse().move(x = 250, y = 500))
scheduler.once(lambda: Keyboard().write(text = "Hello, world!", use_unicode = False))
scheduler.wait(timeout = 5)
```

---

### **`Scheduler().cancel()`**

Cancels all active tasks managed by this scheduler.

**Description:**

Requests cooperative cancellation for every active task created by this `Scheduler` instance, optionally waiting for their worker threads to finish. New tasks can still be scheduled afterwards.

**Arguments:**

- **`wait` (`bool`)**
- **`timeout` (`Optional[float]`):** Seconds. Must be ≥ 0.

**Returns:**

**`None`**

**Example:**

```python
scheduler = Scheduler()
task = scheduler.every(
    interval = 5,
    callback = lambda: Mouse().click(x = 250, y = 500),
    delay = 0,
    times = None,
    interval_mode = "after_completion"
)
scheduler.cancel(wait = True, timeout = 5)
```

---

### **`lock()`**

Acquires an exclusive reentrant lock over one or more controllers or controller classes.

**Description:**

Serializes sequences of operations across threads without blocking unrelated controllers. Passing a controller instance locks only that instance, while passing a concrete controller class locks all instances of that controller type. Targets are ordered deterministically to prevent deadlocks when locking multiple controllers together.

Accepts the controllers that act on the system: `Mouse`, `Keyboard`, `Sound`, `Clipboard`, `Process`, `File`, `Window`, `Power`, and `KillSwitch`. `Screen`, `Timing`, and `Scheduler` cannot be locked, because they do not perform actions that other threads could interleave with.

**Arguments:**

- **`*targets` (`Union[Controller, type[Controller]]`)**

**Returns:**

**`Generator[None, None, None]`**

**Example:**

```python
mouse = Mouse()
with lock(mouse):
    mouse.move(500, 500)
    Timing().wait(2.5)
    mouse.click(500, 500)
```

> [!WARNING]
> If a scheduled task is paused while holding a `lock()`, other threads waiting on the same controller instance or class remain blocked until the task resumes or is cancelled. Acquiring a class-wide lock inside a block that already holds an instance lock of the same controller in the same thread raises `RuntimeError`.

---

### **`Task().result`**

Gets the function's return value.

**Description:**

Returns the value produced by the scheduled function after it completes, or the most recent return value for repeating tasks.

**Returns:**

**`Any`**

**Example:**

```python
scheduler = Scheduler()
task = scheduler.once(
    lambda: Screen().locate_image(
        image_path = "button.png",
        region = (250, 250, 500, 500),
        monitor_index = 0,
        confidence = 0.9,
        match_limit = 1,
        highlight_matches = True
    )
)
task.wait()
button_position = task.result
```

---

### **`Task().wait()`**

Blocks until the task completes, is cancelled, or timeout expires.

**Description:**

Waits for the task to finish, for cancellation to stop its work, or until the timeout expires. If the function raises an exception, the same exception is raised in the thread calling this method.

**Arguments:**

- **`timeout` (`Optional[float]`):** Seconds. Must be ≥ 0.

**Returns:**

**`bool`**

**Example:**

```python
scheduler = Scheduler()
mouse_task = scheduler.once(lambda: Mouse().move(x = 250, y = 500))
is_task_done = mouse_task.wait(timeout = 5)
```

---

### **`Task().pause()`**

Pauses a scheduled task until resumed or cancelled.

**Description:**

Requests cooperative pausing. Pending delays, interval waits, and supported library actions pause without losing remaining wait time. User code that blocks without checking task state pauses once control reaches the next wait or library action.

**Returns:**

**`None`**

**Example:**

```python
scheduler = Scheduler()
task = scheduler.every(
    interval = 5,
    callback = lambda: Mouse().move(x = 250, y = 500),
    delay = 0,
    times = None,
    interval_mode = "after_completion"
)
task.pause()
```

---

### **`Task().resume()`**

Resumes a previously paused task.

**Description:**

Clears the pause state and resumes any remaining delay, interval wait, or supported library action. Has no effect if the task is not paused, already completed, or cancelled.

**Returns:**

**`None`**

**Example:**

```python
scheduler = Scheduler()
task = scheduler.every(
    interval = 5,
    callback = lambda: Mouse().move(x = 250, y = 500),
    delay = 0,
    times = None,
    interval_mode = "after_completion"
)
task.pause()
Timing().wait(2.5)
task.resume()
```

---

### **`Task().cancel()`**

Cancels a task that has not started or is still running.

**Description:**

Requests cooperative cancellation. Functions that have not started are skipped, paused tasks are unblocked immediately, and running controller or timing actions receive the cancellation signal when supported. User code that blocks without checking task state cannot be stopped by this method.

**Returns:**

**`None`**

**Example:**

```python
scheduler = Scheduler()
task = scheduler.once(callback = lambda: Mouse().move(x = 250, y = 500), delay = 0)
image = Screen().locate_image(
    image_path = "button.png",
    region = (250, 250, 500, 500),
    monitor_index = 0,
    confidence = 0.9,
    match_limit = 1,
    highlight_matches = True
)
if image != (None, None): task.cancel()
```

---

### **`Task().is_paused`**

Checks whether the task is currently paused.

**Description:**

Returns True while the task is paused and has neither completed nor been cancelled.

**Returns:**

**`bool`**

**Example:**

```python
scheduler = Scheduler()
task = scheduler.every(
    interval = 5,
    callback = lambda: Mouse().click(),
    delay = 0,
    times = None,
    interval_mode = "after_completion"
)
task.pause()
paused = task.is_paused
```

---

### **`Task().is_done`**

Checks whether the task is complete or cancelled.

**Description:**

Returns True after the task has stopped, whether it completed, was cancelled, or ended because an exception was raised.

**Returns:**

**`bool`**

**Example:**

```python
scheduler = Scheduler()
keyboard_task = scheduler.once(
    delay = 0, callback = lambda: Keyboard().write(text = "Hello, world!", use_unicode = False)
)
mouse_task = scheduler.once(
    delay = 0,
    callback = lambda: Mouse().wander_until(
        condition_function = lambda: keyboard_task.is_done,
        region = (250, 250, 500, 500),
        maximum_steps = 3,
        timeout = 5,
        additional_wait = 0.5,
        poll_interval = 0.1
    )
)
```