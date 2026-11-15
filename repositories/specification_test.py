import asyncio
import json
from pathlib import Path

import pytest

from repositories.specification import SpecificationRepository


def test_init_sets_root(tmp_path: Path) -> None:
    repository = SpecificationRepository(tmp_path)

    assert repository.root == tmp_path / "data" / "specifications"


def test_get_returns_none_when_specification_does_not_exist(
    tmp_path: Path,
) -> None:
    repository = SpecificationRepository(tmp_path)

    assert asyncio.run(repository.get("auth")) is None


def test_save_creates_directories(tmp_path: Path) -> None:
    repository = SpecificationRepository(tmp_path)

    asyncio.run(repository.save("auth", {"name": "Auth Service"}))

    assert repository.root.is_dir()
    assert (repository.root / "auth.json").is_file()


def test_save_writes_specification_as_json(
    tmp_path: Path,
) -> None:
    repository = SpecificationRepository(tmp_path)
    specification = {
        "name": "Auth Service",
        "goal": "Implement authentication",
    }

    asyncio.run(repository.save("auth", specification))

    path = repository.root / "auth.json"

    assert json.loads(path.read_text(encoding="utf-8")) == specification


def test_save_uses_utf8_encoding(tmp_path: Path) -> None:
    repository = SpecificationRepository(tmp_path)
    specification = {
        "name": "Сервис авторизации",
        "description": "Аутентификация пользователей",
    }

    asyncio.run(repository.save("auth", specification))

    content = (repository.root / "auth.json").read_text(
        encoding="utf-8",
    )

    assert "Сервис авторизации" in content
    assert json.loads(content) == specification


def test_save_formats_json_with_indentation(
    tmp_path: Path,
) -> None:
    repository = SpecificationRepository(tmp_path)
    specification = {
        "name": "Auth Service",
        "participants": [
            {"fqn": "services.auth.AuthService"},
        ],
    }

    asyncio.run(repository.save("auth", specification))

    content = (repository.root / "auth.json").read_text(
        encoding="utf-8",
    )

    assert content == json.dumps(
        specification,
        ensure_ascii=False,
        indent=2,
    )


def test_save_replaces_existing_specification(
    tmp_path: Path,
) -> None:
    repository = SpecificationRepository(tmp_path)

    asyncio.run(
        repository.save(
            "auth",
            {"name": "Old Auth Service"},
        ),
    )
    asyncio.run(
        repository.save(
            "auth",
            {"name": "New Auth Service"},
        ),
    )

    assert asyncio.run(repository.get("auth")) == {
        "name": "New Auth Service",
    }


def test_get_returns_saved_specification(
    tmp_path: Path,
) -> None:
    repository = SpecificationRepository(tmp_path)
    specification = {
        "name": "Auth Service",
        "goal": "Implement authentication",
        "participants": [
            {
                "fqn": "services.auth.AuthService",
                "role": "target",
            },
        ],
    }

    asyncio.run(repository.save("auth", specification))

    assert asyncio.run(repository.get("auth")) == specification


def test_get_returns_nested_specification(
    tmp_path: Path,
) -> None:
    repository = SpecificationRepository(tmp_path)
    specification = {
        "name": "Auth Service",
        "children": [
            {
                "type": "component",
                "name": "AuthService",
                "children": [
                    {
                        "type": "interface",
                        "name": "authenticate",
                    },
                ],
            },
        ],
    }

    asyncio.run(repository.save("auth", specification))

    assert asyncio.run(repository.get("auth")) == specification


def test_get_raises_json_decode_error(
    tmp_path: Path,
) -> None:
    repository = SpecificationRepository(tmp_path)
    repository.root.mkdir(parents=True)

    (repository.root / "auth.json").write_text(
        "{invalid json}",
        encoding="utf-8",
    )

    with pytest.raises(json.JSONDecodeError):
        asyncio.run(repository.get("auth"))


def test_save_removes_temporary_file(
    tmp_path: Path,
) -> None:
    repository = SpecificationRepository(tmp_path)

    asyncio.run(
        repository.save(
            "auth",
            {"name": "Auth Service"},
        ),
    )

    assert not (repository.root / "auth.tmp").exists()


def test_save_does_not_create_temporary_file_after_success(
    tmp_path: Path,
) -> None:
    repository = SpecificationRepository(tmp_path)

    asyncio.run(
        repository.save(
            "auth",
            {"name": "Auth Service"},
        ),
    )

    assert sorted(path.name for path in repository.root.iterdir()) == [
        "auth.json",
    ]


def test_get_reads_independently_created_json_file(
    tmp_path: Path,
) -> None:
    repository = SpecificationRepository(tmp_path)
    repository.root.mkdir(parents=True)

    specification = {
        "name": "Auth Service",
        "goal": "Implement authentication",
    }

    (repository.root / "auth.json").write_text(
        json.dumps(specification),
        encoding="utf-8",
    )

    assert asyncio.run(repository.get("auth")) == specification
