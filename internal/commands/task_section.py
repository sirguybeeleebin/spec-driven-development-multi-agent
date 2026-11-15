from typing import Protocol

from internal.models import TaskSectionActions
from internal.models.cli import TaskSectionStatuses


class TaskSectionCreatorAgent(Protocol):
    def run(
        self,
        *,
        task_id: str,
        section: str,
        comment: str,
        content: str,
        history: list[dict],
    ) -> dict: ...


class TaskSectionRepository(Protocol):
    def clear(self, *, task_id: str) -> None: ...

    def get(
        self,
        *,
        task_id: str,
        section: str,
        item_id: int,
    ) -> dict | None: ...

    def save(
        self,
        *,
        task_id: str,
        section: str,
        item_id: int,
        content: str,
        history: list[dict],
    ) -> dict: ...


class CreateTaskSectionCommand:
    def __init__(
        self,
        *,
        task_section_agent: TaskSectionCreatorAgent,
        task_section_repository: TaskSectionRepository,
    ) -> None:
        self._task_section_agent = task_section_agent
        self._task_section_repository = task_section_repository

    def execute(
        self,
        *,
        task_id: str,
        action: TaskSectionActions,
        section: str,
        item_id: int = 0,
        comment: str = "",
        content: str = "",
    ) -> dict:
        if action == TaskSectionActions.START:
            self._task_section_repository.clear(task_id=task_id)

            return {
                "status": TaskSectionStatuses.DESCRIPTION_REQUIRED,
                "message": f"Describe the {section} section.",
                "section": section,
                "item_id": item_id,
            }

        if action == TaskSectionActions.DESCRIBE:
            result = self._task_section_agent.run(
                task_id=task_id,
                section=section,
                comment=comment,
                content=content,
                history=[],
            )

            messages = result["messages"]

            saved = self._task_section_repository.save(
                task_id=task_id,
                section=section,
                item_id=item_id,
                content=result["final"]["content"],
                history=messages[1:],
            )

            return {
                **result,
                "status": TaskSectionStatuses.REVIEW_REQUIRED,
                "section": section,
                "item_id": item_id,
                "content": saved["content"],
                "history": saved["history"],
            }

        if action == TaskSectionActions.REVISE:
            saved = self._task_section_repository.get(
                task_id=task_id,
                section=section,
                item_id=item_id,
            )

            if saved is None:
                raise ValueError(
                    f"Task section '{section}' item '{item_id}' has not been generated.",
                )

            result = self._task_section_agent.run(
                task_id=task_id,
                section=section,
                comment=comment,
                content=saved["content"],
                history=saved["history"],
            )

            messages = result["messages"]

            saved = self._task_section_repository.save(
                task_id=task_id,
                section=section,
                item_id=item_id,
                content=result["final"]["content"],
                history=messages[1:],
            )

            return {
                **result,
                "status": TaskSectionStatuses.REVIEW_REQUIRED,
                "section": section,
                "item_id": item_id,
                "content": saved["content"],
                "history": saved["history"],
            }

        if action == TaskSectionActions.APPROVE:
            saved = self._task_section_repository.get(
                task_id=task_id,
                section=section,
                item_id=item_id,
            )

            if saved is None:
                raise ValueError(
                    f"Task section '{section}' item '{item_id}' has not been generated.",
                )

            saved = self._task_section_repository.save(
                task_id=task_id,
                section=section,
                item_id=item_id,
                content=content or saved["content"],
                history=saved["history"],
            )

            return {
                "status": TaskSectionStatuses.COMPLETED,
                "section": section,
                "item_id": item_id,
                "content": saved["content"],
                "history": saved["history"],
            }

        raise ValueError(f"Unsupported task section action: {action}")
