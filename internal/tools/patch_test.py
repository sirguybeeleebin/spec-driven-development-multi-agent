import asyncio

import pytest

from internal.models import Tools
from internal.tools.patch import PatchTool


def test_name_returns_patch_tool_name(tmp_path):
    tool = PatchTool(root=tmp_path)

    assert tool.name == Tools.PATCH


def test_get_openai_schema_returns_valid_schema(tmp_path):
    tool = PatchTool(root=tmp_path)

    assert tool.get_openai_schema() == {
        "type": "function",
        "function": {
            "name": Tools.PATCH,
            "description": (
                "Replace exact text in a workspace file. "
                "Use this tool to update existing code, configuration, "
                "documentation, or other file content by matching a specific "
                "text fragment and replacing all its occurrences."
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
                    "search": {
                        "type": "string",
                        "description": (
                            "Exact text fragment to find in the file. "
                            "Matching is case-sensitive and includes whitespace "
                            "and line breaks. All occurrences are replaced."
                        ),
                    },
                    "replace": {
                        "type": "string",
                        "description": (
                            "Text that replaces every occurrence of the search fragment. "
                            "Can contain multiple lines or be an empty string "
                            "to remove the matched text."
                        ),
                    },
                },
                "required": ["path", "search", "replace"],
                "additionalProperties": False,
            },
        },
    }


def test_execute_replaces_text_in_file(tmp_path):
    tool = PatchTool(root=tmp_path)
    path = tmp_path / "main.py"
    path.write_text("print('old')", encoding="utf-8")

    result = asyncio.run(
        tool.execute(
            {
                "path": "main.py",
                "search": "old",
                "replace": "new",
            }
        )
    )

    assert path.read_text(encoding="utf-8") == "print('new')"
    assert result == {
        "ok": True,
        "path": "main.py",
        "chars": len("print('new')"),
    }


def test_execute_replaces_all_occurrences(tmp_path):
    tool = PatchTool(root=tmp_path)
    path = tmp_path / "main.py"
    path.write_text("foo foo foo", encoding="utf-8")

    result = asyncio.run(
        tool.execute(
            {
                "path": "main.py",
                "search": "foo",
                "replace": "bar",
            }
        )
    )

    assert path.read_text(encoding="utf-8") == "bar bar bar"
    assert result["chars"] == len("bar bar bar")


def test_execute_replaces_multiline_text(tmp_path):
    tool = PatchTool(root=tmp_path)
    path = tmp_path / "main.py"
    path.write_text(
        "def first():\n    return 1\n\ndef second():\n    return 2\n",
        encoding="utf-8",
    )

    search = "def first():\n    return 1"
    replace = "def first():\n    return 10"

    result = asyncio.run(
        tool.execute(
            {
                "path": "main.py",
                "search": search,
                "replace": replace,
            }
        )
    )

    expected = "def first():\n    return 10\n\ndef second():\n    return 2\n"

    assert path.read_text(encoding="utf-8") == expected
    assert result["chars"] == len(expected)


def test_execute_uses_case_sensitive_matching(tmp_path):
    tool = PatchTool(root=tmp_path)
    path = tmp_path / "main.py"
    path.write_text("Hello hello HELLO", encoding="utf-8")

    asyncio.run(
        tool.execute(
            {
                "path": "main.py",
                "search": "hello",
                "replace": "world",
            }
        )
    )

    assert path.read_text(encoding="utf-8") == "Hello world HELLO"


def test_execute_preserves_unicode_content(tmp_path):
    tool = PatchTool(root=tmp_path)
    path = tmp_path / "main.py"
    path.write_text("Привет, мир!", encoding="utf-8")

    result = asyncio.run(
        tool.execute(
            {
                "path": "main.py",
                "search": "мир",
                "replace": "Python 🚀",
            }
        )
    )

    expected = "Привет, Python 🚀!"
    assert path.read_text(encoding="utf-8") == expected
    assert result["chars"] == len(expected)


def test_execute_removes_matching_text_with_empty_replacement(tmp_path):
    tool = PatchTool(root=tmp_path)
    path = tmp_path / "main.py"
    path.write_text("before REMOVE after", encoding="utf-8")

    result = asyncio.run(
        tool.execute(
            {
                "path": "main.py",
                "search": "REMOVE ",
                "replace": "",
            }
        )
    )

    assert path.read_text(encoding="utf-8") == "before after"
    assert result["chars"] == len("before after")


def test_execute_does_not_modify_file_when_text_is_not_found(tmp_path):
    tool = PatchTool(root=tmp_path)
    path = tmp_path / "main.py"
    original = "original content"
    path.write_text(original, encoding="utf-8")

    result = asyncio.run(
        tool.execute(
            {
                "path": "main.py",
                "search": "missing",
                "replace": "replacement",
            }
        )
    )

    assert path.read_text(encoding="utf-8") == original
    assert result == {
        "ok": True,
        "path": "main.py",
        "chars": len(original),
    }


def test_execute_does_not_modify_file_when_replacement_is_identical(
    tmp_path,
):
    tool = PatchTool(root=tmp_path)
    path = tmp_path / "main.py"
    original = "content content"
    path.write_text(original, encoding="utf-8")

    result = asyncio.run(
        tool.execute(
            {
                "path": "main.py",
                "search": "content",
                "replace": "content",
            }
        )
    )

    assert path.read_text(encoding="utf-8") == original
    assert result["chars"] == len(original)


def test_execute_returns_original_relative_path(tmp_path):
    tool = PatchTool(root=tmp_path)
    path = tmp_path / "main.py"
    path.write_text("old", encoding="utf-8")

    relative_path = "src/../main.py"

    result = asyncio.run(
        tool.execute(
            {
                "path": relative_path,
                "search": "old",
                "replace": "new",
            }
        )
    )

    assert result["path"] == relative_path
    assert path.read_text(encoding="utf-8") == "new"


@pytest.mark.parametrize(
    ("path", "search", "replace", "message"),
    [
        (123, "old", "new", "'path' must be a string"),
        (None, "old", "new", "'path' must be a string"),
        ("main.py", 123, "new", "'search' must be a string"),
        ("main.py", None, "new", "'search' must be a string"),
        ("main.py", "old", 123, "'replace' must be a string"),
        ("main.py", "old", None, "'replace' must be a string"),
    ],
)
def test_execute_rejects_non_string_arguments(tmp_path, path, search, replace, message):
    tool = PatchTool(root=tmp_path)

    with pytest.raises(TypeError, match=message):
        asyncio.run(
            tool.execute(
                {
                    "path": path,
                    "search": search,
                    "replace": replace,
                }
            )
        )


def test_execute_rejects_empty_search(tmp_path):
    tool = PatchTool(root=tmp_path)
    path = tmp_path / "main.py"
    original = "original content"
    path.write_text(original, encoding="utf-8")

    with pytest.raises(ValueError, match="search must not be empty"):
        asyncio.run(
            tool.execute(
                {
                    "path": "main.py",
                    "search": "",
                    "replace": "replacement",
                }
            )
        )

    assert path.read_text(encoding="utf-8") == original


@pytest.mark.parametrize(
    "path",
    [
        "../outside.txt",
        "../../outside.txt",
        "/tmp/outside.txt",
    ],
)
def test_execute_rejects_paths_outside_workspace(tmp_path, path):
    tool = PatchTool(root=tmp_path)

    with pytest.raises(ValueError, match="path must be inside workspace"):
        asyncio.run(
            tool.execute(
                {
                    "path": path,
                    "search": "old",
                    "replace": "new",
                }
            )
        )


def test_execute_rejects_symlink_pointing_outside_workspace(tmp_path):
    tool = PatchTool(root=tmp_path)
    outside = tmp_path.parent / "outside.txt"
    outside.write_text("outside content", encoding="utf-8")

    symlink = tmp_path / "outside-link"
    symlink.symlink_to(outside)

    with pytest.raises(ValueError, match="path must be inside workspace"):
        asyncio.run(
            tool.execute(
                {
                    "path": "outside-link",
                    "search": "outside",
                    "replace": "modified",
                }
            )
        )

    assert outside.read_text(encoding="utf-8") == "outside content"


def test_execute_raises_when_file_does_not_exist(tmp_path):
    tool = PatchTool(root=tmp_path)

    with pytest.raises(FileNotFoundError):
        asyncio.run(
            tool.execute(
                {
                    "path": "missing.py",
                    "search": "old",
                    "replace": "new",
                }
            )
        )


def test_execute_raises_when_file_contains_invalid_utf8(tmp_path):
    tool = PatchTool(root=tmp_path)
    path = tmp_path / "main.py"
    path.write_bytes(b"\xff")

    with pytest.raises(UnicodeDecodeError):
        asyncio.run(
            tool.execute(
                {
                    "path": "main.py",
                    "search": "old",
                    "replace": "new",
                }
            )
        )


@pytest.mark.parametrize(
    "args",
    [
        {},
        {"path": "main.py"},
        {"path": "main.py", "search": "old"},
        {"search": "old", "replace": "new"},
        {"path": "main.py", "replace": "new"},
    ],
)
def test_execute_rejects_missing_arguments(tmp_path, args):
    tool = PatchTool(root=tmp_path)

    with pytest.raises(KeyError):
        asyncio.run(tool.execute(args))
