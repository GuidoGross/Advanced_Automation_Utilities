**[Home](Home)** ➔ **[Types](Types)**

<div align = "center">

# **Types**

**Defines the public types used throughout the library's API, including aliases for accepted values and runtime classes for controllers and scheduled tasks.**

</div>

---

### **`Controller`**

Base class for library controller instances.

**Description:**

Provides shared execution and locking behavior for controller classes such as `Mouse`, `Keyboard`, and `Clipboard`. Use this type to identify controller instances; create instances through their concrete controller classes.

---

### **`Task`**

Tracks a scheduled asynchronous function and provides waiting, pausing, cancellation, and results.

**Description:**

Represents a function scheduled through `Scheduler`. It tracks completion and pause state, stores the callback's return value, and re-raises exceptions when waiting on the task.

---

### **`MouseButton`**

Identifies a mouse button.

**Description:**

Use `"left"`, `"right"`, or `"middle"` with click actions. Matching is case-insensitive.

---

### **`ScrollDirection`**

Specifies a scrolling direction.

**Description:**

Use `"up"`, `"down"`, `"left"`, or `"right"` with mouse scroll actions. Matching is case-insensitive.

---

### **`ColorFormat`**

Specifies the format of a pixel color.

**Description:**

Returns an RGB tuple for `"rgb"` or a hexadecimal string for `"hexadecimal"`. Matching is case-insensitive.

---

### **`PixelColor`**

Represents a pixel color.

**Description:**

An RGB tuple of three integers or a hexadecimal string used to represent or match a pixel color.

---

### **`SystemSound`**

Identifies a system sound.

**Description:**

Values accepted by `Sound.play_system_sound()`. Matching is case-insensitive.

---

### **`IntervalMode`**

Controls when each recurring interval starts.

**Description:**

`"from_start"` measures from each callback's start; `"after_completion"` measures from its finish. Matching is case-insensitive.