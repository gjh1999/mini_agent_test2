from __future__ import annotations

from pathlib import Path
from typing import Iterable, List


class SandboxPathError(Exception):
    """当访问超出沙箱根目录时抛出。"""
    pass


class FileSandbox:
    """
    一个简单可靠的路径沙箱：

    - 所有用户输入路径都按 root_dir 的相对路径处理
    - 通过 resolve() + relative_to() 防止路径穿越
    - 可统一复用于 read/list/search 等文件工具
    """

    def __init__(self, root_dir: str | Path):
        self.root_dir = Path(root_dir).resolve()

    def resolve_safe_path(self, user_path: str | Path) -> Path:
        """
        将用户输入路径解析为绝对路径，并确保它位于 root_dir 之下。
        """
        user_path = str(user_path).strip()

        if not user_path:
            raise SandboxPathError("路径不能为空。")

        # 不允许直接传绝对路径，统一要求相对 root_dir
        raw_path = Path(user_path)
        if raw_path.is_absolute():
            raise SandboxPathError("禁止使用绝对路径。请使用相对于沙箱根目录的路径。")

        candidate = (self.root_dir / raw_path).resolve()

        try:
            candidate.relative_to(self.root_dir)
        except ValueError as e:
            raise SandboxPathError(f"禁止访问沙箱目录之外的路径: {user_path}") from e

        return candidate

    def ensure_exists(self, user_path: str | Path) -> Path:
        path = self.resolve_safe_path(user_path)
        if not path.exists():
            raise FileNotFoundError(f"文件或目录不存在: {user_path}")
        return path

    def ensure_file(self, user_path: str | Path) -> Path:
        path = self.ensure_exists(user_path)
        if not path.is_file():
            raise IsADirectoryError(f"目标不是文件: {user_path}")
        return path

    def ensure_dir(self, user_path: str | Path = ".") -> Path:
        path = self.ensure_exists(user_path)
        if not path.is_dir():
            raise NotADirectoryError(f"目标不是目录: {user_path}")
        return path

    def to_relative_str(self, abs_path: Path) -> str:
        """
        将沙箱内绝对路径转为相对 root_dir 的字符串。
        """
        return str(abs_path.relative_to(self.root_dir)).replace("\\", "/")

    def list_files(
        self,
        user_dir: str | Path = ".",
        recursive: bool = True,
        include_hidden: bool = False,
    ) -> List[str]:
        """
        列出目录下的文件和子目录（返回相对路径）。
        """
        base_dir = self.ensure_dir(user_dir)

        if recursive:
            paths: Iterable[Path] = base_dir.rglob("*")
        else:
            paths = base_dir.iterdir()

        result: List[str] = []
        for path in paths:
            rel = self.to_relative_str(path)

            if not include_hidden:
                parts = Path(rel).parts
                if any(part.startswith(".") for part in parts):
                    continue

            result.append(rel)

        result.sort()
        return result