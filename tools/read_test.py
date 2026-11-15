from pathlib import Path

import pytest

from models import Tools
from tools.read import ReadTool


def test_init_resolves_root(tmp_path: Path):
    tool = ReadTool(root=tmp_path / "workspace" / "..")

    assert tool._root == tmp_path.resolve()


def test_name_returns_read_tool_name(tmp_path: Path):
    tool = ReadTool(root=tmp_path)

    assert tool.name == Tools.READ


def test_get_openai_schema(tmp_path: Path):
    tool = ReadTool(root=tmp_path)

    assert tool.get_openai_schema() == {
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
async def test_execute_reads_file(tmp_path: Path):
    target = tmp_path / "main.py"
    target.write_text("print('hello')\n", encoding="utf-8")

    tool = ReadTool(root=tmp_path)

    result = await tool.execute({"path": "main.py"})

    assert result == {
        "ok": True,
        "path": "main.py",
        "content": "print('hello')\n",
    }


@pytest.mark.asyncio
async def test_execute_reads_file_from_nested_directory(tmp_path: Path):
    target = tmp_path / "src" / "app" / "main.py"
    target.parent.mkdir(parents=True)
    target.write_text("def main():\n    pass\n", encoding="utf-8")

    tool = ReadTool(root=tmp_path)

    result = await tool.execute({"path": "src/app/main.py"})

    assert result == {
        "ok": True,
        "path": "src/app/main.py",
        "content": "def main():\n    pass\n",
    }


@pytest.mark.asyncio
async def test_execute_reads_empty_file(tmp_path: Path):
    target = tmp_path / "empty.txt"
    target.write_text("", encoding="utf-8")

    tool = ReadTool(root=tmp_path)

    result = await tool.execute({"path": "empty.txt"})

    assert result == {
        "ok": True,
        "path": "empty.txt",
        "content": "",
    }


@pytest.mark.asyncio
async def test_execute_reads_unicode_content(tmp_path: Path):
    target = tmp_path / "messages.txt"
    target.write_text("Привет, мир! 🚀", encoding="utf-8")

    tool = ReadTool(root=tmp_path)

    result = await tool.execute({"path": "messages.txt"})

    assert result["content"] == "Привет, мир! 🚀"


@pytest.mark.asyncio
async def test_execute_preserves_whitespace_and_line_endings(tmp_path: Path):
    content = "  first line  \n\n\tsecond line\n"
    target = tmp_path / "content.txt"
    target.write_text(content, encoding="utf-8")

    tool = ReadTool(root=tmp_path)

    result = await tool.execute({"path": "content.txt"})

    assert result["content"] == content


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "path",
    [
        "../outside.txt",
        "../../outside.txt",
        "/tmp/outside.txt",
    ],
)
async def test_execute_rejects_paths_outside_workspace(
    tmp_path: Path,
    path: str,
):
    tool = ReadTool(root=tmp_path)

    with pytest.raises(ValueError, match="path must be inside workspace"):
        await tool.execute({"path": path})


@pytest.mark.asyncio
async def test_execute_rejects_symlink_to_file_outside_workspace(
    tmp_path: Path,
):
    root = tmp_path / "workspace"
    root.mkdir()

    outside = tmp_path / "outside"
    outside.mkdir()

    target = outside / "file.txt"
    target.write_text("secret", encoding="utf-8")

    (root / "link.txt").symlink_to(target)

    tool = ReadTool(root=root)

    with pytest.raises(ValueError, match="path must be inside workspace"):
        await tool.execute({"path": "link.txt"})


@pytest.mark.asyncio
async def test_execute_rejects_symlinked_parent_outside_workspace(
    tmp_path: Path,
):
    root = tmp_path / "workspace"
    root.mkdir()

    outside = tmp_path / "outside"
    outside.mkdir()

    target = outside / "file.txt"
    target.write_text("secret", encoding="utf-8")

    (root / "external").symlink_to(outside, target_is_directory=True)

    tool = ReadTool(root=root)

    with pytest.raises(ValueError, match="path must be inside workspace"):
        await tool.execute({"path": "external/file.txt"})


@pytest.mark.asyncio
async def test_execute_propagates_file_not_found_error(tmp_path: Path):
    tool = ReadTool(root=tmp_path)

    with pytest.raises(FileNotFoundError):
        await tool.execute({"path": "missing.txt"})


@pytest.mark.asyncio
async def test_execute_propagates_directory_read_error(tmp_path: Path):
    (tmp_path / "directory").mkdir()

    tool = ReadTool(root=tmp_path)

    with pytest.raises(IsADirectoryError):
        await tool.execute({"path": "directory"})


@pytest.mark.asyncio
async def test_execute_returns_original_relative_path(tmp_path: Path):
    target = tmp_path / "main.py"
    target.write_text("content", encoding="utf-8")

    tool = ReadTool(root=tmp_path)

    result = await tool.execute({"path": "./main.py"})

    assert result["path"] == "./main.py"
    assert result["content"] == "content"
