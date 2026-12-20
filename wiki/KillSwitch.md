**[Home](Home)** ➔ **[KillSwitch](KillSwitch)**

<div align = "center">

# **KillSwitch**

**Provides a configurable emergency shortcut for interrupting automation. When triggered, it signals active tasks to stop and raises `KillSwitchTriggered` in automation threads. It is active by default when the package is imported, uses Ctrl + Shift + Alt + K, and can be reconfigured or deactivated.**

</div>

---

### **`KillSwitch().activate()`**

Activates the global kill switch.

**Description:**

Listens for the configured shortcut and raises `KillSwitchTriggered` when triggered. After that, controller actions do nothing until `activate()` or `deactivate()` is called.

**Arguments:**

- **`*keys` (`Union[KeyName, str]`)**

**Returns:**

**`Self`**

**Example:**

```python
KillSwitch().activate("ctrl", "shift", "alt", "k")
```

> [!NOTE]
> The last key triggers the shortcut, and the previous ones are its modifiers. Without arguments, the shortcut is Ctrl + Shift + Alt + K.

---

### **`KillSwitch().deactivate()`**

Deactivates the global kill switch.

**Description:**

Unregisters the configured shortcut and clears the global trigger signal.

**Returns:**

**`Self`**

**Example:**

```python
KillSwitch().deactivate()
```