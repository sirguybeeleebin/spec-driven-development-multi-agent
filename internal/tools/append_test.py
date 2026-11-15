from __future__ import annotations

from pathlib import Path

import pytest

from internal.models import Tools
from internal.tools.append import AppendTool


@pytest.fixture
def tool(tmp_path: Path) -> AppendTool:
    return AppendTool(root=tmp_path)


def test_name_returns_append_tool_name(
    tool: AppendTool,
) -> None:
    assert tool.name == Tools.APPEND


def test_get_openai_schema_returns_function_schema(
    tool: AppendTool,
) -> None:
    schema = tool.get_openai_schema()

    assert schema["type"] == "function"
    assert schema["function"]["name"] == Tools.APPEND
    assert schema["function"]["strict"] is True


def test_get_openai_schema_defines_required_parameters(
    tool: AppendTool,
) -> None:
    parameters = tool.get_openai_schema()["function"]["parameters"]

    assert parameters == {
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


def test_get_openai_schema_contains_description(
    tool: AppendTool,
) -> None:
    description = tool.get_openai_schema()["function"]["description"]

    assert "Append a content block" in description
    assert "Creates the file and parent directories" in description
    assert "inserts a newline" in description


@pytest.mark.asyncio
async def test_execute_creates_file(
    tool: AppendTool,
    tmp_path: Path,
) -> None:
    result = await tool.execute(
        {
            "path": "main.py",
            "content": "print('hello')",
        },
    )

    assert (tmp_path / "main.py").read_text(encoding="utf-8") == ("print('hello')")
    assert result == {
        "ok": True,
        "path": "main.py",
        "chars": len("print('hello')"),
    }


@pytest.mark.asyncio
async def test_execute_creates_parent_directories(
    tool: AppendTool,
    tmp_path: Path,
) -> None:
    result = await tool.execute(
        {
            "path": "src/services/main.py",
            "content": "class Service:\n    pass\n",
        },
    )

    path = tmp_path / "src" / "services" / "main.py"

    assert path.is_file()
    assert path.read_text(encoding="utf-8") == ("class Service:\n    pass\n")
    assert result["ok"] is True


@pytest.mark.asyncio
async def test_execute_appends_to_existing_file_ending_with_newline(
    tool: AppendTool,
    tmp_path: Path,
) -> None:
    path = tmp_path / "main.py"
    path.write_text("first\n", encoding="utf-8")

    result = await tool.execute(
        {
            "path": "main.py",
            "content": "second\n",
        },
    )

    assert path.read_text(encoding="utf-8") == "first\nsecond\n"
    assert result["chars"] == len("second\n")


@pytest.mark.asyncio
async def test_execute_inserts_newline_when_existing_file_has_no_trailing_newline(
    tool: AppendTool,
    tmp_path: Path,
) -> None:
    path = tmp_path / "main.py"
    path.write_text("first", encoding="utf-8")

    result = await tool.execute(
        {
            "path": "main.py",
            "content": "second",
        },
    )

    assert path.read_text(encoding="utf-8") == "first\nsecond"
    assert result["chars"] == len("\nsecond")


@pytest.mark.asyncio
async def test_execute_appends_to_empty_file_without_extra_newline(
    tool: AppendTool,
    tmp_path: Path,
) -> None:
    path = tmp_path / "main.py"
    path.write_text("", encoding="utf-8")

    await tool.execute(
        {
            "path": "main.py",
            "content": "content",
        },
    )

    assert path.read_text(encoding="utf-8") == "content"


@pytest.mark.asyncio
async def test_execute_appends_multiple_blocks(
    tool: AppendTool,
    tmp_path: Path,
) -> None:
    await tool.execute(
        {
            "path": "main.py",
            "content": "first",
        },
    )
    await tool.execute(
        {
            "path": "main.py",
            "content": "second",
        },
    )
    await tool.execute(
        {
            "path": "main.py",
            "content": "third",
        },
    )

    assert (tmp_path / "main.py").read_text(encoding="utf-8") == ("first\nsecond\nthird")


@pytest.mark.asyncio
async def test_execute_preserves_unicode(
    tool: AppendTool,
    tmp_path: Path,
) -> None:
    content = "Создать сервис оформления заказа"

    result = await tool.execute(
        {
            "path": "main.py",
            "content": content,
        },
    )

    assert (tmp_path / "main.py").read_text(encoding="utf-8") == content
    assert result["chars"] == len(content)


@pytest.mark.asyncio
async def test_execute_returns_original_relative_path(
    tool: AppendTool,
) -> None:
    result = await tool.execute(
        {
            "path": "src/main.py",
            "content": "content",
        },
    )

    assert result["path"] == "src/main.py"


@pytest.mark.asyncio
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
async def test_execute_rejects_non_string_arguments(
    tool: AppendTool,
    path: object,
    content: object,
) -> None:
    with pytest.raises(
        TypeError,
        match="'path' and 'content' must be strings",
    ):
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
        "../outside.py",
        "../../outside.py",
        "/tmp/outside.py",
    ],
)
async def test_execute_rejects_paths_outside_workspace(
    tool: AppendTool,
    path: str,
) -> None:
    with pytest.raises(
        ValueError,
        match="Path must be workspace-relative",
    ):
        await tool.execute(
            {
                "path": path,
                "content": "content",
            },
        )


@pytest.mark.asyncio
async def test_execute_rejects_symlink_outside_workspace(
    tool: AppendTool,
    tmp_path: Path,
) -> None:
    outside = tmp_path.parent / f"{tmp_path.name}_outside"
    outside.mkdir()
    symlink = tmp_path / "external"

    try:
        symlink.symlink_to(outside, target_is_directory=True)
    except OSError:
        pytest.skip("Directory symlinks are not supported")

    with pytest.raises(
        ValueError,
        match="Path must be workspace-relative",
    ):
        await tool.execute(
            {
                "path": "external/main.py",
                "content": "content",
            },
        )


@pytest.mark.asyncio
async def test_execute_allows_symlink_inside_workspace(
    tool: AppendTool,
    tmp_path: Path,
) -> None:
    target = tmp_path / "target"
    target.mkdir()

    symlink = tmp_path / "alias"

    try:
        symlink.symlink_to(target, target_is_directory=True)
    except OSError:
        pytest.skip("Directory symlinks are not supported")

    await tool.execute(
        {
            "path": "alias/main.py",
            "content": "content",
        },
    )

    assert (target / "main.py").read_text(encoding="utf-8") == "content"


@pytest.mark.asyncio
async def test_execute_reports_character_count_after_newline_insertion(
    tool: AppendTool,
    tmp_path: Path,
) -> None:
    path = tmp_path / "main.py"
    path.write_text("existing", encoding="utf-8")

    result = await tool.execute(
        {
            "path": "main.py",
            "content": "appended",
        },
    )

    assert result["chars"] == len("\nappended")


@pytest.mark.asyncio
async def test_execute_does_not_overwrite_existing_content(
    tool: AppendTool,
    tmp_path: Path,
) -> None:
    path = tmp_path / "main.py"
    path.write_text("existing content\n", encoding="utf-8")

    await tool.execute(
        {
            "path": "main.py",
            "content": "new content",
        },
    )

    assert path.read_text(encoding="utf-8") == ("existing content\nnew content")
