**[Home](Home)** ➔ **[File](File)**

<div align = "center">

# **File**

**Supports common file and folder operations, including opening items with their associated applications, creating paths, copying and moving items, and removing files or entire directory trees.**

</div>

---

### **`File().open()`**

Opens a file or folder with its default application.

**Description:**

Opens an existing non-executable file with its associated application, or a folder in File Explorer. Executables and command scripts must be started with `Process().start()`.

**Arguments:**

- **`path` (`str`)**

**Returns:**

**`Self`**

**Example:**

```python
File().open(path = "document.txt")
```

---

### **`File().create()`**

Creates a file or folder.

**Description:**

Creates a new empty file by default, or a folder when `folder` is true. Existing paths are not overwritten. When `create_parents` is true, missing parent folders are created.

**Arguments:**

- **`path` (`str`)**
- **`folder` (`bool`)**
- **`create_parents` (`bool`)**

**Returns:**

**`Self`**

**Example:**

```python
File().create(path = "reports/2026", folder = True, create_parents = True)
```

---

### **`File().copy()`**

Copies a file or folder.

**Description:**

Copies a file or folder to a destination path. If the destination is an existing folder, the source name is appended. When `overwrite` is true, an existing regular file at the resulting path is replaced; other existing targets are not overwritten.

**Arguments:**

- **`path` (`str`)**
- **`destination` (`str`)**
- **`overwrite` (`bool`)**

**Returns:**

**`Self`**

**Example:**

```python
File().copy(path = "report.txt", destination = "backups", overwrite = True)
```

---

### **`File().move()`**

Moves a file or folder.

**Description:**

Moves a file or folder to a destination path. If the destination is an existing folder, the source name is appended. When `overwrite` is true, an existing regular file at the resulting path is replaced; other existing targets are not overwritten.

**Arguments:**

- **`path` (`str`)**
- **`destination` (`str`)**
- **`overwrite` (`bool`)**

**Returns:**

**`Self`**

**Example:**

```python
File().move(path = "report.txt", destination = "archive", overwrite = True)
```

---

### **`File().delete()`**

Deletes a file or folder.

**Description:**

Deletes a file or permanently removes a folder and all of its contents.

**Arguments:**

- **`path` (`str`)**

**Returns:**

**`Self`**

**Example:**

```python
File().delete(path = "temporary_output")
```

> [!WARNING]
> This permanently deletes the target; deleting a folder also removes all its contents. Items are not moved to the Recycle Bin, so verify the path before calling.