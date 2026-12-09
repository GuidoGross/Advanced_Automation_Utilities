**[Home](Home)** ➔ **[Asynchrony](Asynchrony)**

<div align = "center">

# **Asynchrony**

**Run a complete controller function on a background worker while the main thread continues independently.**

</div>

## **Running a function asynchronously**

Pass a zero-argument function to `controller.asynchronous()`. The call returns a `Task` immediately, and the complete function body runs sequentially on that controller's background worker. Controller actions, queries, and ordinary Python logic inside the function all run on the worker, so conditions can use query results without deferred values.

```python
mouse = Mouse()

def automate():
    mouse.scroll_until(condition_function = condition)
    x, y = mouse.coordinates
    if x < 0 or y < 0: raise RuntimeError("Unexpected pointer coordinates")
    mouse.click(x, y)

mouse_task = mouse.asynchronous(automate)
do_other_work()
mouse_task.wait()
```

Calling `task.wait()` is optional when the main thread does not need to wait for completion. Call it when subsequent code depends on the task being finished or when its exception must be observed.

## **Execution order**

Each controller processes one asynchronous function at a time. Additional functions submitted to the same controller are queued in FIFO order; they do not run concurrently with that controller's active function. Different controllers can run their workers concurrently.

Synchronous calls made from another thread on a controller currently running an asynchronous function wait for that function to release the controller. This prevents those calls from interleaving with its sequence. Independent main-thread work can continue without waiting.

## **Controller timing methods**

Queueable controllers also provide `wait()`, `wait_random()`, and `wait_until()`. When called inside an asynchronous function, these methods execute on the worker in sequence with the rest of the function.

```python
mouse_task = mouse.asynchronous(
    lambda: mouse.wait_until(
        condition_function = lambda: Keyboard().is_pressed(key = "shift"),
        timeout = 5,
        additional_wait = 0.5,
        poll_interval = 0.1
    )
)
```

## **Task management**

### **`Task().wait()`**

Blocks until the task completes, is cancelled, or timeout expires.

**Description:**

Waits for the function to finish, for cancellation to stop its work, or until the timeout expires. If the function raises an exception, the same exception is raised in the thread calling this method.

**Arguments:**

- **`timeout` (`Optional[float]`):** Maximum seconds to wait. Must be ≥ 0.

**Returns:**

**`bool`**

**Example:**

```python
mouse_task = mouse.asynchronous(lambda: mouse.move(x = 500, y = 500))
is_task_done = mouse_task.wait(timeout = 5)
```

### **`Task().cancel()`**

Cancels a task that has not started or is still running.

**Description:**

Requests cooperative cancellation. Functions that have not started are skipped, and running controller actions receive the cancellation event when supported. User code that blocks without checking the event cannot be stopped by this method.

**Returns:**

**`None`**

**Example:**

```python
mouse_task = mouse.asynchronous(lambda: mouse.move(x = 250, y = 500))
image_found = screen.locate_image(
    image_path = "error.png",
    confidence = 0.9,
    match_limit = 1,
    region = (250, 250, 500, 500),
    monitor_index = 0
)
if image_found != (None, None): mouse_task.cancel()
```

### **`Task().is_done`**

Checks whether the task is complete or cancelled.

**Description:**

Returns True after the function has stopped, whether it completed, was cancelled, or ended because an exception was raised.

**Returns:**

**`bool`**

**Example:**

```python
keyboard_task = keyboard.asynchronous(
    lambda: keyboard.write(text = "Hello, world!", use_unicode = False)
)
mouse_task = mouse.asynchronous(
    lambda: mouse.wander_until(
        condition_function = lambda: keyboard_task.is_done,
        region = None,
        maximum_steps = None,
        timeout = 0,
        poll_interval = 0.1
    )
)
```

## **Results**

The callback's return value is available as `task.result` after completion. Results from controller actions and queries executed by that task are available through `task.results` and `task.last_result`.

```python
def find_button():
    return Screen().locate_image(image_path = "button.png", confidence = 0.9, match_limit = 1)

task = mouse.asynchronous(find_button)
task.wait()
button_position = task.result
```