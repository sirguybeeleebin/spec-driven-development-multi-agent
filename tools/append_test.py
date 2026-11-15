from pathlib import Path

import pytest

from models import Tools
from tools.append import AppendTool


def test_init_resolves_root(tmp_path: Path):
    root = tmp_path / "workspace"
    root.mkdir()

    tool = AppendTool(root=root / ".." / "workspace")

    assert tool._root == root.resolve()


def test_name_returns_append_tool_name(tmp_path: Path):
    tool = AppendTool(root=tmp_path)

    assert tool.name == Tools.APPEND


def test_get_openai_schema():
    tool = AppendTool(root=Path.cwd())

    assert tool.get_openai_schema() == {
        "type": "function",
        "function": {
            "name": Tools.APPEND,
            "description": (
                "Append a content block to a workspace file. "
                "Creates the file and parent directories if they do not exist. "
                "Use this tool to add new content to existing files or create "
                "files incrementally. Each call appends one block. "
                "Automatically inserts a newline between consecutive blocks "
                "when the existing file does not end with one."
            ),
            "strict": True,
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": (
                            "Path to the target file relative to the workspace root. "
                            "For example: 'src/main.py' or 'tests/test_main.py'."
                        ),
                    },
                    "content": {
                        "type": "string",
                        "description": (
                            "Text content to append to the target file. "
                            "Preserve the required file formatting and syntax."
                        ),
                    },
                },
                "required": ["path", "content"],
                "additionalProperties": False,
            },
        },
    }


@pytest.mark.asyncio
async def test_execute_creates_file(tmp_path: Path):
    tool = AppendTool(root=tmp_path)

    result = await tool.execute(
        {
            "path": "main.py",
            "content": "print('hello')",
        },
    )

    assert (tmp_path / "main.py").read_text(encoding="utf-8") == "print('hello')"
    assert result == {
        "ok": True,
        "path": "main.py",
        "chars": len("print('hello')"),
    }


@pytest.mark.asyncio
async def test_execute_creates_parent_directories(tmp_path: Path):
    tool = AppendTool(root=tmp_path)

    result = await tool.execute(
        {
            "path": "src/app/main.py",
            "content": "print('hello')",
        },
    )

    target = tmp_path / "src" / "app" / "main.py"

    assert target.is_file()
    assert target.read_text(encoding="utf-8") == "print('hello')"
    assert result["ok"] is True


@pytest.mark.asyncio
async def test_execute_appends_to_existing_file_with_trailing_newline(
    tmp_path: Path,
):
    target = tmp_path / "main.py"
    target.write_text("first\n", encoding="utf-8")

    tool = AppendTool(root=tmp_path)

    result = await tool.execute(
        {
            "path": "main.py",
            "content": "second\n",
        },
    )

    assert target.read_text(encoding="utf-8") == "first\nsecond\n"
    assert result["chars"] == len("second\n")


@pytest.mark.asyncio
async def test_execute_inserts_newline_when_existing_file_has_no_trailing_newline(
    tmp_path: Path,
):
    target = tmp_path / "main.py"
    target.write_text("first", encoding="utf-8")

    tool = AppendTool(root=tmp_path)

    result = await tool.execute(
        {
            "path": "main.py",
            "content": "second",
        },
    )

    assert target.read_text(encoding="utf-8") == "first\nsecond"
    assert result["chars"] == len("\nsecond")


@pytest.mark.asyncio
async def test_execute_does_not_insert_newline_for_empty_file(tmp_path: Path):
    target = tmp_path / "main.py"
    target.write_text("", encoding="utf-8")

    tool = AppendTool(root=tmp_path)

    result = await tool.execute(
        {
            "path": "main.py",
            "content": "first",
        },
    )

    assert target.read_text(encoding="utf-8") == "first"
    assert result["chars"] == len("first")


@pytest.mark.asyncio
async def test_execute_appends_multiple_blocks(tmp_path: Path):
    tool = AppendTool(root=tmp_path)

    await tool.execute({"path": "main.py", "content": "first"})
    await tool.execute({"path": "main.py", "content": "second"})
    await tool.execute({"path": "main.py", "content": "third"})

    assert (tmp_path / "main.py").read_text(encoding="utf-8") == ("first\nsecond\nthird")


@pytest.mark.asyncio
async def test_execute_preserves_unicode_content(tmp_path: Path):
    tool = AppendTool(root=tmp_path)

    result = await tool.execute(
        {
            "path": "messages.txt",
            "content": "Привет, мир! 🚀",
        },
    )

    assert (tmp_path / "messages.txt").read_text(encoding="utf-8") == ("Привет, мир! 🚀")
    assert result["chars"] == len("Привет, мир! 🚀")


@pytest.mark.asyncio
async def test_execute_accepts_empty_content(tmp_path: Path):
    tool = AppendTool(root=tmp_path)

    result = await tool.execute(
        {
            "path": "main.py",
            "content": "",
        },
    )

    assert (tmp_path / "main.py").read_text(encoding="utf-8") == ""
    assert result == {
        "ok": True,
        "path": "main.py",
        "chars": 0,
    }


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("path", "content"),
    [
        (None, "content"),
        (123, "content"),
        ("main.py", None),
        ("main.py", 123),
        ([], "content"),
        ("main.py", []),
    ],
)
async def test_execute_rejects_non_string_arguments(
    tmp_path: Path,
    path: object,
    content: object,
):
    tool = AppendTool(root=tmp_path)

    with pytest.raises(TypeError, match="'path' and 'content' must be strings"):
        await tool.execute(
            {
                "path": path,
                "content": content,
            },
        )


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
    tool = AppendTool(root=tmp_path)

    with pytest.raises(ValueError, match="Path must be workspace-relative"):
        await tool.execute(
            {
                "path": path,
                "content": "content",
            },
        )


@pytest.mark.asyncio
async def test_execute_rejects_symlink_to_file_outside_workspace(
    tmp_path: Path,
):
    root = tmp_path / "workspace"
    root.mkdir()

    outside = tmp_path / "outside"
    outside.mkdir()

    target = outside / "file.txt"
    target.write_text("original", encoding="utf-8")

    (root / "link.txt").symlink_to(target)

    tool = AppendTool(root=root)

    with pytest.raises(ValueError, match="Path must be workspace-relative"):
        await tool.execute(
            {
                "path": "link.txt",
                "content": "content",
            },
        )

    assert target.read_text(encoding="utf-8") == "original"


@pytest.mark.asyncio
async def test_execute_rejects_symlinked_parent_outside_workspace(
    tmp_path: Path,
):
    root = tmp_path / "workspace"
    root.mkdir()

    outside = tmp_path / "outside"
    outside.mkdir()

    (root / "external").symlink_to(outside, target_is_directory=True)

    tool = AppendTool(root=root)

    with pytest.raises(ValueError, match="Path must be workspace-relative"):
        await tool.execute(
            {
                "path": "external/file.txt",
                "content": "content",
            },
        )

    assert not (outside / "file.txt").exists()
