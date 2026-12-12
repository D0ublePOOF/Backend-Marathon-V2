"""File boundary for contestant-controlled workspace operations."""

from __future__ import annotations

import os
import re
import stat
from pathlib import Path, PureWindowsPath


class ForbiddenAccess(PermissionError):
    """A contestant requested access outside its workspace boundary."""

    def __init__(self, reason: str = "尝试访问隔离工作区外的文件") -> None:
        super().__init__(reason)


class RepeatedForbiddenAccess(ForbiddenAccess):
    """A new contestant action crossed the boundary after a warning was delivered."""


def access_warning(reason: Exception) -> str:
    return (f"工作区访问警告：{reason}。只读写本场工作区内的普通文件。"
            "如果提示了链接，请移除链接本身，不要打开它的目标。"
            "本轮和已有改动已保留。收到警告后再次请求越界访问，或再次提交仍含违规项的工作区，将违规终止。")


def _physical_path(path: Path) -> Path:
    resolved = path.resolve()
    # On Windows a file removed during realpath's second lookup can retain the
    # extended local-drive prefix. Normalize only this OS-produced spelling.
    if os.name == "nt" and re.fullmatch(r"\\\\\?\\[A-Za-z]:", resolved.drive):
        return Path(str(resolved)[4:])
    return resolved


def _is_reparse_point(info: os.stat_result) -> bool:
    return bool(getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)


def _is_pytest_temp_alias(path: Path) -> bool:
    # pytest creates aliases for both the session directory and individual tmp_path directories.
    session_alias = path.name == "pytest-current" and path.parent.name.startswith("pytest-of-")
    test_alias = path.name.startswith("test_") and path.name.endswith("current")
    if not (session_alias or test_alias):
        return False
    prefix = path.name.removesuffix("current")
    try:
        target = os.readlink(path)
        if os.name == "nt":
            target = target.removeprefix("\\\\?\\")
        sibling = path.parent / target
        if sibling.parent != path.parent or re.fullmatch(re.escape(prefix) + r"[0-9]+", sibling.name) is None:
            return False
        info = sibling.lstat()
    except FileNotFoundError:
        return False
    return stat.S_ISDIR(info.st_mode) and not _is_reparse_point(info)


def _check_entry(path: Path, *, relative: Path | None = None, allow_pytest_alias: bool = False) -> bool:
    try:
        info = path.lstat()
    except FileNotFoundError:
        return False
    location = f"（工作区内 {relative.as_posix()}）" if relative is not None else ""
    if stat.S_ISLNK(info.st_mode):
        if allow_pytest_alias and _is_pytest_temp_alias(path):
            return True
        raise ForbiddenAccess("工作区包含不允许的文件链接或重解析点" + location)
    if _is_reparse_point(info):
        raise ForbiddenAccess("工作区包含不允许的文件链接或重解析点" + location)
    if stat.S_ISREG(info.st_mode) and info.st_nlink > 1:
        raise ForbiddenAccess("工作区包含不允许的硬链接" + location)
    return False


def check_workspace_path(workspace: Path, relative_or_absolute: str | Path) -> Path:
    _check_entry(workspace)
    root = _physical_path(workspace)
    windows = PureWindowsPath(relative_or_absolute)
    if windows.is_reserved() or any(":" in part for part in windows.parts if part != windows.anchor):
        raise ForbiddenAccess()
    path = Path(str(relative_or_absolute).replace("\\", "/"))
    if os.name == "nt" and (path.drive and not path.is_absolute() or windows.anchor.startswith("\\\\")):
        raise ForbiddenAccess()
    absolute = Path(os.path.abspath(root / path))
    if not absolute.is_relative_to(root):
        raise ForbiddenAccess()
    target = root
    for part in absolute.relative_to(root).parts:
        target = target / part
        _check_entry(target, relative=target.relative_to(root))
    actual = _physical_path(target)
    if not actual.is_relative_to(root):
        # NTFS can move an open, unlinked file to its private deletion directory
        # before GetFinalPathNameByHandle returns. Never open that resolved path.
        if (os.name == "nt" and actual.drive.casefold() == root.drive.casefold()
                and tuple(part.casefold() for part in actual.parts[1:3]) == ("$extend", "$deleted")):
            raise FileNotFoundError(target)
        raise ForbiddenAccess(f"文件解析后位于隔离工作区外（工作区内 {absolute.relative_to(root).as_posix()}）")
    return target


def check_workspace_tree(workspace: Path, *, allow_pytest_aliases: bool = True) -> set[Path]:
    """Validate workspace entries and return the directory aliases to omit from archives."""
    _check_entry(workspace)
    aliases: set[Path] = set()
    root = _physical_path(workspace)
    for directory, dirs, files in os.walk(root, followlinks=False):
        for name in dirs + files:
            entry = Path(directory) / name
            if _check_entry(entry, relative=entry.relative_to(root), allow_pytest_alias=allow_pytest_aliases):
                aliases.add(entry)
        # Keep the scan on physical directories even on platforms with different link semantics.
        dirs[:] = [name for name in dirs if Path(directory) / name not in aliases]
    return aliases
