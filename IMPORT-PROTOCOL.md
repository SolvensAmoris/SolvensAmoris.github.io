# Project Import Protocol

**Status:** SPECIFIED; execution not yet demonstrated.

## Purpose
Provide a repeatable, reviewable path for importing ZIP archives without silently replacing existing repository content.

## Flow
1. Inspect the archive and record SHA-256, file count, uncompressed size, root layout, and large files.
2. Confirm repository and explicit target directory.
3. Transfer the archive to an approved source. The workflow accepts a public GitHub Release asset URL; it cannot read a ChatGPT attachment directly.
4. Run guarded extraction. Reject path traversal and symlinks, exclude common generated directories and likely secrets, and refuse a non-empty destination.
5. Review the complete diff for secrets, licenses, unexpected binaries, and application-specific requirements.
6. Run only identified and authorized project checks.
7. Open a draft PR. Merge only after human review and explicit authorization.

## Components
- `.github/workflows/import-project.yml`: manual import from a public GitHub Release asset.
- `scripts/import-project.py`: guarded ZIP extraction.
- `skills/github-project-importer/SKILL.md`: reusable operating instructions.
- This protocol document.

## Limitations
- Private release assets and arbitrary URLs are not supported.
- Exclusion rules are heuristics, not a complete secret scanner.
- The workflow does not install dependencies, build, test, or deploy the imported application.
- A successful PR does not establish that imported code is functional or safe.
