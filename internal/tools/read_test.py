import asyncio

import pytest

from internal.models import Tools
from internal.tools.read import ReadTool


def test_name_returns_read_tool_name(tmp_path):
    tool = ReadTool(root=tmp_path)

    assert tool.name == Tools.READ


def test_get_openai_schema_returns_valid_schema(tmp_path):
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


def test_execute_reads_file_from_workspace(tmp_path):
    tool = ReadTool(root=tmp_path)
    (tmp_path / "example.txt").write_text("file content", encoding="utf-8")

    result = asyncio.run(tool.execute({"path": "example.txt"}))

    assert result == {
        "ok": True,
        "path": "example.txt",
        "content": "file content",
    }


def test_execute_reads_file_from_nested_directory(tmp_path):
    tool = ReadTool(root=tmp_path)
    nested = tmp_path / "src" / "internal"
    nested.mkdir(parents=True)
    (nested / "example.py").write_text("print('hello')", encoding="utf-8")

    result = asyncio.run(tool.execute({"path": "src/internal/example.py"}))

    assert result == {
        "ok": True,
        "path": "src/internal/example.py",
        "content": "print('hello')",
    }


def test_execute_returns_complete_file_content(tmp_path):
    tool = ReadTool(root=tmp_path)
    content = "\n".join(f"line {number}" for number in range(1, 101))
    (tmp_path / "example.txt").write_text(content, encoding="utf-8")

    result = asyncio.run(tool.execute({"path": "example.txt"}))

    assert result["content"] == content


def test_execute_preserves_unicode_content(tmp_path):
    tool = ReadTool(root=tmp_path)
    content = "Привет, мир! 你好！"
    (tmp_path / "example.txt").write_text(content, encoding="utf-8")

    result = asyncio.run(tool.execute({"path": "example.txt"}))

    assert result["content"] == content


def test_execute_preserves_empty_file(tmp_path):
    tool = ReadTool(root=tmp_path)
    (tmp_path / "empty.txt").write_text("", encoding="utf-8")

    result = asyncio.run(tool.execute({"path": "empty.txt"}))

    assert result == {
        "ok": True,
        "path": "empty.txt",
        "content": "",
    }


def test_execute_preserves_newlines(tmp_path):
    tool = ReadTool(root=tmp_path)
    content = "first line\n\nthird line\n"
    (tmp_path / "example.txt").write_text(content, encoding="utf-8")

    result = asyncio.run(tool.execute({"path": "example.txt"}))

    assert result["content"] == content


def test_execute_preserves_original_relative_path(tmp_path):
    tool = ReadTool(root=tmp_path)
    (tmp_path / "example.txt").write_text("content", encoding="utf-8")

    result = asyncio.run(tool.execute({"path": "./example.txt"}))

    assert result["path"] == "./example.txt"


def test_execute_rejects_path_outside_workspace(tmp_path):
    tool = ReadTool(root=tmp_path)
    outside_file = tmp_path.parent / "outside.txt"
    outside_file.write_text("outside content", encoding="utf-8")

    with pytest.raises(ValueError, match="path must be inside workspace"):
        asyncio.run(tool.execute({"path": "../outside.txt"}))


def test_execute_rejects_absolute_path_outside_workspace(tmp_path):
    tool = ReadTool(root=tmp_path)
    outside_file = tmp_path.parent / "outside.txt"
    outside_file.write_text("outside content", encoding="utf-8")

    with pytest.raises(ValueError, match="path must be inside workspace"):
        asyncio.run(tool.execute({"path": str(outside_file)}))


def test_execute_allows_absolute_path_inside_workspace(tmp_path):
    tool = ReadTool(root=tmp_path)
    file_path = tmp_path / "example.txt"
    file_path.write_text("content", encoding="utf-8")

    result = asyncio.run(tool.execute({"path": str(file_path)}))

    assert result["content"] == "content"


def test_execute_rejects_symlink_outside_workspace(tmp_path):
    tool = ReadTool(root=tmp_path)

    outside_file = tmp_path.parent / "outside.txt"
    outside_file.write_text("outside content", encoding="utf-8")

    symlink = tmp_path / "outside-link.txt"
    symlink.symlink_to(outside_file)

    with pytest.raises(ValueError, match="path must be inside workspace"):
        asyncio.run(tool.execute({"path": "outside-link.txt"}))


def test_execute_reads_symlink_inside_workspace(tmp_path):
    tool = ReadTool(root=tmp_path)

    target = tmp_path / "target.txt"
    target.write_text("target content", encoding="utf-8")

    symlink = tmp_path / "link.txt"
    symlink.symlink_to(target)

    result = asyncio.run(tool.execute({"path": "link.txt"}))

    assert result["content"] == "target content"


def test_execute_raises_error_for_missing_file(tmp_path):
    tool = ReadTool(root=tmp_path)

    with pytest.raises(FileNotFoundError):
        asyncio.run(tool.execute({"path": "missing.txt"}))


def test_execute_raises_error_for_directory(tmp_path):
    tool = ReadTool(root=tmp_path)
    (tmp_path / "directory").mkdir()

    with pytest.raises(IsADirectoryError):
        asyncio.run(tool.execute({"path": "directory"}))


def test_execute_raises_error_for_invalid_utf8(tmp_path):
    tool = ReadTool(root=tmp_path)
    (tmp_path / "invalid.txt").write_bytes(b"\xff")

    with pytest.raises(UnicodeDecodeError):
        asyncio.run(tool.execute({"path": "invalid.txt"}))


@pytest.mark.parametrize(
    "path",
    [
        123,
        None,
        [],
        {},
    ],
)
def test_execute_rejects_non_string_path(tmp_path, path):
    tool = ReadTool(root=tmp_path)

    with pytest.raises(TypeError):
        asyncio.run(tool.execute({"path": path}))


def test_execute_rejects_missing_path_argument(tmp_path):
    tool = ReadTool(root=tmp_path)

    with pytest.raises(KeyError, match="path"):
        asyncio.run(tool.execute({}))
