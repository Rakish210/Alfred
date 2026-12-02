---
name: obsidian
description: Read, search, create, and edit notes in the Obsidian vault.
version: 1.0.0
author: Teknium (teknium1), Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [Obsidian, Notes, Markdown, Vault]
    related_skills: []
---

# Obsidian Vault

Use this skill for filesystem-first Obsidian vault work: reading notes, listing notes, searching note files, creating notes, appending content, and adding wikilinks.

## Vault path

Use a known or resolved vault path before calling file tools.

The documented vault-path convention is the `OBSIDIAN_VAULT_PATH` environment variable, for example from `${HERMES_HOME:-~/.hermes}/.env`. If it is unset, use `~/Documents/Obsidian Vault`.

File tools do not expand shell variables. Do not pass paths containing `$OBSIDIAN_VAULT_PATH` to `read_file`, `write_file`, `patch`, or `search_files`; resolve the vault path first and pass a concrete absolute path. Vault paths may contain spaces, which is another reason to prefer file tools over shell commands.

If the vault path is unknown, `terminal` is acceptable for resolving `OBSIDIAN_VAULT_PATH` or checking whether the fallback path exists. Once the path is known, switch back to file tools.

## Vault via private git repo (second brain)

When the vault is synced through a private GitHub repo, clone it into the agent working directory (e.g. `/opt/data/<vault>`) rather than editing the remote directly.

- **Authentication:** never paste a personal access token into chat. Have the user clone locally with their PAT, or have them place the token in a file at a known path (created by them, not pasted) that you read once and delete. Token-in-URL remotes also leak into `.git/config` — prefer a credential helper or SSH.
- **Ownership:** repos cloned as root on the host land owned by root; the agent runs as a non-root user and cannot write or commit. Verify with `touch <vault>/.write_test`; if it fails, the user must fix ownership on the host (`chown -R <uid>:<gid> <vault>`) before edits or git operations can proceed. Do not attempt `sudo`/`chown` from inside the container — it is not available.
- **Sync hygiene:** before editing, `git pull`; after edits, commit and push so the Obsidian side stays consistent. Always check `git status` first.

## Task completion in todo notes

When the user states a task is complete, update its checkbox from `[ ]` to `[x]` in the relevant note, move it into the completed section when one exists, then commit and push. Do not leave completed items in active lists.

## Task organization preference (personal todo)

Keep personal tasks and Eisenhower Matrix classification in the SAME note (e.g. `Kişisel Ajanda/personal_todo.md`). Do not create a separate Eisenhower matrix file; managing two files risks drift. Use Q1–Q4 sections directly in the todo note and update them together whenever a task is added or its status changes.

## Cleanup / deletion

When the user asks to remove vault files or folders, delete with file tools or `rm` (terminal) as appropriate; empty folders should be kept if the user wants a clean placeholder.

- **Git recovery:** because the vault is git-tracked, deleted files remain in history. To inspect a deleted file's last content without restoring: `git show HEAD:<path>`. To restore: `git checkout <commit> -- <path>` (or `git restore --source=<commit> -- <path>`).
- **Verify before bulk delete:** list the target folder contents first and confirm the exact set with the user; deletes are irreversible on the working tree (history only protects committed content).
- **Remnant audit for closed projects:** the working tree is not the whole picture. Enumerate every path the repo ever tracked with `git log --all --pretty=format: --name-only | sort -u` and grep it for the project/topic name — deleted files stay recoverable from history and may still be referenced by notes or scripts.
- **Regenerable artifacts** (e.g. `rag_index.pkl`) can be safely deleted and rebuilt via their script; confirm with the user before deleting anything they may want to keep.

## Vault log convention

Important decisions, task additions, and workflow changes are appended as dated one-line entries to `Wiki/log.md` in the vault. Keep the entry concise and factual; this preserves continuity across sessions.

## Read a note

Use `read_file` with the resolved absolute path to the note. Prefer this over `cat` because it provides line numbers and pagination.

## List notes

Use `search_files` with `target: "files"` and the resolved vault path. Prefer this over `find` or `ls`.

- To list all markdown notes, use `pattern: "*.md"` under the vault path.
- To list a subfolder, search under that subfolder's absolute path.

## Search

Use `search_files` for both filename and content searches. Prefer this over `grep`, `find`, or `ls`.

- For filenames, use `search_files` with `target: "files"` and a filename `pattern`.
- For note contents, use `search_files` with `target: "content"`, the content regex as `pattern`, and `file_glob: "*.md"` when you want to restrict matches to markdown notes.

## Create a note

Use `write_file` with the resolved absolute path and the full markdown content. Prefer this over shell heredocs or `echo` because it avoids shell quoting issues and returns structured results.

## Append to a note

Prefer a native file-tool workflow when it is not awkward:

- Read the target note with `read_file`.
- Use `patch` for an anchored append when there is stable context, such as adding a section after an existing heading or appending before a known trailing block.
- Use `write_file` when rewriting the whole note is clearer than constructing a fragile patch.

For an anchored append with `patch`, replace the anchor with the anchor plus the new content.

For a simple append with no stable context, `terminal` is acceptable if it is the clearest safe option.

## Targeted edits

Use `patch` for focused note changes when the current content gives you stable context. Prefer this over shell text rewriting.

## Wikilinks

Obsidian links notes with `[[Note Name]]` syntax. When creating notes, use these to link related content.
