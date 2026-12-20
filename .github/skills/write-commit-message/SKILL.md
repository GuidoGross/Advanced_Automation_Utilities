---
name: write-commit-message
description: "Creates commit_message.txt for Advanced Automation Utilities by comparing the local version with the one on GitHub. Use it when the user asks for a commit message, a commit_message.txt or a summary of the changes to commit."
---

# Write a commit message

Create `commit_message.txt` in the repository root with every change between the version on GitHub and the local version.

## 1. Compare the versions

```powershell
git fetch origin
git status --short --branch
git diff --merge-base origin/main
```

- The diff covers commits that have not been pushed, staged changes and unstaged changes. It does not include untracked files, so read those separately. They appear as `??` in the status.
- If the status says that the local branch is behind `origin/main`, tell the user.
- Ignore files that the status lists as modified but that have an empty diff. Only their line endings differ.
- Describe what the diff shows, not only what you remember from the conversation. The user may have made other changes.

## 2. Check the format

Read the recent messages and match their format, tone and level of detail:

```powershell
git log -5 --format=%B origin/main
```

## 3. Write the file

```text
{Title}:
- {Change 1}.
- {Change 2}.
- {Change 3}.
```

- Write in English and in the past tense: "Added", "Replaced", "Corrected".
- Summarize the main changes in the title, and end it with a colon.
- Start the list on the next line. Write each change on a single line, however long, and end it with a period.
- Explain each change concretely: what changed, in which functions, modules or files, and the reason or effect when the diff does not make it obvious. Group small related changes in one item.
- Do not list the increase of the library version as a change.
- If `commit_message.txt` already exists, replace its content.

This is a real example:

```text
Rendered class-level Wiki alerts outside HTML containers:
- Moved the Window class note outside the centered HTML div so GitHub renders the alert correctly.
- Updated documentation synchronization to keep class-level alerts outside the HTML container in future Wiki updates.
```

## 4. Finish

After writing the file, always run this command. Editing tools such as `apply_patch` add a final newline by themselves, and the file must end on its last line of text:

```powershell
$file = (Resolve-Path -LiteralPath "commit_message.txt").Path
[IO.File]::WriteAllText($file, [IO.File]::ReadAllText($file).TrimEnd())
```

Do not delete `commit_message.txt`, and do not create the commit unless the user asks for it. Git ignores the file, and the pre-commit hook deletes it when the user commits. For the same reason, if the user asks you to commit, do not use `git commit --file commit_message.txt`: the hook deletes the file before Git reads it.