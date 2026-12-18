#!/usr/bin/env python3
"""Safely extract a project ZIP; reject likely embedded credentials."""
import re
import sys
import zipfile
from pathlib import Path, PurePosixPath

EXCLUDED = {".git", "node_modules", ".vercel", ".next", "dist", "build",
            "coverage", ".cache", "__pycache__", ".pytest_cache"}
SECRET_NAMES = {".env", ".env.local", ".env.production", ".npmrc",
                ".pypirc", "id_rsa", "id_ed25519", "credentials", "secrets.json"}
SECRET_SUFFIX = re.compile(r".*\.(pem|key|p12|pfx)$", re.I)
LITERAL_ASSIGNMENT = re.compile(
    rb'\b(?:export\s+)?(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*=\s*(?:\r?\n\s*)?["\']([^"\'\r\n]{20,})["\']',
    re.I,
)
SENSITIVE_NAME = re.compile(
    r'(secret|password|api[_-]?key|private[_-]?key|(?:access|refresh|auth|bearer)[_-]?token)',
    re.I,
)


def is_excluded(name):
    p = PurePosixPath(name)
    parts = {part.lower() for part in p.parts}
    base = p.name.lower()
    return (bool(parts & EXCLUDED) or base in SECRET_NAMES
            or bool(SECRET_SUFFIX.fullmatch(base)) or base.startswith(".env."))


def has_likely_credential(data):
    if b"-----BEGIN " in data:
        return True
    for match in LITERAL_ASSIGNMENT.finditer(data):
        variable = match.group(1).decode("ascii", "ignore")
        if SENSITIVE_NAME.search(variable):
            return True
    return False


def main():
    if len(sys.argv) != 3:
        raise SystemExit("Usage: import-project.py ARCHIVE.zip TARGET_DIR")
    archive = Path(sys.argv[1])
    dest_arg = Path(sys.argv[2])
    if dest_arg.is_absolute() or ".." in dest_arg.parts or not dest_arg.parts:
        raise SystemExit("TARGET_DIR must be a safe relative path")
    if any(part.startswith(".git") for part in dest_arg.parts):
        raise SystemExit("TARGET_DIR cannot point into Git metadata")
    root = Path.cwd().resolve()
    dest = (root / dest_arg).resolve()
    if root not in dest.parents:
        raise SystemExit("TARGET_DIR escapes the repository")
    if dest.exists() and (not dest.is_dir() or any(dest.iterdir())):
        raise SystemExit("TARGET_DIR must be empty or absent")

    included, skipped, secret_hits = [], [], []
    with zipfile.ZipFile(archive) as zf:
        for info in zf.infolist():
            name = info.filename.replace("\\", "/")
            p = PurePosixPath(name)
            mode = (info.external_attr >> 16) & 0o170000
            if p.is_absolute() or ".." in p.parts or mode == 0o120000:
                raise SystemExit("Unsafe archive entry rejected: " + name)
            if is_excluded(name):
                skipped.append(name)
                continue
            if info.is_dir():
                continue
            data = zf.read(info)
            if has_likely_credential(data):
                secret_hits.append(name)
            included.append((info, data))

    if secret_hits:
        print("POSSIBLE EMBEDDED CREDENTIALS DETECTED; import blocked.")
        for name in secret_hits:
            print("REVIEW REQUIRED:", name)
        raise SystemExit("Rotate/revoke credentials, remove them from source, and rerun.")
    if not included:
        raise SystemExit("No importable files remain")

    dest.mkdir(parents=True, exist_ok=True)
    for info, data in included:
        p = PurePosixPath(info.filename.replace("\\", "/"))
        out = (dest / Path(*p.parts)).resolve()
        if dest != out and dest not in out.parents:
            raise SystemExit("Path traversal rejected: " + info.filename)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(data)

    print("Imported files:", len(included))
    print("Excluded entries:", len(skipped))
    for name in skipped[:40]:
        print("EXCLUDED:", name)
    print("Credential heuristic scan passed; human review is still required.")


if __name__ == "__main__":
    main()
