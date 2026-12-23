# FileGuard
A dependency-free Python CLI for organizing and analyzing files.

## Run
Requires Python 3.10+. Run `python fileguard.py`, then enter a directory path. Start with a disposable test folder, not your home directory or project source. No pip installation required.

## Features
- Recursive scanning, filename/extension/size search, and top-ten largest files.
- Top-level file organization by extension, with preview and confirmation.
- Duplicate detection using size grouping, SHA-256 and four worker threads. No automatic deletion.
- ZIP snapshots, activity logs and persistent undo history in `.fileguard/`.
- Collision-safe destination naming and undo checks for modified files.

## Design
`FileGuard` encapsulates filesystem operations. `main()` handles the menu. `logged` is a decorator for recording outcomes. `scan()` uses os.walk; `duplicates()` groups by size before hashing in chunks using ThreadPoolExecutor. `organize()` uses hard links and removes the original only after the link succeeds. `undo()` reverses recorded moves in reverse order. JSON stores undo metadata, not a database.

## Tests
Run `python -m unittest -v`. Eight tests cover scanning, duplicate detection, storage, search, organizing and undo, collisions, backup and modified-file protection.

## Limitations
Use on a local filesystem supporting hard links (such as NTFS). No concurrent instances or external file changes during operations. Undo is not crash-transactional: an interruption between a move and journal update may require manual recovery. Undo restores all recorded moves, not just the last batch. Backups are local ZIP snapshots, not off-device disaster recovery. Existing subfolders are not reorganized. Symlinks are skipped. Unreadable or changing files may stop an operation. No GUI or automatic scheduled backups. Tested in Linux, not on Windows.
