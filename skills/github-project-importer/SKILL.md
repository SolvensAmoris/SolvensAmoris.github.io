---
name: github-project-importer
description: Safely import a ZIP project into a GitHub repository through a reviewed branch and pull request.
---

# GitHub Project Importer

## Required behavior
1. Confirm repository and whether the project belongs at root or in a subdirectory. Preserve existing site files unless replacement is explicitly authorized.
2. Inspect archive file count, size, root layout, large files, symlinks, traversal entries, generated directories, and likely secrets.
3. Never claim a chat attachment is accessible to GitHub Actions. Transfer it to an approved source first, such as a public GitHub Release asset, or use a local Git workflow.
4. Exclude generated dependencies/build output and credentials by default. Review exclusions if they may contain required source.
5. Import on a dedicated branch and open a draft PR. Do not merge without explicit authorization.
6. Report source archive, destination, included/excluded files, branch, commit, PR, and checks actually observed.
7. Distinguish SPECIFIED, IMPLEMENTED, EXECUTED, VERIFIED, and NOT VERIFIED.

## Safety defaults
- Reject absolute paths, path traversal, and symlinks.
- Exclude .git, node_modules, .vercel, .next, dist, build, caches, and likely secret files.
- Do not overwrite non-empty destinations.
- Do not replace repository root without explicit authorization.
- Treat imported scripts/configuration as untrusted. Never run install/build/deploy commands automatically.

## Workflow
Use .github/workflows/import-project.yml for public GitHub Release ZIP assets. For chat attachments or local archives, transfer the archive to an approved source first or use a local Git workflow. Review the full PR diff before merging.
