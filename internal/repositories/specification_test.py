from __future__ import annotations

import json
from pathlib import Path

import pytest

from internal.repositories.specification import SpecificationRepository


@pytest.fixture
def repository(tmp_path: Path) -> SpecificationRepository:
    return SpecificationRepository(tmp_path)


@pytest.fixture
def specification() -> dict:
    return {
        "id": "user-management",
        "type": "SpecificationContainer",
        "name": "User Management",
        "children": [
            {
                "id": "goal",
                "type": "Goal",
                "name": "Goal",
                "value": "Implement user management.",
                "approved": True,
                "messages": [],
            },
        ],
    }


async def test_list_returns_empty_list(
    repository: SpecificationRepository,
) -> None:
    assert await repository.list() == []
    assert repository.root.is_dir()


async def test_list_returns_specifications_sorted_by_filename(
    repository: SpecificationRepository,
    specification: dict,
) -> None:
    repository.root.mkdir(parents=True)

    first = {
        **specification,
        "id": "first",
    }
    second = {
        **specification,
        "id": "second",
    }

    (repository.root / "second.json").write_text(
        json.dumps(second),
        encoding="utf-8",
    )
    (repository.root / "first.json").write_text(
        json.dumps(first),
        encoding="utf-8",
    )

    result = await repository.list()

    assert result == [first, second]


async def test_get_returns_specification(
    repository: SpecificationRepository,
    specification: dict,
) -> None:
    repository.root.mkdir(parents=True)

    path = repository.root / "user-management.json"
    path.write_text(
        json.dumps(specification),
        encoding="utf-8",
    )

    result = await repository.get("user-management")

    assert result == specification


async def test_get_raises_when_specification_does_not_exist(
    repository: SpecificationRepository,
) -> None:
    with pytest.raises(
        ValueError,
        match="Specification not found: missing",
    ):
        await repository.get("missing")


async def test_save_creates_directory_and_file(
    repository: SpecificationRepository,
    specification: dict,
) -> None:
    await repository.save("user-management", specification)

    path = repository.root / "user-management.json"

    assert path.is_file()
    assert json.loads(path.read_text(encoding="utf-8")) == specification


async def test_save_preserves_unicode(
    repository: SpecificationRepository,
) -> None:
    specification = {
        "id": "user-management",
        "name": "Управление пользователями",
        "value": "Создать пользователя",
    }

    await repository.save("user-management", specification)

    path = repository.root / "user-management.json"

    assert "Управление пользователями" in path.read_text(
        encoding="utf-8",
    )
    assert await repository.get("user-management") == specification


async def test_save_overwrites_existing_specification(
    repository: SpecificationRepository,
    specification: dict,
) -> None:
    await repository.save("user-management", specification)

    updated_specification = {
        **specification,
        "name": "Updated User Management",
    }

    await repository.save(
        "user-management",
        updated_specification,
    )

    assert await repository.get("user-management") == updated_specification


async def test_save_removes_temporary_file(
    repository: SpecificationRepository,
    specification: dict,
) -> None:
    await repository.save("user-management", specification)

    assert not (repository.root / "user-management.tmp").exists()


async def test_delete_removes_specification(
    repository: SpecificationRepository,
    specification: dict,
) -> None:
    await repository.save("user-management", specification)

    await repository.delete("user-management")

    assert not (repository.root / "user-management.json").exists()


async def test_delete_raises_when_specification_does_not_exist(
    repository: SpecificationRepository,
) -> None:
    with pytest.raises(
        ValueError,
        match="Specification not found: missing",
    ):
        await repository.delete("missing")
