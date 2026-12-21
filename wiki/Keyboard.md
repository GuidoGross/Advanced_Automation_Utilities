**[Home](Home)** ➔ **[Keyboard](Keyboard)**

<div align = "center">

# **Keyboard**

**Low-level keyboard interaction and hardware state retrieval. Simulates human typing with configurable physics, handles complex hotkey combinations, and can selectively block physical hardware inputs to prevent interference during critical automation tasks.**

</div>

---

### **`Keyboard().block_key()`**

Blocks all physical input from a specific key.

**Description:**

Uses a low-level C hook to intercept and discard any hardware events from this key. Useful for preventing user interference during automation. Generic modifiers, such as `"shift"`, `"ctrl"`, `"alt"` and `"windows"`, block the key on both sides of the keyboard.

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

Checks whether a physical key or combination of keys is currently held down.

**Description:**

Reads the hardware state, including keys pressed outside the script. With several keys, returns `True` only when all of them are held down at the same time, regardless of the order in which they were pressed or of other keys held down with them. Generic modifiers, such as `"shift"`, `"ctrl"`, `"alt"` and `"windows"`, match the key on either side of the keyboard.

**Arguments:**

- **`*keys` (`Union[KeyName, str]`)**

**Returns:**

**`bool`**

**Example:**

```python
is_copy_shortcut_down = Keyboard().is_pressed("ctrl", "c")
```

> [!NOTE]
> On keyboard layouts with an AltGr key, Windows reports AltGr as Ctrl plus right Alt, so `is_pressed("ctrl", "alt")` returns `True` while AltGr is held down.