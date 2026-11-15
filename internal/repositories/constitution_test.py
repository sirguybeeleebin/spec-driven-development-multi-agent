from __future__ import annotations

from pathlib import Path

import pytest

from internal.repositories.constitution import ConstitutionRepository


@pytest.mark.asyncio
async def test_get_returns_constitution_content(tmp_path: Path) -> None:
    content = "# Constitution\n\nFollow clean architecture."

    (tmp_path / "AGENT.md").write_text(
        content,
        encoding="utf-8",
    )

    repository = ConstitutionRepository(root=tmp_path)

    result = await repository.get()

    assert result == content


@pytest.mark.asyncio
async def test_get_reads_updated_constitution_content(
    tmp_path: Path,
) -> None:
    path = tmp_path / "AGENT.md"
    path.write_text("Initial constitution.", encoding="utf-8")

    repository = ConstitutionRepository(root=tmp_path)

    assert await repository.get() == "Initial constitution."

    updated_content = "Updated constitution."
    path.write_text(updated_content, encoding="utf-8")

    assert await repository.get() == updated_content


@pytest.mark.asyncio
async def test_get_raises_when_constitution_file_does_not_exist(
    tmp_path: Path,
) -> None:
    repository = ConstitutionRepository(root=tmp_path)

    with pytest.raises(FileNotFoundError):
        await repository.get()


@pytest.mark.asyncio
async def test_repository_uses_agent_md_in_root(
    tmp_path: Path,
) -> None:
    repository = ConstitutionRepository(root=tmp_path)

    assert repository.path == tmp_path / "AGENT.md"
