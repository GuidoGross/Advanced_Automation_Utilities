**[Home](Home)** ➔ **[Process](Process)**

<div align = "center">

# **Process**

**Provides process control for integrating external programs into automation workflows and coordinating them with other tasks.**

</div>

---

### **`Process().start()`**

Starts an executable or command script.

**Description:**

Starts an `.exe`, `.com`, `.bat`, or `.cmd` file. Executables run with their parent directory as the working directory.

**Arguments:**

- **`executable_path` (`str`)**

**Returns:**

**`Self`**

**Example:**

```python
Process().start(executable_path = "notepad.exe")
```

---

### **`Process().kill()`**

Terminates an active process by its name.

**Description:**

Finds running processes whose names match the requested name (case-insensitively) and terminates each match without requesting a normal application close. Raises `PermissionError` if Windows denies access to any of them, after attempting to terminate the rest.

**Arguments:**

- **`process` (`str`)**

**Returns:**

**`Self`**

**Example:**

```python
Process().kill(process = "notepad.exe")
```

> [!WARNING]
> A process name can match multiple instances, and unsaved work may be lost. Use `id()` to inspect matching process IDs before calling.

---

### **`Process().set_priority()`**

Changes the priority of an active process by its name.

**Description:**

Finds running processes whose names match the requested name (case-insensitively) and sets the Windows priority class of each match. A process with a higher priority receives processor time before processes with a lower one. Raises `ProcessLookupError` if no process matches, and `PermissionError` if Windows denies the change for any of them, after changing the rest.

**Arguments:**

- **`process` (`str`)**
- **`priority` (`ProcessPriority`):** Valid options: `"idle"`, `"below_normal"`, `"normal"`, `"above_normal"`, `"high"`, `"realtime"`. Matching is case-insensitive.

**Returns:**

**`Self`**

**Example:**

```python
Process().set_priority(process = "notepad.exe", priority = "below_normal")
```

> [!WARNING]
> `"realtime"` requires administrator privileges, and a busy realtime process can stop the mouse, the keyboard, and other programs from responding. Use `"high"` unless realtime is essential.

---

### **`Process().is_running()`**

Checks whether a process with the given name is running.

**Description:**

Checks the active process list for a process with the specified name.

**Arguments:**

- **`process` (`str`)**

**Returns:**

**`bool`**

**Example:**

```python
is_running = Process().is_running(process = "notepad.exe")
```

---

### **`Process().id()`**

Returns the process ID or IDs matching a process name.

**Description:**

Finds running processes by name without distinguishing uppercase and lowercase letters. Returns an integer for one match, a list for multiple matches, or `None` when none match.

**Arguments:**

- **`process` (`str`)**

**Returns:**

**`Union[int, list[int], None]`**

**Example:**

```python
process_id = Process().id(process = "notepad.exe")
```

---

### **`Process().priority()`**

Returns the priority or priorities of the processes matching a process name.

**Description:**

Finds running processes by name without distinguishing uppercase and lowercase letters. Returns a priority for one match, a list for multiple matches, or `None` when none match. Raises `PermissionError` if Windows denies access to any of them.

**Arguments:**

- **`process` (`str`)**

**Returns:**

**`Union[ProcessPriority, list[ProcessPriority], None]`**

**Example:**

```python
process_priority = Process().priority(process = "notepad.exe")
```