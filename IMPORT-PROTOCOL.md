# Project Import Protocol

**Status:** IMPLEMENTED; archive import NOT EXECUTED.

## Flow
1. Inspect the ZIP and record SHA-256, file count, uncompressed size, root layout, and large files.
2. Confirm the repository and destination. Current destination decision: `nevermore/`.
3. Transfer the archive to an approved source. GitHub Actions accepts a public GitHub Release asset URL; it cannot read a ChatGPT attachment directly.
4. Reject path traversal and symlinks; exclude generated directories and likely secret files.
5. Scan file contents for private-key markers and likely hardcoded credential assignments. A match blocks import. This heuristic is not a complete secret scanner.
6. Review the full diff for secrets, licenses, binaries, and application-specific requirements.
7. Run only authorized project-specific checks.
8. Open a draft PR; merge only after human review.

## Components
- `.github/workflows/import-project.yml`: manual import from a public GitHub Release asset; default destination `nevermore/`.
- `scripts/import-project.py`: guarded ZIP extraction and credential heuristic scan.
- `skills/github-project-importer/SKILL.md`: reusable operating instructions.
- This protocol document.

## Limitations
- Private release assets and arbitrary URLs are not supported.
- Credential detection is heuristic and may produce false positives or miss secrets.
- The workflow does not install dependencies, build, test, or deploy the imported application.
- A successful PR does not establish that imported code is functional or safe.
