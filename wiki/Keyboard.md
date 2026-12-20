**[Home](Home)** ➔ **[Keyboard](Keyboard)**

<div align = "center">

# **Keyboard**

**Low-level keyboard interaction and hardware state retrieval. Simulates human typing with configurable physics, handles complex hotkey combinations, and can selectively block physical hardware inputs to prevent interference during critical automation tasks.**

</div>

---

### **`Keyboard().block_key()`**

Blocks all physical input from a specific key.

**Description:**

Uses a low-level C hook to intercept and discard any hardware events from this key. Useful for preventing user interference during automation.

**Arguments:**

- **`key` (`Union[KeyName, str]`)**

**Returns:**

**`Self`**

**Example:**

```python
Keyboard().block_key(key = "esc")
```

> [!TIP]
> This blocks physical input. The script can still simulate presses for this key perfectly fine.

---

### **`Keyboard().unblock_key()`**

Unblocks a previously blocked key.

**Description:**

Restores physical input functionality for the key.

**Arguments:**

- **`key` (`Union[KeyName, str]`)**

**Returns:**

**`Self`**

**Example:**

```python
Keyboard().unblock_key(key = "esc")
```

---

### **`Keyboard().hold_key()`**

Holds a key down.

**Description:**

Sends a physical DOWN signal and keeps the key down until `release_key()` is called.

**Arguments:**

- **`key` (`Union[KeyName, str]`)**

**Returns:**

**`Self`**

**Example:**

```python
Keyboard().hold_key(key = "shift")
```

> [!WARNING]
> Make sure to call `release_key()` to prevent the key from getting physically stuck.

---

### **`Keyboard().release_key()`**

Releases a previously held key.

**Description:**

Sends a physical UP signal and releases the key held down by `hold_key()`.

**Arguments:**

- **`key` (`Union[KeyName, str]`)**

**Returns:**

**`Self`**

**Example:**

```python
Keyboard().release_key(key = "shift")
```

---

### **`Keyboard().press_key()`**

Presses and releases a single key.

**Description:**

Sends a physical DOWN signal followed instantly by an UP signal for the specified key.

**Arguments:**

- **`key` (`Union[KeyName, str]`)**

**Returns:**

**`Self`**

**Example:**

```python
Keyboard().press_key(key = "a")
```

---

### **`Keyboard().hotkey()`**

Holds down a combination of keys and releases them in reverse order.

**Description:**

Sequentially holds all provided keys with a tiny human delay between each, waits for a moment, and then releases them in reverse to ensure the OS registers the shortcut properly.

**Arguments:**

- **`*keys` (`Union[KeyName, str]`)**

**Returns:**

**`Self`**

**Example:**

```python
Keyboard().hotkey("ctrl", "shift", "esc")
```

---

### **`Keyboard().write()`**

Types text with configurable timing and typing-error simulations.

**Description:**

Simulates typing with configurable errors and timing, using layout-mapped keys by default and Unicode input for unsupported characters or when requested.

**Arguments:**

- **`text` (`str`)**
- **`use_unicode` (`bool`)**

**Returns:**

**`Self`**

**Example:**

```python
Keyboard().write(text = "Hello, world!", use_unicode = False)
```

---

### **`Keyboard().is_pressed()`**

Checks whether a physical key is currently held down.

**Description:**

Reads the hardware state, including keys pressed outside the script.

**Arguments:**

- **`key` (`Union[KeyName, str]`)**

**Returns:**

**`bool`**

**Example:**

```python
is_shift_down = Keyboard().is_pressed(key = "shift")
```