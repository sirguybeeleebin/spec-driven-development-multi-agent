from pathlib import Path

import pytest

from internal.tools.append import AppendTool


@pytest.fixture
def root(tmp_path: Path) -> Path:
    return tmp_path


@pytest.fixture
def tool(root: Path) -> AppendTool:
    return AppendTool(root=root)


def test_name_returns_append_tool_name(tool: AppendTool) -> None:
    assert tool.name == "append"


def test_get_openai_schema_returns_function_schema(tool: AppendTool) -> None:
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
            "content": {
                "type": "string",
                "description": (
                    "Text content to append to the target file. Preserve the required file formatting and syntax."
                ),
            },
        },
        "required": ["path", "content"],
        "additionalProperties": False,
    }


@pytest.mark.asyncio
async def test_execute_creates_file_and_parent_directories(
    tool: AppendTool,
    root: Path,
) -> None:
    result = await tool.execute(
        {
            "path": "src/nested/main.py",
            "content": "print('hello')",
        }
    )

    assert (root / "src/nested/main.py").read_text(encoding="utf-8") == ("print('hello')")
    assert result == {
        "ok": True,
        "path": "src/nested/main.py",
        "chars": len("print('hello')"),
    }


@pytest.mark.asyncio
async def test_execute_appends_content_to_existing_file(
    tool: AppendTool,
    root: Path,
) -> None:
    path = root / "main.py"
    path.write_text("first", encoding="utf-8")

    await tool.execute({"path": "main.py", "content": "second"})

    assert path.read_text(encoding="utf-8") == "first\nsecond"


@pytest.mark.asyncio
async def test_execute_does_not_add_newline_when_file_ends_with_newline(
    tool: AppendTool,
    root: Path,
) -> None:
    path = root / "main.py"
    path.write_text("first\n", encoding="utf-8")

    await tool.execute({"path": "main.py", "content": "second"})

    assert path.read_text(encoding="utf-8") == "first\nsecond"


@pytest.mark.asyncio
async def test_execute_does_not_add_newline_when_file_is_empty(
    tool: AppendTool,
    root: Path,
) -> None:
    path = root / "main.py"
    path.write_text("", encoding="utf-8")

    await tool.execute({"path": "main.py", "content": "first"})

    assert path.read_text(encoding="utf-8") == "first"


@pytest.mark.asyncio
async def test_execute_appends_multiple_blocks_with_newlines(
    tool: AppendTool,
    root: Path,
) -> None:
    await tool.execute({"path": "main.py", "content": "first"})
    await tool.execute({"path": "main.py", "content": "second"})
    await tool.execute({"path": "main.py", "content": "third"})

    assert (root / "main.py").read_text(encoding="utf-8") == ("first\nsecond\nthird")


@pytest.mark.asyncio
async def test_execute_preserves_content_and_unicode(
    tool: AppendTool,
    root: Path,
) -> None:
    content = "Привет, мир!\nこんにちは"

    result = await tool.execute({"path": "main.py", "content": content})

    assert (root / "main.py").read_text(encoding="utf-8") == content
    assert result["chars"] == len(content)


@pytest.mark.asyncio
async def test_execute_returns_appended_character_count(
    tool: AppendTool,
    root: Path,
) -> None:
    path = root / "main.py"
    path.write_text("existing", encoding="utf-8")

    result = await tool.execute({"path": "main.py", "content": "追加"})

    assert result["chars"] == len("\n追加")
    assert path.read_text(encoding="utf-8") == "existing\n追加"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "args",
    [
        {"path": 123, "content": "text"},
        {"path": "main.py", "content": 123},
        {"path": None, "content": "text"},
        {"path": "main.py", "content": None},
    ],
)
async def test_execute_raises_type_error_for_non_string_arguments(
    tool: AppendTool,
    args: dict[str, object],
) -> None:
    with pytest.raises(TypeError):
        await tool.execute(args)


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
    tool: AppendTool,
    path: str,
) -> None:
    with pytest.raises(ValueError, match="Path must be workspace-relative"):
        await tool.execute({"path": path, "content": "text"})


@pytest.mark.asyncio
async def test_execute_rejects_symlink_escaping_workspace(
    tool: AppendTool,
    root: Path,
    tmp_path: Path,
) -> None:
    outside = tmp_path.parent / f"{tmp_path.name}-outside"
    outside.mkdir()
    (root / "link").symlink_to(outside, target_is_directory=True)

    with pytest.raises(ValueError, match="Path must be workspace-relative"):
        await tool.execute({"path": "link/file.txt", "content": "text"})


@pytest.mark.asyncio
async def test_execute_does_not_modify_file_when_path_is_invalid(
    tool: AppendTool,
    root: Path,
) -> None:
    outside = root.parent / f"{root.name}-outside.txt"

    with pytest.raises(ValueError):
        await tool.execute(
            {
                "path": f"../{outside.name}",
                "content": "text",
            }
        )

    assert not outside.exists()


@pytest.mark.asyncio
async def test_execute_returns_original_relative_path(
    tool: AppendTool,
    root: Path,
) -> None:
    result = await tool.execute(
        {
            "path": "nested/../main.py",
            "content": "text",
        }
    )

    assert result["path"] == "nested/../main.py"
    assert (root / "main.py").read_text(encoding="utf-8") == "text"
