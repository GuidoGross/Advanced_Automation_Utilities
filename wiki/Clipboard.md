**[Home](Home)** ➔ **[Clipboard](Clipboard)**

<div align = "center">

# **Clipboard**

**Replaces the current system clipboard contents with supported data and restores captured snapshots.**

</div>

---

### **`Clipboard().set()`**

Sets data in the clipboard.

**Description:**

Replaces clipboard contents with text, a Pillow image, file paths or a clipboard snapshot. Bytes require an explicit registered format name and must not be empty.

**Arguments:**

- **`content` (`object`)**
- **`format` (`Optional[str]`):** Valid options: `"plain_text"`, `"html_text"`, `"rich_text_format"`, `"image"`, `"file_paths"`, or a custom registered format name for raw bytes.

**Returns:**

**`Self`**

**Example:**

```python
Clipboard().set(content = "Hello, world!", format = None)
```

---

### **`Clipboard().content()`**

Gets preferred clipboard content or a specific format.

**Description:**

Returns the preferred supported content or the decoded value for a requested format.

**Arguments:**

- **`format` (`Optional[str]`):** Valid options: `"plain_text"`, `"html_text"`, `"rich_text_format"`, `"image"`, `"file_paths"`, or a custom registered format name.

**Returns:**

**`Optional[Union[str, Image.Image, tuple[Path, ...], bytes]]`**

**Example:**

```python
content = Clipboard().content(format = "rich_text_format")
```

---

### **`Clipboard().formats`**

Gets the available clipboard format names.

**Description:**

Returns the unique normalized format names currently present on the clipboard.

**Returns:**

**`tuple[str, ...]`**

**Example:**

```python
formats = Clipboard().formats
```

---

### **`Clipboard().snapshot`**

Captures readable clipboard formats for later restoration.

**Description:**

Creates an opaque snapshot of readable clipboard data that can be restored with `set()`.

**Returns:**

**`object`**

**Example:**

```python
snapshot = Clipboard().snapshot
Clipboard().set(content = "Temporary content", format = None)
Clipboard().set(content = snapshot, format = None)
```

> [!WARNING]
> Snapshots omit clipboard formats that are unsupported or cannot be read, so restoring one may not reproduce all original clipboard data.