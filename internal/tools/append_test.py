import asyncio

import pytest

from internal.models import Tools
from internal.tools.append import AppendTool


def test_name_returns_append_tool_name(tmp_path):
    tool = AppendTool(root=tmp_path)

    assert tool.name == Tools.APPEND


def test_get_openai_schema_returns_valid_schema(tmp_path):
    tool = AppendTool(root=tmp_path)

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


def test_execute_creates_file(tmp_path):
    tool = AppendTool(root=tmp_path)

    result = asyncio.run(tool.execute({"path": "main.py", "content": "print('hello')"}))

    assert (tmp_path / "main.py").read_text(encoding="utf-8") == "print('hello')"
    assert result == {
        "ok": True,
        "path": "main.py",
        "chars": len("print('hello')"),
    }


def test_execute_creates_parent_directories(tmp_path):
    tool = AppendTool(root=tmp_path)

    result = asyncio.run(
        tool.execute(
            {
                "path": "src/services/main.py",
                "content": "print('hello')",
            }
        )
    )

    assert (tmp_path / "src" / "services" / "main.py").read_text(encoding="utf-8") == "print('hello')"
    assert result["ok"] is True


def test_execute_appends_content_when_existing_file_ends_with_newline(tmp_path):
    tool = AppendTool(root=tmp_path)
    path = tmp_path / "main.py"
    path.write_text("first\n", encoding="utf-8")

    result = asyncio.run(tool.execute({"path": "main.py", "content": "second"}))

    assert path.read_text(encoding="utf-8") == "first\nsecond"
    assert result == {
        "ok": True,
        "path": "main.py",
        "chars": len("second"),
    }


def test_execute_inserts_newline_when_existing_file_has_no_trailing_newline(
    tmp_path,
):
    tool = AppendTool(root=tmp_path)
    path = tmp_path / "main.py"
    path.write_text("first", encoding="utf-8")

    result = asyncio.run(tool.execute({"path": "main.py", "content": "second"}))

    assert path.read_text(encoding="utf-8") == "first\nsecond"
    assert result == {
        "ok": True,
        "path": "main.py",
        "chars": len("\nsecond"),
    }


def test_execute_appends_to_empty_file_without_inserting_newline(tmp_path):
    tool = AppendTool(root=tmp_path)
    path = tmp_path / "main.py"
    path.touch()

    result = asyncio.run(tool.execute({"path": "main.py", "content": "content"}))

    assert path.read_text(encoding="utf-8") == "content"
    assert result["chars"] == len("content")


def test_execute_appends_multiple_blocks(tmp_path):
    tool = AppendTool(root=tmp_path)

    asyncio.run(tool.execute({"path": "main.py", "content": "first"}))
    asyncio.run(tool.execute({"path": "main.py", "content": "second"}))
    result = asyncio.run(tool.execute({"path": "main.py", "content": "third"}))

    assert (tmp_path / "main.py").read_text(encoding="utf-8") == ("first\nsecond\nthird")
    assert result == {
        "ok": True,
        "path": "main.py",
        "chars": len("\nthird"),
    }


def test_execute_preserves_unicode_content(tmp_path):
    tool = AppendTool(root=tmp_path)
    content = "Привет, мир! 🚀"

    result = asyncio.run(tool.execute({"path": "main.py", "content": content}))

    assert (tmp_path / "main.py").read_text(encoding="utf-8") == content
    assert result["chars"] == len(content)


def test_execute_returns_original_relative_path(tmp_path):
    tool = AppendTool(root=tmp_path)
    relative_path = "src/../main.py"

    result = asyncio.run(tool.execute({"path": relative_path, "content": "content"}))

    assert result["path"] == relative_path
    assert (tmp_path / "main.py").read_text(encoding="utf-8") == "content"


@pytest.mark.parametrize(
    ("path", "content"),
    [
        (123, "content"),
        ("main.py", 123),
        (None, "content"),
        ("main.py", None),
        ([], "content"),
        ("main.py", []),
    ],
)
def test_execute_rejects_non_string_arguments(tmp_path, path, content):
    tool = AppendTool(root=tmp_path)

    with pytest.raises(TypeError, match="'path' and 'content' must be strings"):
        asyncio.run(tool.execute({"path": path, "content": content}))


@pytest.mark.parametrize(
    "path",
    [
        "../outside.txt",
        "../../outside.txt",
        "/tmp/outside.txt",
    ],
)
def test_execute_rejects_paths_outside_workspace(tmp_path, path):
    tool = AppendTool(root=tmp_path)

    with pytest.raises(ValueError, match="Path must be workspace-relative"):
        asyncio.run(tool.execute({"path": path, "content": "content"}))


def test_execute_rejects_symlink_pointing_outside_workspace(tmp_path):
    tool = AppendTool(root=tmp_path)
    outside = tmp_path.parent / "outside.txt"
    outside.write_text("outside", encoding="utf-8")

    symlink = tmp_path / "outside-link"
    symlink.symlink_to(outside)

    with pytest.raises(ValueError, match="Path must be workspace-relative"):
        asyncio.run(tool.execute({"path": "outside-link", "content": "content"}))

    assert outside.read_text(encoding="utf-8") == "outside"


@pytest.mark.parametrize(
    "args",
    [
        {},
        {"path": "main.py"},
        {"content": "content"},
    ],
)
def test_execute_rejects_missing_arguments(tmp_path, args):
    tool = AppendTool(root=tmp_path)

    with pytest.raises(KeyError):
        asyncio.run(tool.execute(args))
