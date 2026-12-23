# Learning and interview guide

1. Read main() and follow each menu choice to its method.
2. Learn Path, os.walk, dictionaries, lists and extension categorization.
3. Study SHA-256 and why size grouping avoids unnecessary hashing. Hashing reads chunks to limit memory use.
4. Understand ThreadPoolExecutor: threads help overlap file I/O; they do not guarantee speedup.
5. Trace organize() and undo() on disposable files. Explain collision handling, hard links and journal limitations.
6. Learn decorators, context managers, exceptions, ZIP files and JSON persistence.
7. Run tests and add your own tests for empty folders and nested files.
8. Extend the project yourself: add date filtering or per-batch undo and benchmark duplicate detection.

## Interview questions
- Why not compare filenames to detect duplicates? Different names can contain identical bytes.
- Why group by size first? Different sizes cannot have identical content.
- What is the complexity? Scanning is linear in file count, sorting is O(n log n), hashing is proportional to candidate bytes.
- Why use threads? File reading is I/O-heavy; concurrency may overlap waiting.
- Why not delete duplicates automatically? Identical content may be intentionally stored in multiple locations.
- What happens if a destination exists? The planner chooses a numbered name; hard-link creation also refuses overwrite.
- Is undo fully crash-safe? No. The JSON replacement is atomic, but file moves and journal writes are separate operations.
- Why use a decorator? To centralize operation logging without duplicating try/except logic.

## Resume (adapt after reviewing and extending)
FileGuard — Intelligent File Management System | Python
- Implemented file organization, storage analysis and duplicate detection using SHA-256 and concurrent file hashing.
- Added ZIP backups, persistent undo history, collision protection and automated unit tests using Python's standard library.
