from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path
from typing import Protocol
from uuid import uuid4

from internal.models import TaskResponseTypes, TaskSections


class Writer(Protocol):
    def write(self, data: bytes) -> None: ...

    async def drain(self) -> None: ...


class Agent(Protocol):
    async def run(self, inputs: dict) -> dict: ...


class TaskSectionRepository(Protocol):
    async def get(
        self,
        task_id: str,
        section: TaskSections,
    ) -> dict | None: ...

    async def save(
        self,
        task_id: str,
        section: TaskSections,
        data: dict,
    ) -> None: ...


class TaskRepository(Protocol):
    async def save(self, task_id: str, content: str) -> Path: ...


class AddItemCommand:
    def __init__(
        self,
        repository: TaskSectionRepository,
        writer: Writer,
    ) -> None:
        self.repository = repository
        self.writer = writer

    async def execute(self, inputs: dict) -> dict:
        task_id = inputs["task_id"]
        section = TaskSections(inputs["section"])
        item_id = uuid4().hex

        self.writer.write(
            json.dumps(
                {
                    "type": TaskResponseTypes.LOG,
                    "data": {
                        "message": f"Adding item to section: {section.value}",
                    },
                },
                ensure_ascii=False,
            ).encode()
            + b"\n",
        )
        await self.writer.drain()

        section_data = await self.repository.get(task_id, section)

        if section_data is None:
            section_data = {
                "items": [],
                "current_item_id": None,
                "approved": False,
            }
        else:
            section_data = deepcopy(section_data)

        if section_data["approved"]:
            raise ValueError("Cannot modify an approved section")

        if section in {TaskSections.GOAL, TaskSections.SEQUENCE}:
            if section_data["items"]:
                raise ValueError(
                    f"Section supports only one item: {section.value}",
                )

        item = {
            "id": item_id,
            "current_version": 0,
            "versions": [],
        }

        section_data["items"].append(item)
        section_data["current_item_id"] = item_id

        await self.repository.save(task_id, section, section_data)

        self.writer.write(
            json.dumps(
                {
                    "type": TaskResponseTypes.LOG,
                    "data": {"message": f"Added item: {item_id}"},
                },
                ensure_ascii=False,
            ).encode()
            + b"\n",
        )
        await self.writer.drain()

        return {
            "task_id": task_id,
            "section": section.value,
            "item_id": item_id,
            "item": item,
        }


class MessageCommand:
    def __init__(
        self,
        repository: TaskSectionRepository,
        agent: Agent,
        writer: Writer,
    ) -> None:
        self.repository = repository
        self.agent = agent
        self.writer = writer

    async def execute(self, inputs: dict) -> dict:
        task_id = inputs["task_id"]
        section = TaskSections(inputs["section"])
        message = inputs["message"]

        if not message.strip():
            raise ValueError("Message cannot be empty")

        self.writer.write(
            json.dumps(
                {
                    "type": TaskResponseTypes.LOG,
                    "data": {
                        "message": (f"Processing message for section: {section.value}"),
                    },
                },
                ensure_ascii=False,
            ).encode()
            + b"\n",
        )
        await self.writer.drain()

        section_data = await self.repository.get(task_id, section)

        if section_data is None:
            raise ValueError(f"Section does not exist: {section.value}")

        section_data = deepcopy(section_data)

        if section_data["approved"]:
            raise ValueError("Cannot modify an approved section")

        item_id = section_data["current_item_id"]

        if item_id is None:
            raise ValueError("No item is selected")

        item = next(
            (item for item in section_data["items"] if item["id"] == item_id),
            None,
        )

        if item is None:
            raise ValueError(f"Selected item does not exist: {item_id}")

        current_version = next(
            (version for version in item["versions"] if version["version"] == item["current_version"]),
            None,
        )

        if current_version is not None and current_version["approved"]:
            raise ValueError("Cannot modify an approved item")

        history = deepcopy(
            current_version["history"] if current_version else [],
        )

        result = await self.agent.run(
            {
                "task_id": task_id,
                "section": section.value,
                "item_id": item_id,
                "message": message,
                "content": deepcopy(
                    current_version["data"] if current_version else {},
                ),
                "history": history,
            },
        )

        new_data = result["final"]
        new_history = result["messages"]

        if not isinstance(new_data, dict):
            raise TypeError("Agent final response must be a dictionary")

        if not isinstance(new_history, list):
            raise TypeError("Agent messages must be a list")

        version_number = item["current_version"] + 1

        new_version = {
            "version": version_number,
            "data": deepcopy(new_data),
            "history": deepcopy(new_history),
            "approved": False,
        }

        item["versions"].append(new_version)
        item["current_version"] = version_number
        section_data["current_item_id"] = item_id

        await self.repository.save(task_id, section, section_data)

        self.writer.write(
            json.dumps(
                {
                    "type": TaskResponseTypes.LOG,
                    "data": {
                        "message": (f"Created version {version_number} for item: {item_id}"),
                    },
                },
                ensure_ascii=False,
            ).encode()
            + b"\n",
        )
        await self.writer.drain()

        return {
            "task_id": task_id,
            "section": section.value,
            "item_id": item_id,
            "item": deepcopy(item),
            "version": deepcopy(new_version),
        }


class SelectItemCommand:
    def __init__(
        self,
        repository: TaskSectionRepository,
        writer: Writer,
    ) -> None:
        self.repository = repository
        self.writer = writer

    async def execute(self, inputs: dict) -> dict:
        task_id = inputs["task_id"]
        item_id = inputs["item_id"]

        self.writer.write(
            json.dumps(
                {
                    "type": TaskResponseTypes.LOG,
                    "data": {"message": f"Selecting item: {item_id}"},
                },
                ensure_ascii=False,
            ).encode()
            + b"\n",
        )
        await self.writer.drain()

        for section in TaskSections:
            if section == TaskSections.ID:
                continue

            section_data = await self.repository.get(task_id, section)

            if section_data is None:
                continue

            section_data = deepcopy(section_data)

            item = next(
                (item for item in section_data["items"] if item["id"] == item_id),
                None,
            )

            if item is None:
                continue

            section_data["current_item_id"] = item_id

            await self.repository.save(task_id, section, section_data)

            self.writer.write(
                json.dumps(
                    {
                        "type": TaskResponseTypes.LOG,
                        "data": {"message": f"Selected item: {item_id}"},
                    },
                    ensure_ascii=False,
                ).encode()
                + b"\n",
            )
            await self.writer.drain()

            return {
                "task_id": task_id,
                "section": section.value,
                "item_id": item_id,
                "item": deepcopy(item),
            }

        raise ValueError(f"Item does not exist: {item_id}")


class ApproveItemCommand:
    def __init__(
        self,
        repository: TaskSectionRepository,
        writer: Writer,
    ) -> None:
        self.repository = repository
        self.writer = writer

    async def execute(self, inputs: dict) -> dict:
        task_id = inputs["task_id"]
        item_id = inputs["item_id"]

        self.writer.write(
            json.dumps(
                {
                    "type": TaskResponseTypes.LOG,
                    "data": {"message": f"Approving item: {item_id}"},
                },
                ensure_ascii=False,
            ).encode()
            + b"\n",
        )
        await self.writer.drain()

        for section in TaskSections:
            if section == TaskSections.ID:
                continue

            section_data = await self.repository.get(task_id, section)

            if section_data is None:
                continue

            section_data = deepcopy(section_data)

            item = next(
                (item for item in section_data["items"] if item["id"] == item_id),
                None,
            )

            if item is None:
                continue

            current_version = next(
                (version for version in item["versions"] if version["version"] == item["current_version"]),
                None,
            )

            if current_version is None:
                raise ValueError("Cannot approve an item without a version")

            current_version["approved"] = True

            await self.repository.save(task_id, section, section_data)

            self.writer.write(
                json.dumps(
                    {
                        "type": TaskResponseTypes.LOG,
                        "data": {"message": f"Approved item: {item_id}"},
                    },
                    ensure_ascii=False,
                ).encode()
                + b"\n",
            )
            await self.writer.drain()

            return {
                "task_id": task_id,
                "section": section.value,
                "item_id": item_id,
                "item": deepcopy(item),
                "version": deepcopy(current_version),
            }

        raise ValueError(f"Item does not exist: {item_id}")


class ApproveSectionCommand:
    def __init__(
        self,
        repository: TaskSectionRepository,
        writer: Writer,
    ) -> None:
        self.repository = repository
        self.writer = writer

    async def execute(self, inputs: dict) -> dict:
        task_id = inputs["task_id"]
        section = TaskSections(inputs["section"])

        self.writer.write(
            json.dumps(
                {
                    "type": TaskResponseTypes.LOG,
                    "data": {
                        "message": f"Approving section: {section.value}",
                    },
                },
                ensure_ascii=False,
            ).encode()
            + b"\n",
        )
        await self.writer.drain()

        section_data = await self.repository.get(task_id, section)

        if section_data is None:
            raise ValueError(f"Section does not exist: {section.value}")

        section_data = deepcopy(section_data)
        items = section_data["items"]

        if not items:
            raise ValueError("Cannot approve an empty section")

        for item in items:
            current_version = next(
                (version for version in item["versions"] if version["version"] == item["current_version"]),
                None,
            )

            if current_version is None or not current_version["approved"]:
                raise ValueError(f"Item is not approved: {item['id']}")

        section_data["approved"] = True

        await self.repository.save(task_id, section, section_data)

        self.writer.write(
            json.dumps(
                {
                    "type": TaskResponseTypes.LOG,
                    "data": {
                        "message": f"Approved section: {section.value}",
                    },
                },
                ensure_ascii=False,
            ).encode()
            + b"\n",
        )
        await self.writer.drain()

        return {
            "task_id": task_id,
            "section": section.value,
            "approved": True,
        }


class GetStateCommand:
    def __init__(
        self,
        repository: TaskSectionRepository,
        writer: Writer,
    ) -> None:
        self.repository = repository
        self.writer = writer

    async def execute(self, inputs: dict) -> dict:
        task_id = inputs["task_id"]

        self.writer.write(
            json.dumps(
                {
                    "type": TaskResponseTypes.LOG,
                    "data": {
                        "message": f"Getting build state: {task_id}",
                    },
                },
                ensure_ascii=False,
            ).encode()
            + b"\n",
        )
        await self.writer.drain()

        sections = {}

        for section in TaskSections:
            if section == TaskSections.ID:
                continue

            section_data = await self.repository.get(task_id, section)

            sections[section.value] = (
                deepcopy(section_data)
                if section_data is not None
                else {
                    "items": [],
                    "current_item_id": None,
                    "approved": False,
                }
            )

        self.writer.write(
            json.dumps(
                {
                    "type": TaskResponseTypes.LOG,
                    "data": {
                        "message": f"Retrieved build state: {task_id}",
                    },
                },
                ensure_ascii=False,
            ).encode()
            + b"\n",
        )
        await self.writer.drain()

        return {
            "task_id": task_id,
            "sections": sections,
        }


class BuildCommand:
    def __init__(
        self,
        repository: TaskSectionRepository,
        writer: Writer,
    ) -> None:
        self.repository = repository
        self.writer = writer

    async def execute(self, inputs: dict) -> dict:
        task_id = inputs["task_id"]

        self.writer.write(
            json.dumps(
                {
                    "type": TaskResponseTypes.LOG,
                    "data": {"message": f"Building task: {task_id}"},
                },
                ensure_ascii=False,
            ).encode()
            + b"\n",
        )
        await self.writer.drain()

        sections = {}

        for section in TaskSections:
            if section == TaskSections.ID:
                continue

            section_data = await self.repository.get(task_id, section)

            if section_data is None or not section_data["approved"]:
                raise ValueError(
                    f"Section is not approved: {section.value}",
                )

            items = []

            for item in section_data["items"]:
                current_version = next(
                    (version for version in item["versions"] if version["version"] == item["current_version"]),
                    None,
                )

                if current_version is None or not current_version["approved"]:
                    raise ValueError(f"Item is not approved: {item['id']}")

                items.append(deepcopy(current_version["data"]))

            if section in {TaskSections.GOAL, TaskSections.SEQUENCE}:
                if len(items) != 1:
                    raise ValueError(
                        f"Section must contain exactly one item: {section.value}",
                    )

                sections[section.value] = items[0]
            else:
                sections[section.value] = items

        task_sections = {
            TaskSections.ID.value: task_id,
            **sections,
        }

        self.writer.write(
            json.dumps(
                {
                    "type": TaskResponseTypes.LOG,
                    "data": {"message": f"Built task: {task_id}"},
                },
                ensure_ascii=False,
            ).encode()
            + b"\n",
        )
        await self.writer.drain()

        return {
            "task_id": task_id,
            "sections": task_sections,
        }


class PreviewCommand:
    def __init__(
        self,
        repository: TaskSectionRepository,
        writer: Writer,
    ) -> None:
        self.repository = repository
        self.writer = writer

    async def execute(self, inputs: dict) -> dict:
        task_id = inputs["task_id"]

        self.writer.write(
            json.dumps(
                {
                    "type": TaskResponseTypes.LOG,
                    "data": {
                        "message": f"Creating task preview: {task_id}",
                    },
                },
                ensure_ascii=False,
            ).encode()
            + b"\n",
        )
        await self.writer.drain()

        sections = {}

        for section in TaskSections:
            if section == TaskSections.ID:
                continue

            section_data = await self.repository.get(task_id, section)

            if section_data is None or not section_data["approved"]:
                raise ValueError(
                    f"Section is not approved: {section.value}",
                )

            items = []

            for item in section_data["items"]:
                current_version = next(
                    (version for version in item["versions"] if version["version"] == item["current_version"]),
                    None,
                )

                if current_version is None or not current_version["approved"]:
                    raise ValueError(f"Item is not approved: {item['id']}")

                items.append(deepcopy(current_version["data"]))

            if section in {TaskSections.GOAL, TaskSections.SEQUENCE}:
                if len(items) != 1:
                    raise ValueError(
                        f"Section must contain exactly one item: {section.value}",
                    )

                sections[section.value] = items[0]
            else:
                sections[section.value] = items

        task_sections = {
            TaskSections.ID.value: task_id,
            **sections,
        }

        markdown = [
            "# ID",
            "",
            task_sections["ID"],
            "",
            "# Goal",
            "",
            task_sections["Goal"]["description"],
            "",
            "# Participants",
        ]

        for participant in task_sections["Participants"]:
            markdown.extend(
                [
                    "",
                    f"## {participant['name']}",
                    "",
                    "### FQN",
                    "",
                    participant["fqn"],
                    "",
                    "### Role",
                    "",
                    participant["role"],
                    "",
                    "### Interface",
                    "",
                    "```python",
                ],
            )

            interface = participant["interface"]
            interfaces = interface if isinstance(interface, list) else [interface]

            for index, item in enumerate(interfaces):
                signature_lines = item["signature"].splitlines()

                if index > 0 and interfaces[0]["signature"].startswith("class "):
                    signature_lines = [f"    {line}" if line else "" for line in signature_lines]

                indentation = len(signature_lines[0]) - len(
                    signature_lines[0].lstrip(),
                )
                body_indentation = " " * (indentation + 4)

                markdown.extend(signature_lines)
                markdown.append(f'{body_indentation}"""Description:')

                markdown.extend(f"{body_indentation}{line}" for line in item["description"].splitlines())

                if item["steps"]:
                    markdown.extend(
                        [
                            "",
                            f"{body_indentation}Steps:",
                            *[f"{body_indentation}- {step}" for step in item["steps"]],
                        ],
                    )

                if item["returns"] is not None:
                    markdown.extend(
                        [
                            "",
                            f"{body_indentation}Returns:",
                            *[f"{body_indentation}{line}" for line in str(item["returns"]).splitlines()],
                        ],
                    )

                markdown.append(f'{body_indentation}"""')

            markdown.append("```")

        markdown.extend(
            [
                "",
                "# Sequence",
                "",
                "```mermaid",
                task_sections["Sequence"],
                "```",
                "",
                "# Gherkins",
            ],
        )

        for scenario in task_sections["Gherkins"]:
            when = scenario["when"]
            when_items = when if isinstance(when, list) else [when]

            markdown.extend(
                [
                    "",
                    f"## Scenario: {scenario['name']}",
                    "",
                    "### FQNs",
                    "",
                    *[f"- {fqn}" for fqn in scenario["fqns"]],
                    "",
                    "### Gherkin",
                    "",
                    "```gherkin",
                    *[f"Given {item}" for item in scenario["given"]],
                    *[f"When {item}" for item in when_items],
                    *[f"Then {item}" for item in scenario["then"]],
                    "```",
                ],
            )

        content = "\n".join(markdown) + "\n"

        self.writer.write(
            json.dumps(
                {
                    "type": TaskResponseTypes.LOG,
                    "data": {
                        "message": f"Created task preview: {task_id}",
                    },
                },
                ensure_ascii=False,
            ).encode()
            + b"\n",
        )
        await self.writer.drain()

        return {
            "task_id": task_id,
            "content": content,
        }


class SaveCommand:
    def __init__(
        self,
        repository: TaskSectionRepository,
        task_repository: TaskRepository,
        writer: Writer,
    ) -> None:
        self.repository = repository
        self.task_repository = task_repository
        self.writer = writer

    async def execute(self, inputs: dict) -> dict:
        task_id = inputs["task_id"]

        self.writer.write(
            json.dumps(
                {
                    "type": TaskResponseTypes.LOG,
                    "data": {"message": f"Saving task: {task_id}"},
                },
                ensure_ascii=False,
            ).encode()
            + b"\n",
        )
        await self.writer.drain()

        sections = {}

        for section in TaskSections:
            if section == TaskSections.ID:
                continue

            section_data = await self.repository.get(task_id, section)

            if section_data is None or not section_data["approved"]:
                raise ValueError(
                    f"Section is not approved: {section.value}",
                )

            items = []

            for item in section_data["items"]:
                current_version = next(
                    (version for version in item["versions"] if version["version"] == item["current_version"]),
                    None,
                )

                if current_version is None or not current_version["approved"]:
                    raise ValueError(f"Item is not approved: {item['id']}")

                items.append(deepcopy(current_version["data"]))

            if section in {TaskSections.GOAL, TaskSections.SEQUENCE}:
                if len(items) != 1:
                    raise ValueError(
                        f"Section must contain exactly one item: {section.value}",
                    )

                sections[section.value] = items[0]
            else:
                sections[section.value] = items

        task_sections = {
            TaskSections.ID.value: task_id,
            **sections,
        }

        markdown = [
            "# ID",
            "",
            task_sections["ID"],
            "",
            "# Goal",
            "",
            task_sections["Goal"]["description"],
            "",
            "# Participants",
        ]

        for participant in task_sections["Participants"]:
            markdown.extend(
                [
                    "",
                    f"## {participant['name']}",
                    "",
                    "### FQN",
                    "",
                    participant["fqn"],
                    "",
                    "### Role",
                    "",
                    participant["role"],
                    "",
                    "### Interface",
                    "",
                    "```python",
                ],
            )

            interface = participant["interface"]
            interfaces = interface if isinstance(interface, list) else [interface]

            for index, item in enumerate(interfaces):
                signature_lines = item["signature"].splitlines()

                if index > 0 and interfaces[0]["signature"].startswith("class "):
                    signature_lines = [f"    {line}" if line else "" for line in signature_lines]

                indentation = len(signature_lines[0]) - len(
                    signature_lines[0].lstrip(),
                )
                body_indentation = " " * (indentation + 4)

                markdown.extend(signature_lines)
                markdown.append(f'{body_indentation}"""Description:')

                markdown.extend(f"{body_indentation}{line}" for line in item["description"].splitlines())

                if item["steps"]:
                    markdown.extend(
                        [
                            "",
                            f"{body_indentation}Steps:",
                            *[f"{body_indentation}- {step}" for step in item["steps"]],
                        ],
                    )

                if item["returns"] is not None:
                    markdown.extend(
                        [
                            "",
                            f"{body_indentation}Returns:",
                            *[f"{body_indentation}{line}" for line in str(item["returns"]).splitlines()],
                        ],
                    )

                markdown.append(f'{body_indentation}"""')

            markdown.append("```")

        markdown.extend(
            [
                "",
                "# Sequence",
                "",
                "```mermaid",
                task_sections["Sequence"],
                "```",
                "",
                "# Gherkins",
            ],
        )

        for scenario in task_sections["Gherkins"]:
            when = scenario["when"]
            when_items = when if isinstance(when, list) else [when]

            markdown.extend(
                [
                    "",
                    f"## Scenario: {scenario['name']}",
                    "",
                    "### FQNs",
                    "",
                    *[f"- {fqn}" for fqn in scenario["fqns"]],
                    "",
                    "### Gherkin",
                    "",
                    "```gherkin",
                    *[f"Given {item}" for item in scenario["given"]],
                    *[f"When {item}" for item in when_items],
                    *[f"Then {item}" for item in scenario["then"]],
                    "```",
                ],
            )

        content = "\n".join(markdown) + "\n"

        path = await self.task_repository.save(task_id, content)

        self.writer.write(
            json.dumps(
                {
                    "type": TaskResponseTypes.LOG,
                    "data": {"message": f"Saved task: {task_id}"},
                },
                ensure_ascii=False,
            ).encode()
            + b"\n",
        )
        await self.writer.drain()

        return {
            "task_id": task_id,
            "path": str(path),
        }
