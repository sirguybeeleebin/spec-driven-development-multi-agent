from __future__ import annotations

from pathlib import Path

import pytest

from internal.models import Tools
from internal.tools.read import ReadTool


def create_tool(root: Path) -> ReadTool:
    return ReadTool(root=root)


def test_name(tmp_path: Path) -> None:
    tool = create_tool(tmp_path)

    assert tool.name == Tools.READ


def test_get_openai_schema(tmp_path: Path) -> None:
    tool = create_tool(tmp_path)

    schema = tool.get_openai_schema()

    assert schema == {
        "type": "function",
        "function": {
            "name": Tools.READ,
            "description": "Read a file from the workspace. Returns the full content.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Workspace-relative file path.",
                    },
                },
                "required": ["path"],
            },
        },
    }


@pytest.mark.asyncio
async def test_execute_reads_file(tmp_path: Path) -> None:
    path = tmp_path / "example.txt"
    path.write_text("Hello, world!", encoding="utf-8")
    tool = create_tool(tmp_path)

    result = await tool.execute({"path": "example.txt"})

    assert result == {
        "ok": True,
        "path": "example.txt",
        "content": "Hello, world!",
    }


@pytest.mark.asyncio
async def test_execute_reads_empty_file(tmp_path: Path) -> None:
    (tmp_path / "empty.txt").write_text("", encoding="utf-8")
    tool = create_tool(tmp_path)

    result = await tool.execute({"path": "empty.txt"})

    assert result["content"] == ""


@pytest.mark.asyncio
async def test_execute_reads_multiline_file(tmp_path: Path) -> None:
    content = "first line\nsecond line\nthird line\n"
    (tmp_path / "example.txt").write_text(content, encoding="utf-8")
    tool = create_tool(tmp_path)

    result = await tool.execute({"path": "example.txt"})

    assert result["content"] == content


@pytest.mark.asyncio
async def test_execute_reads_unicode_content(tmp_path: Path) -> None:
    content = "Привет, мир! こんにちは"
    (tmp_path / "example.txt").write_text(content, encoding="utf-8")
    tool = create_tool(tmp_path)

    result = await tool.execute({"path": "example.txt"})

    assert result["content"] == content


@pytest.mark.asyncio
async def test_execute_reads_nested_file(tmp_path: Path) -> None:
    path = tmp_path / "src" / "internal" / "example.py"
    path.parent.mkdir(parents=True)
    path.write_text("print('hello')", encoding="utf-8")
    tool = create_tool(tmp_path)

    result = await tool.execute({"path": "src/internal/example.py"})

    assert result["content"] == "print('hello')"
    assert result["path"] == "src/internal/example.py"


@pytest.mark.asyncio
async def test_execute_preserves_relative_path_in_result(
    tmp_path: Path,
) -> None:
    (tmp_path / "example.txt").write_text("content", encoding="utf-8")
    tool = create_tool(tmp_path)

    result = await tool.execute({"path": "./example.txt"})

    assert result["path"] == "./example.txt"


@pytest.mark.asyncio
async def test_execute_rejects_parent_directory_traversal(
    tmp_path: Path,
) -> None:
    tool = create_tool(tmp_path)

    with pytest.raises(ValueError, match="path must be inside workspace"):
        await tool.execute({"path": "../outside.txt"})


@pytest.mark.asyncio
async def test_execute_rejects_absolute_path_outside_workspace(
    tmp_path: Path,
) -> None:
    tool = create_tool(tmp_path)
    outside = tmp_path.parent / "outside.txt"

    with pytest.raises(ValueError, match="path must be inside workspace"):
        await tool.execute({"path": str(outside)})


@pytest.mark.asyncio
async def test_execute_allows_absolute_path_inside_workspace(
    tmp_path: Path,
) -> None:
    path = tmp_path / "example.txt"
    path.write_text("content", encoding="utf-8")
    tool = create_tool(tmp_path)

    result = await tool.execute({"path": str(path)})

    assert result["content"] == "content"


@pytest.mark.asyncio
async def test_execute_rejects_symlink_outside_workspace(
    tmp_path: Path,
) -> None:
    outside = tmp_path.parent / f"{tmp_path.name}_outside.txt"
    outside.write_text("secret", encoding="utf-8")
    link = tmp_path / "link.txt"

    try:
        link.symlink_to(outside)
    except OSError:
        outside.unlink(missing_ok=True)
        pytest.skip("Symlinks are not supported")

    tool = create_tool(tmp_path)

    try:
        with pytest.raises(
            ValueError,
            match="path must be inside workspace",
        ):
            await tool.execute({"path": "link.txt"})
    finally:
        outside.unlink(missing_ok=True)


@pytest.mark.asyncio
async def test_execute_allows_symlink_inside_workspace(
    tmp_path: Path,
) -> None:
    target = tmp_path / "target.txt"
    target.write_text("content", encoding="utf-8")
    link = tmp_path / "link.txt"

    try:
        link.symlink_to(target)
    except OSError:
        pytest.skip("Symlinks are not supported")

    tool = create_tool(tmp_path)

    result = await tool.execute({"path": "link.txt"})

    assert result["content"] == "content"


@pytest.mark.asyncio
async def test_execute_propagates_missing_file_error(
    tmp_path: Path,
) -> None:
    tool = create_tool(tmp_path)

    with pytest.raises(FileNotFoundError):
        await tool.execute({"path": "missing.txt"})


@pytest.mark.asyncio
async def test_execute_propagates_missing_path_error(
    tmp_path: Path,
) -> None:
    tool = create_tool(tmp_path)

    with pytest.raises(KeyError, match="path"):
        await tool.execute({})


@pytest.mark.asyncio
async def test_execute_propagates_directory_read_error(
    tmp_path: Path,
) -> None:
    directory = tmp_path / "directory"
    directory.mkdir()
    tool = create_tool(tmp_path)

    with pytest.raises(OSError):
        await tool.execute({"path": "directory"})
