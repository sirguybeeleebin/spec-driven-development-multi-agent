from pathlib import Path

import pytest

from models import Tools
from tools.patch import PatchTool


def test_init_resolves_root(tmp_path: Path):
    tool = PatchTool(root=tmp_path / "workspace" / "..")

    assert tool._root == tmp_path.resolve()


def test_name_returns_patch_tool_name(tmp_path: Path):
    tool = PatchTool(root=tmp_path)

    assert tool.name == Tools.PATCH


def test_get_openai_schema(tmp_path: Path):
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


@pytest.mark.asyncio
async def test_execute_replaces_text(tmp_path: Path):
    target = tmp_path / "main.py"
    target.write_text("print('old')\n", encoding="utf-8")

    tool = PatchTool(root=tmp_path)

    result = await tool.execute(
        {
            "path": "main.py",
            "search": "old",
            "replace": "new",
        },
    )

    assert target.read_text(encoding="utf-8") == "print('new')\n"
    assert result == {
        "ok": True,
        "path": "main.py",
        "chars": len("print('new')\n"),
    }


@pytest.mark.asyncio
async def test_execute_replaces_all_occurrences(tmp_path: Path):
    target = tmp_path / "main.py"
    target.write_text("old old\nold", encoding="utf-8")

    tool = PatchTool(root=tmp_path)

    result = await tool.execute(
        {
            "path": "main.py",
            "search": "old",
            "replace": "new",
        },
    )

    assert target.read_text(encoding="utf-8") == "new new\nnew"
    assert result["chars"] == len("new new\nnew")


@pytest.mark.asyncio
async def test_execute_uses_case_sensitive_matching(tmp_path: Path):
    target = tmp_path / "main.py"
    target.write_text("Old old OLD", encoding="utf-8")

    tool = PatchTool(root=tmp_path)

    await tool.execute(
        {
            "path": "main.py",
            "search": "old",
            "replace": "new",
        },
    )

    assert target.read_text(encoding="utf-8") == "Old new OLD"


@pytest.mark.asyncio
async def test_execute_replaces_multiline_text(tmp_path: Path):
    target = tmp_path / "main.py"
    target.write_text(
        "def old():\n    return 1\n",
        encoding="utf-8",
    )

    tool = PatchTool(root=tmp_path)

    await tool.execute(
        {
            "path": "main.py",
            "search": "def old():\n    return 1",
            "replace": "def new():\n    return 2",
        },
    )

    assert target.read_text(encoding="utf-8") == ("def new():\n    return 2\n")


@pytest.mark.asyncio
async def test_execute_removes_matched_text(tmp_path: Path):
    target = tmp_path / "main.py"
    target.write_text("first\nremove\nlast\n", encoding="utf-8")

    tool = PatchTool(root=tmp_path)

    await tool.execute(
        {
            "path": "main.py",
            "search": "remove\n",
            "replace": "",
        },
    )

    assert target.read_text(encoding="utf-8") == "first\nlast\n"


@pytest.mark.asyncio
async def test_execute_preserves_file_when_search_text_is_missing(
    tmp_path: Path,
):
    target = tmp_path / "main.py"
    original = "print('hello')\n"
    target.write_text(original, encoding="utf-8")

    tool = PatchTool(root=tmp_path)

    result = await tool.execute(
        {
            "path": "main.py",
            "search": "missing",
            "replace": "new",
        },
    )

    assert target.read_text(encoding="utf-8") == original
    assert result == {
        "ok": True,
        "path": "main.py",
        "chars": len(original),
    }


@pytest.mark.asyncio
async def test_execute_preserves_file_when_replacement_is_identical(
    tmp_path: Path,
):
    target = tmp_path / "main.py"
    original = "same text"
    target.write_text(original, encoding="utf-8")

    tool = PatchTool(root=tmp_path)

    result = await tool.execute(
        {
            "path": "main.py",
            "search": "same",
            "replace": "same",
        },
    )

    assert target.read_text(encoding="utf-8") == original
    assert result["chars"] == len(original)


@pytest.mark.asyncio
async def test_execute_preserves_unicode_content(tmp_path: Path):
    target = tmp_path / "messages.txt"
    target.write_text("Привет, мир!", encoding="utf-8")

    tool = PatchTool(root=tmp_path)

    result = await tool.execute(
        {
            "path": "messages.txt",
            "search": "мир",
            "replace": "друг",
        },
    )

    assert target.read_text(encoding="utf-8") == "Привет, друг!"
    assert result["chars"] == len("Привет, друг!")


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("args", "message"),
    [
        (
            {"path": 123, "search": "old", "replace": "new"},
            "'path' must be a string",
        ),
        (
            {"path": "main.py", "search": None, "replace": "new"},
            "'search' must be a string",
        ),
        (
            {"path": "main.py", "search": "old", "replace": None},
            "'replace' must be a string",
        ),
    ],
)
async def test_execute_rejects_non_string_arguments(
    tmp_path: Path,
    args: dict,
    message: str,
):
    tool = PatchTool(root=tmp_path)

    with pytest.raises(TypeError, match=message):
        await tool.execute(args)


@pytest.mark.asyncio
async def test_execute_rejects_empty_search(tmp_path: Path):
    target = tmp_path / "main.py"
    target.write_text("content", encoding="utf-8")

    tool = PatchTool(root=tmp_path)

    with pytest.raises(ValueError, match="search must not be empty"):
        await tool.execute(
            {
                "path": "main.py",
                "search": "",
                "replace": "new",
            },
        )

    assert target.read_text(encoding="utf-8") == "content"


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
    tool = PatchTool(root=tmp_path)

    with pytest.raises(ValueError, match="path must be inside workspace"):
        await tool.execute(
            {
                "path": path,
                "search": "old",
                "replace": "new",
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

    tool = PatchTool(root=root)

    with pytest.raises(ValueError, match="path must be inside workspace"):
        await tool.execute(
            {
                "path": "link.txt",
                "search": "original",
                "replace": "modified",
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

    target = outside / "file.txt"
    target.write_text("original", encoding="utf-8")

    (root / "external").symlink_to(outside, target_is_directory=True)

    tool = PatchTool(root=root)

    with pytest.raises(ValueError, match="path must be inside workspace"):
        await tool.execute(
            {
                "path": "external/file.txt",
                "search": "original",
                "replace": "modified",
            },
        )

    assert target.read_text(encoding="utf-8") == "original"


@pytest.mark.asyncio
async def test_execute_propagates_file_not_found_error(tmp_path: Path):
    tool = PatchTool(root=tmp_path)

    with pytest.raises(FileNotFoundError):
        await tool.execute(
            {
                "path": "missing.py",
                "search": "old",
                "replace": "new",
            },
        )


@pytest.mark.asyncio
async def test_execute_propagates_read_error(tmp_path: Path):
    target = tmp_path / "main.py"
    target.mkdir()

    tool = PatchTool(root=tmp_path)

    with pytest.raises(IsADirectoryError):
        await tool.execute(
            {
                "path": "main.py",
                "search": "old",
                "replace": "new",
            },
        )
