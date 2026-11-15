from __future__ import annotations

from pathlib import Path

import pytest

from internal.models import Tools
from internal.tools.patch import PatchTool


def create_tool(root: Path) -> PatchTool:
    return PatchTool(root=root)


def test_name(tmp_path: Path) -> None:
    tool = create_tool(tmp_path)

    assert tool.name == Tools.PATCH


def test_get_openai_schema(tmp_path: Path) -> None:
    tool = create_tool(tmp_path)

    schema = tool.get_openai_schema()

    assert schema["type"] == "function"
    assert schema["function"]["name"] == Tools.PATCH
    assert schema["function"]["strict"] is True
    assert schema["function"]["parameters"] == {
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
    }


@pytest.mark.asyncio
async def test_execute_replaces_text(tmp_path: Path) -> None:
    path = tmp_path / "example.py"
    path.write_text("hello world", encoding="utf-8")
    tool = create_tool(tmp_path)

    result = await tool.execute(
        {
            "path": "example.py",
            "search": "world",
            "replace": "python",
        }
    )

    assert result == {
        "ok": True,
        "path": "example.py",
        "chars": len("hello python"),
    }
    assert path.read_text(encoding="utf-8") == "hello python"


@pytest.mark.asyncio
async def test_execute_replaces_all_occurrences(tmp_path: Path) -> None:
    path = tmp_path / "example.txt"
    path.write_text("foo bar foo baz foo", encoding="utf-8")
    tool = create_tool(tmp_path)

    result = await tool.execute(
        {
            "path": "example.txt",
            "search": "foo",
            "replace": "qux",
        }
    )

    assert path.read_text(encoding="utf-8") == "qux bar qux baz qux"
    assert result["chars"] == len("qux bar qux baz qux")


@pytest.mark.asyncio
async def test_execute_uses_case_sensitive_matching(
    tmp_path: Path,
) -> None:
    path = tmp_path / "example.txt"
    path.write_text("Hello hello HELLO", encoding="utf-8")
    tool = create_tool(tmp_path)

    await tool.execute(
        {
            "path": "example.txt",
            "search": "hello",
            "replace": "world",
        }
    )

    assert path.read_text(encoding="utf-8") == "Hello world HELLO"


@pytest.mark.asyncio
async def test_execute_preserves_unmatched_content(
    tmp_path: Path,
) -> None:
    original = "first\nsecond\nthird\n"
    path = tmp_path / "example.txt"
    path.write_text(original, encoding="utf-8")
    tool = create_tool(tmp_path)

    await tool.execute(
        {
            "path": "example.txt",
            "search": "second",
            "replace": "updated",
        }
    )

    assert path.read_text(encoding="utf-8") == "first\nupdated\nthird\n"


@pytest.mark.asyncio
async def test_execute_replaces_multiline_text(
    tmp_path: Path,
) -> None:
    original = "def first():\n    return 1\n\ndef second():\n    return 2\n"
    path = tmp_path / "example.py"
    path.write_text(original, encoding="utf-8")
    tool = create_tool(tmp_path)

    await tool.execute(
        {
            "path": "example.py",
            "search": "def first():\n    return 1",
            "replace": "def first():\n    return 10",
        }
    )

    assert path.read_text(encoding="utf-8") == ("def first():\n    return 10\n\ndef second():\n    return 2\n")


@pytest.mark.asyncio
async def test_execute_replaces_whitespace_exactly(
    tmp_path: Path,
) -> None:
    path = tmp_path / "example.txt"
    path.write_text("value =  10\n", encoding="utf-8")
    tool = create_tool(tmp_path)

    await tool.execute(
        {
            "path": "example.txt",
            "search": "value =  10",
            "replace": "value = 20",
        }
    )

    assert path.read_text(encoding="utf-8") == "value = 20\n"


@pytest.mark.asyncio
async def test_execute_removes_matched_text(tmp_path: Path) -> None:
    path = tmp_path / "example.txt"
    path.write_text("remove this text", encoding="utf-8")
    tool = create_tool(tmp_path)

    result = await tool.execute(
        {
            "path": "example.txt",
            "search": "remove ",
            "replace": "",
        }
    )

    assert path.read_text(encoding="utf-8") == "this text"
    assert result["chars"] == len("this text")


@pytest.mark.asyncio
async def test_execute_does_not_modify_file_without_match(
    tmp_path: Path,
) -> None:
    original = "original content"
    path = tmp_path / "example.txt"
    path.write_text(original, encoding="utf-8")
    tool = create_tool(tmp_path)

    result = await tool.execute(
        {
            "path": "example.txt",
            "search": "missing",
            "replace": "replacement",
        }
    )

    assert path.read_text(encoding="utf-8") == original
    assert result["chars"] == len(original)


@pytest.mark.asyncio
async def test_execute_returns_original_content_length_without_match(
    tmp_path: Path,
) -> None:
    original = "some content"
    (tmp_path / "example.txt").write_text(original, encoding="utf-8")
    tool = create_tool(tmp_path)

    result = await tool.execute(
        {
            "path": "example.txt",
            "search": "not found",
            "replace": "replacement",
        }
    )

    assert result["chars"] == len(original)


@pytest.mark.asyncio
async def test_execute_returns_updated_content_length(
    tmp_path: Path,
) -> None:
    path = tmp_path / "example.txt"
    path.write_text("abc abc", encoding="utf-8")
    tool = create_tool(tmp_path)

    result = await tool.execute(
        {
            "path": "example.txt",
            "search": "abc",
            "replace": "longer",
        }
    )

    assert result["chars"] == len("longer longer")


@pytest.mark.asyncio
async def test_execute_supports_unicode(tmp_path: Path) -> None:
    path = tmp_path / "example.txt"
    path.write_text("Привет, мир!", encoding="utf-8")
    tool = create_tool(tmp_path)

    await tool.execute(
        {
            "path": "example.txt",
            "search": "мир",
            "replace": "Python",
        }
    )

    assert path.read_text(encoding="utf-8") == "Привет, Python!"


@pytest.mark.asyncio
async def test_execute_supports_nested_paths(tmp_path: Path) -> None:
    nested = tmp_path / "src" / "internal" / "example.py"
    nested.parent.mkdir(parents=True)
    nested.write_text("old", encoding="utf-8")
    tool = create_tool(tmp_path)

    await tool.execute(
        {
            "path": "src/internal/example.py",
            "search": "old",
            "replace": "new",
        }
    )

    assert nested.read_text(encoding="utf-8") == "new"


@pytest.mark.asyncio
async def test_execute_rejects_non_string_path(tmp_path: Path) -> None:
    tool = create_tool(tmp_path)

    with pytest.raises(TypeError, match="'path' must be a string"):
        await tool.execute(
            {
                "path": 123,
                "search": "old",
                "replace": "new",
            }
        )


@pytest.mark.asyncio
async def test_execute_rejects_non_string_search(tmp_path: Path) -> None:
    tool = create_tool(tmp_path)

    with pytest.raises(TypeError, match="'search' must be a string"):
        await tool.execute(
            {
                "path": "example.txt",
                "search": 123,
                "replace": "new",
            }
        )


@pytest.mark.asyncio
async def test_execute_rejects_non_string_replace(tmp_path: Path) -> None:
    tool = create_tool(tmp_path)

    with pytest.raises(TypeError, match="'replace' must be a string"):
        await tool.execute(
            {
                "path": "example.txt",
                "search": "old",
                "replace": 123,
            }
        )


@pytest.mark.asyncio
async def test_execute_rejects_empty_search(tmp_path: Path) -> None:
    tool = create_tool(tmp_path)

    with pytest.raises(ValueError, match="search must not be empty"):
        await tool.execute(
            {
                "path": "example.txt",
                "search": "",
                "replace": "new",
            }
        )


@pytest.mark.asyncio
async def test_execute_propagates_missing_path_error(
    tmp_path: Path,
) -> None:
    tool = create_tool(tmp_path)

    with pytest.raises(KeyError, match="path"):
        await tool.execute(
            {
                "search": "old",
                "replace": "new",
            }
        )


@pytest.mark.asyncio
async def test_execute_propagates_missing_search_error(
    tmp_path: Path,
) -> None:
    tool = create_tool(tmp_path)

    with pytest.raises(KeyError, match="search"):
        await tool.execute(
            {
                "path": "example.txt",
                "replace": "new",
            }
        )


@pytest.mark.asyncio
async def test_execute_propagates_missing_replace_error(
    tmp_path: Path,
) -> None:
    tool = create_tool(tmp_path)

    with pytest.raises(KeyError, match="replace"):
        await tool.execute(
            {
                "path": "example.txt",
                "search": "old",
            }
        )


@pytest.mark.asyncio
async def test_execute_propagates_missing_file_error(
    tmp_path: Path,
) -> None:
    tool = create_tool(tmp_path)

    with pytest.raises(FileNotFoundError):
        await tool.execute(
            {
                "path": "missing.txt",
                "search": "old",
                "replace": "new",
            }
        )


@pytest.mark.asyncio
async def test_execute_rejects_parent_directory_traversal(
    tmp_path: Path,
) -> None:
    tool = create_tool(tmp_path)

    with pytest.raises(ValueError, match="path must be inside workspace"):
        await tool.execute(
            {
                "path": "../outside.txt",
                "search": "old",
                "replace": "new",
            }
        )


@pytest.mark.asyncio
async def test_execute_rejects_absolute_path_outside_workspace(
    tmp_path: Path,
) -> None:
    tool = create_tool(tmp_path)
    outside = tmp_path.parent / "outside.txt"

    with pytest.raises(ValueError, match="path must be inside workspace"):
        await tool.execute(
            {
                "path": str(outside),
                "search": "old",
                "replace": "new",
            }
        )


@pytest.mark.asyncio
async def test_execute_rejects_symlink_outside_workspace(
    tmp_path: Path,
) -> None:
    outside = tmp_path.parent / f"{tmp_path.name}_outside.txt"
    outside.write_text("original", encoding="utf-8")
    link = tmp_path / "link.txt"

    try:
        link.symlink_to(outside)
    except OSError:
        outside.unlink()
        pytest.skip("Symlinks are not supported")

    tool = create_tool(tmp_path)

    try:
        with pytest.raises(
            ValueError,
            match="path must be inside workspace",
        ):
            await tool.execute(
                {
                    "path": "link.txt",
                    "search": "original",
                    "replace": "modified",
                }
            )

        assert outside.read_text(encoding="utf-8") == "original"
    finally:
        outside.unlink(missing_ok=True)


@pytest.mark.asyncio
async def test_execute_allows_symlink_inside_workspace(
    tmp_path: Path,
) -> None:
    target = tmp_path / "target.txt"
    target.write_text("old", encoding="utf-8")
    link = tmp_path / "link.txt"

    try:
        link.symlink_to(target)
    except OSError:
        pytest.skip("Symlinks are not supported")

    tool = create_tool(tmp_path)

    await tool.execute(
        {
            "path": "link.txt",
            "search": "old",
            "replace": "new",
        }
    )

    assert target.read_text(encoding="utf-8") == "new"
