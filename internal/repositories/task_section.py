import json
import shutil
from pathlib import Path
from threading import RLock


class TaskSectionRepository:
    def __init__(self, *, root: Path) -> None:
        self._root = root / "task_sections"
        self._root.mkdir(parents=True, exist_ok=True)
        self._lock = RLock()

    def clear(self, *, task_id: str) -> None:
        with self._lock:
            path = self._root / task_id

            if path.exists():
                shutil.rmtree(path)

    def get(
        self,
        *,
        task_id: str,
        section: str,
        item_id: int,
    ) -> dict | None:
        with self._lock:
            path = self._root / task_id / section / f"{item_id}.json"

            if not path.exists():
                return None

            return json.loads(path.read_text(encoding="utf-8"))

    def get_history(
        self,
        *,
        task_id: str,
        section: str,
        item_id: int,
    ) -> list[dict]:
        with self._lock:
            path = self._root / task_id / section / f"{item_id}.json"

            if not path.exists():
                return []

            data = json.loads(path.read_text(encoding="utf-8"))
            return data["history"]

    def save(
        self,
        *,
        task_id: str,
        section: str,
        item_id: int,
        content: str,
        history: list[dict],
    ) -> dict:
        with self._lock:
            path = self._root / task_id / section / f"{item_id}.json"

            data = {
                "task_id": task_id,
                "section": section,
                "item_id": item_id,
                "content": content,
                "history": history,
            }

            path.parent.mkdir(parents=True, exist_ok=True)

            temporary_path = path.with_suffix(".tmp")
            temporary_path.write_text(
                json.dumps(data, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            temporary_path.replace(path)

            return data
