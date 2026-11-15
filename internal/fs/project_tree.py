import os
from pathlib import Path


class ProjectTree:
    _EXCLUDED_FILES = {
        "AGENT.md",
        "AGENT.yaml",
    }

    _EXCLUDED_DIRECTORIES = {
        "__pycache__",
        "tasks",
        "workflows",
        "skills",
        "data",
    }

    def __init__(self, root: Path) -> None:
        self._root = root

    def get(self) -> str:
        lines = [f"Project root: {self._root}"]

        for current_root, directories, files in os.walk(
            self._root,
            followlinks=False,
        ):
            directories[:] = sorted(
                directory for directory in directories if directory not in self._EXCLUDED_DIRECTORIES
            )

            files = sorted(
                file for file in files if file not in self._EXCLUDED_FILES and not file.endswith((".pyc", ".pyo"))
            )

            relative_path = Path(current_root).relative_to(self._root)
            entries = sorted([(name, True) for name in directories] + [(name, False) for name in files])

            for index, (name, is_directory) in enumerate(entries):
                is_last = index == len(entries) - 1
                prefix = "└── " if is_last else "├── "

                indentation = ""
                for _ in range(len(relative_path.parts)):
                    indentation += "│   "

                lines.append(f"{indentation}{prefix}{name}" + ("/" if is_directory else ""))

        return "\n".join(lines)
