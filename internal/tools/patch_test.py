from pathlib import Path

import pytest

from internal.tools.patch import PatchTool


@pytest.fixture
def root(tmp_path: Path) -> Path:
    return tmp_path


@pytest.fixture
def tool(root: Path) -> PatchTool:
    return PatchTool(root=root)


def test_name_returns_patch_tool_name(tool: PatchTool) -> None:
    assert tool.name == "patch"


def test_get_openai_schema_returns_function_schema(
    tool: PatchTool,
) -> None:
    schema = tool.get_openai_schema()

    assert schema["type"] == "function"
    assert schema["function"]["name"] == tool.name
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
async def test_execute_replaces_text_in_file(
    tool: PatchTool,
    root: Path,
) -> None:
    path = root / "main.py"
    path.write_text("print('old')", encoding="utf-8")

    result = await tool.execute(
        {
            "path": "main.py",
            "search": "old",
            "replace": "new",
        }
    )

    assert path.read_text(encoding="utf-8") == "print('new')"
    assert result == {
        "ok": True,
        "path": "main.py",
        "chars": len("print('new')"),
    }


@pytest.mark.asyncio
async def test_execute_replaces_all_occurrences(
    tool: PatchTool,
    root: Path,
) -> None:
    path = root / "main.py"
    path.write_text("foo foo\nfoo", encoding="utf-8")

    await tool.execute(
        {
            "path": "main.py",
            "search": "foo",
            "replace": "bar",
        }
    )

    assert path.read_text(encoding="utf-8") == "bar bar\nbar"


@pytest.mark.asyncio
async def test_execute_uses_case_sensitive_matching(
    tool: PatchTool,
    root: Path,
) -> None:
    path = root / "main.py"
    path.write_text("Foo foo FOO", encoding="utf-8")

    await tool.execute(
        {
            "path": "main.py",
            "search": "foo",
            "replace": "bar",
        }
    )

    assert path.read_text(encoding="utf-8") == "Foo bar FOO"


@pytest.mark.asyncio
async def test_execute_replaces_multiline_text(
    tool: PatchTool,
    root: Path,
) -> None:
    path = root / "main.py"
    path.write_text("first\nsecond\nthird", encoding="utf-8")

    await tool.execute(
        {
            "path": "main.py",
            "search": "first\nsecond",
            "replace": "updated",
        }
    )

    assert path.read_text(encoding="utf-8") == "updated\nthird"


@pytest.mark.asyncio
async def test_execute_preserves_unicode(
    tool: PatchTool,
    root: Path,
) -> None:
    path = root / "main.py"
    path.write_text("Привет, мир!", encoding="utf-8")

    await tool.execute(
        {
            "path": "main.py",
            "search": "мир",
            "replace": "друг",
        }
    )

    assert path.read_text(encoding="utf-8") == "Привет, друг!"


@pytest.mark.asyncio
async def test_execute_removes_matched_text(
    tool: PatchTool,
    root: Path,
) -> None:
    path = root / "main.py"
    path.write_text("before REMOVE after", encoding="utf-8")

    result = await tool.execute(
        {
            "path": "main.py",
            "search": "REMOVE ",
            "replace": "",
        }
    )

    assert path.read_text(encoding="utf-8") == "before after"
    assert result["chars"] == len("before after")


@pytest.mark.asyncio
async def test_execute_does_not_modify_file_when_search_is_not_found(
    tool: PatchTool,
    root: Path,
) -> None:
    path = root / "main.py"
    original = "original content"
    path.write_text(original, encoding="utf-8")

    result = await tool.execute(
        {
            "path": "main.py",
            "search": "missing",
            "replace": "replacement",
        }
    )

    assert path.read_text(encoding="utf-8") == original
    assert result == {
        "ok": True,
        "path": "main.py",
        "chars": len(original),
    }


@pytest.mark.asyncio
async def test_execute_does_not_modify_file_when_replacement_is_identical(
    tool: PatchTool,
    root: Path,
) -> None:
    path = root / "main.py"
    original = "same content"
    path.write_text(original, encoding="utf-8")

    result = await tool.execute(
        {
            "path": "main.py",
            "search": "same",
            "replace": "same",
        }
    )

    assert path.read_text(encoding="utf-8") == original
    assert result["chars"] == len(original)


@pytest.mark.asyncio
async def test_execute_returns_original_relative_path(
    tool: PatchTool,
    root: Path,
) -> None:
    (root / "main.py").write_text("old", encoding="utf-8")

    result = await tool.execute(
        {
            "path": "nested/../main.py",
            "search": "old",
            "replace": "new",
        }
    )

    assert result["path"] == "nested/../main.py"
    assert (root / "main.py").read_text(encoding="utf-8") == "new"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("args", "message"),
    [
        (
            {"path": 123, "search": "old", "replace": "new"},
            "'path' must be a string",
        ),
        (
            {"path": "main.py", "search": 123, "replace": "new"},
            "'search' must be a string",
        ),
        (
            {"path": "main.py", "search": "old", "replace": 123},
            "'replace' must be a string",
        ),
    ],
)
async def test_execute_raises_type_error_for_non_string_arguments(
    tool: PatchTool,
    args: dict[str, object],
    message: str,
) -> None:
    with pytest.raises(TypeError, match=message):
        await tool.execute(args)


@pytest.mark.asyncio
async def test_execute_raises_value_error_for_empty_search(
    tool: PatchTool,
    root: Path,
) -> None:
    (root / "main.py").write_text("content", encoding="utf-8")

    with pytest.raises(ValueError, match="search must not be empty"):
        await tool.execute(
            {
                "path": "main.py",
                "search": "",
                "replace": "replacement",
            }
        )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "path",
    [
        "../outside.txt",
        "nested/../../outside.txt",
        "/tmp/outside.txt",
    ],
)
async def test_execute_rejects_paths_outside_workspace(
    tool: PatchTool,
    path: str,
) -> None:
    with pytest.raises(ValueError, match="path must be inside workspace"):
        await tool.execute(
            {
                "path": path,
                "search": "old",
                "replace": "new",
            }
        )


@pytest.mark.asyncio
async def test_execute_rejects_symlink_escaping_workspace(
    tool: PatchTool,
    root: Path,
    tmp_path: Path,
) -> None:
    outside = tmp_path.parent / f"{tmp_path.name}-outside"
    outside.mkdir()
    (outside / "main.py").write_text("old", encoding="utf-8")
    (root / "link").symlink_to(outside, target_is_directory=True)

    with pytest.raises(ValueError, match="path must be inside workspace"):
        await tool.execute(
            {
                "path": "link/main.py",
                "search": "old",
                "replace": "new",
            }
        )

    assert (outside / "main.py").read_text(encoding="utf-8") == "old"


@pytest.mark.asyncio
async def test_execute_raises_file_not_found_error_for_missing_file(
    tool: PatchTool,
) -> None:
    with pytest.raises(FileNotFoundError):
        await tool.execute(
            {
                "path": "missing.py",
                "search": "old",
                "replace": "new",
            }
        )


@pytest.mark.asyncio
async def test_execute_raises_key_error_when_required_argument_is_missing(
    tool: PatchTool,
) -> None:
    with pytest.raises(KeyError):
        await tool.execute(
            {
                "path": "main.py",
                "search": "old",
            }
        )
