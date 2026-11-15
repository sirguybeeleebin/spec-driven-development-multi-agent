from pathlib import Path

import pytest

from repositories.constitution import ConstitutionRepository


def test_init_sets_constitution_path(tmp_path: Path) -> None:
    repository = ConstitutionRepository(tmp_path)

    assert repository.path == tmp_path / "AGENT.md"


def test_get_returns_file_content(tmp_path: Path) -> None:
    (tmp_path / "AGENT.md").write_text(
        "# Project Constitution\n\nFollow clean architecture.",
        encoding="utf-8",
    )
    repository = ConstitutionRepository(tmp_path)

    result = __import__("asyncio").run(repository.get())

    assert result == ("# Project Constitution\n\nFollow clean architecture.")


def test_get_reads_utf8_content(tmp_path: Path) -> None:
    (tmp_path / "AGENT.md").write_text(
        "# Конституция проекта\n\nСледовать принципам SOLID.",
        encoding="utf-8",
    )
    repository = ConstitutionRepository(tmp_path)

    result = __import__("asyncio").run(repository.get())

    assert result == ("# Конституция проекта\n\nСледовать принципам SOLID.")


def test_get_raises_file_not_found_error(tmp_path: Path) -> None:
    repository = ConstitutionRepository(tmp_path)

    with pytest.raises(FileNotFoundError):
        __import__("asyncio").run(repository.get())


def test_get_raises_is_a_directory_error(tmp_path: Path) -> None:
    (tmp_path / "AGENT.md").mkdir()
    repository = ConstitutionRepository(tmp_path)

    with pytest.raises(IsADirectoryError):
        __import__("asyncio").run(repository.get())
