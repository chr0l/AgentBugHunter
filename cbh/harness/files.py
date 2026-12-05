"""Safe, auditable file operations for harness installation."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import tempfile
from datetime import datetime, timezone
from pathlib import Path


BLOCK_START = "<!-- cbh:managed:start -->"
BLOCK_END = "<!-- cbh:managed:end -->"


def _now_slug() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S-%f")


def tree_digest(path: Path) -> str:
    digest = hashlib.sha256()
    for item in sorted(path.rglob("*")):
        if "__pycache__" in item.parts or item.suffix == ".pyc":
            continue
        rel = item.relative_to(path).as_posix()
        digest.update(rel.encode("utf-8"))
        if item.is_file():
            digest.update(item.read_bytes())
    return digest.hexdigest()


def _backup_relative(path: Path, home: Path, project_root: Path) -> Path:
    resolved = path.resolve()
    for root, label in ((home, "home"), (project_root, "project")):
        try:
            return Path(label) / resolved.relative_to(root)
        except ValueError:
            continue
    digest = hashlib.sha1(str(resolved).encode("utf-8")).hexdigest()[:12]
    return Path("external") / digest / resolved.name


class FileManager:
    """Atomic writes and backups kept outside harness loading paths."""

    def __init__(
        self,
        *,
        home: Path,
        project_root: Path,
        dry_run: bool = False,
        cbh_home: Path | None = None,
    ):
        self.home = home.resolve()
        self.project_root = project_root.resolve()
        self.dry_run = dry_run
        configured = cbh_home or Path(os.environ.get("CBH_HOME", str(self.home / ".cbh")))
        self.cbh_home = configured.expanduser().resolve()
        self.backup_root = self.cbh_home / "backups" / _now_slug()

    def _backup(self, path: Path) -> None:
        if not path.exists() and not path.is_symlink():
            return
        target = self.backup_root / _backup_relative(path, self.home, self.project_root)
        target.parent.mkdir(parents=True, exist_ok=True)
        if path.is_dir() and not path.is_symlink():
            shutil.copytree(path, target, symlinks=True)
        else:
            shutil.copy2(path, target, follow_symlinks=False)

    def atomic_write(self, path: Path, content: str) -> None:
        if self.dry_run:
            return
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists() and path.read_text(encoding="utf-8") == content:
            return
        self._backup(path)
        fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
        try:
            with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
                stream.write(content)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(tmp_name, path)
        finally:
            try:
                os.unlink(tmp_name)
            except FileNotFoundError:
                pass

    def write_json(self, path: Path, value: dict) -> None:
        self.atomic_write(path, json.dumps(value, indent=2, ensure_ascii=False) + "\n")

    def replace_tree(self, source: Path, destination: Path) -> bool:
        if destination.exists() and tree_digest(source) == tree_digest(destination):
            return False
        if self.dry_run:
            return True
        self._backup(destination)
        destination.parent.mkdir(parents=True, exist_ok=True)
        staging = Path(tempfile.mkdtemp(prefix=f".{destination.name}.", dir=destination.parent))
        staged_tree = staging / destination.name
        try:
            shutil.copytree(source, staged_tree, symlinks=True)
            if destination.exists() or destination.is_symlink():
                if destination.is_dir() and not destination.is_symlink():
                    shutil.rmtree(destination)
                else:
                    destination.unlink()
            os.replace(staged_tree, destination)
        finally:
            shutil.rmtree(staging, ignore_errors=True)
        return True

    def replace_file(self, source: Path, destination: Path) -> bool:
        content = source.read_bytes()
        if destination.is_file() and destination.read_bytes() == content:
            return False
        if self.dry_run:
            return True
        destination.parent.mkdir(parents=True, exist_ok=True)
        self._backup(destination)
        shutil.copy2(source, destination)
        return True

    def upsert_block(self, path: Path, marker: str, block: str) -> bool:
        existing = path.read_text(encoding="utf-8") if path.is_file() else ""
        start, end = _markers(path, marker)
        managed = f"{start}\n{block.rstrip()}\n{end}\n"
        prefix, body = _split_frontmatter(existing)
        block_prefix, block_body = _split_frontmatter(block.rstrip() + "\n")
        if not prefix and block_prefix:
            prefix = block_prefix
            body = block_body
        if start in body and end in body:
            before, rest = body.split(start, 1)
            _, after = rest.split(end, 1)
            updated_body = (
                (before.rstrip() + "\n\n") if before.strip() else ""
            ) + managed + after.lstrip("\n")
        elif body:
            updated_body = body.rstrip() + "\n\n" + managed
        else:
            updated_body = managed
        updated = (prefix.rstrip() + "\n\n" if prefix.strip() else "") + updated_body
        if updated == existing:
            return False
        self.atomic_write(path, updated)
        return True

    def remove_block(self, path: Path, marker: str) -> bool:
        if not path.is_file():
            return False
        existing = path.read_text(encoding="utf-8")
        start, end = _markers(path, marker)
        if start not in existing or end not in existing:
            return False
        before, rest = existing.split(start, 1)
        _, after = rest.split(end, 1)
        updated = before.rstrip()
        if after.strip():
            updated += ("\n\n" if updated else "") + after.strip() + "\n"
        elif updated:
            updated += "\n"
        if self.dry_run:
            return True
        if updated.strip():
            self.atomic_write(path, updated)
        else:
            self._backup(path)
            path.unlink(missing_ok=True)
        return True

    def remove_tree(self, path: Path) -> bool:
        if not path.exists():
            return False
        if self.dry_run:
            return True
        self._backup(path)
        if path.is_dir() and not path.is_symlink():
            shutil.rmtree(path)
        else:
            path.unlink()
        return True

    def remove_file(self, path: Path) -> bool:
        if not path.is_file() and not path.is_symlink():
            return False
        if self.dry_run:
            return True
        self._backup(path)
        path.unlink(missing_ok=True)
        return True


def _split_frontmatter(text: str) -> tuple[str, str]:
    if not text.startswith("---\n"):
        return "", text
    end = text.find("\n---\n", 4)
    if end < 0:
        return "", text
    boundary = end + len("\n---\n")
    return text[:boundary], text[boundary:]


def _markers(path: Path, marker: str) -> tuple[str, str]:
    if path.suffix.lower() == ".toml":
        return f"# cbh:{marker}:start", f"# cbh:{marker}:end"
    return f"{BLOCK_START} {marker}", f"{BLOCK_END} {marker}"
