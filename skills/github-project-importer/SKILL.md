---
name: github-project-importer
description: Safely import a ZIP project into a GitHub repository through a reviewed branch and pull request.
---

# GitHub Project Importer

1. Confirm repository and destination; preserve existing site files. Current project destination: `nevermore/`.
2. Inspect archive structure, sizes, symlinks, traversal entries, generated directories, and likely secrets.
3. Never claim a chat attachment is accessible to GitHub Actions. Transfer it to an approved source or use a local Git workflow.
4. Reject traversal and symlinks. Exclude generated dependencies/build output and likely credential files.
5. Run the content credential heuristic scan. A detected private key or hardcoded secret/token/password/API key assignment blocks import.
6. Treat the scan as a heuristic, not proof of absence. Review the complete diff manually.
7. Import on a dedicated branch and open a draft PR. Never merge without explicit authorization.
8. Report source, destination, included/excluded files, branch, commit, PR, and checks actually observed.
9. Distinguish SPECIFIED, IMPLEMENTED, EXECUTED, VERIFIED, and NOT VERIFIED.

Do not install dependencies, run imported scripts, build, or deploy automatically.
