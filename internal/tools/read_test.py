from pathlib import Path

import pytest

from internal.tools.read import ReadTool


@pytest.fixture
def root(tmp_path: Path) -> Path:
    return tmp_path


@pytest.fixture
def tool(root: Path) -> ReadTool:
    return ReadTool(root=root)


def test_name_returns_read_tool_name(tool: ReadTool) -> None:
    assert tool.name == "read"


def test_get_openai_schema_returns_function_schema(
    tool: ReadTool,
) -> None:
    schema = tool.get_openai_schema()

    assert schema == {
        "type": "function",
        "function": {
            "name": tool.name,
            "description": ("Read a file from the workspace. Returns the full content."),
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
async def test_execute_reads_file_content(
    tool: ReadTool,
    root: Path,
) -> None:
    path = root / "main.py"
    path.write_text("print('hello')", encoding="utf-8")

    result = await tool.execute({"path": "main.py"})

    assert result == {
        "ok": True,
        "path": "main.py",
        "content": "print('hello')",
    }


@pytest.mark.asyncio
async def test_execute_reads_file_from_nested_directory(
    tool: ReadTool,
    root: Path,
) -> None:
    path = root / "src" / "nested" / "main.py"
    path.parent.mkdir(parents=True)
    path.write_text("nested content", encoding="utf-8")

    result = await tool.execute({"path": "src/nested/main.py"})

    assert result["content"] == "nested content"


@pytest.mark.asyncio
async def test_execute_reads_empty_file(
    tool: ReadTool,
    root: Path,
) -> None:
    (root / "empty.txt").write_text("", encoding="utf-8")

    result = await tool.execute({"path": "empty.txt"})

    assert result["content"] == ""


@pytest.mark.asyncio
async def test_execute_preserves_unicode(
    tool: ReadTool,
    root: Path,
) -> None:
    content = "Привет, мир!\nこんにちは"
    (root / "unicode.txt").write_text(content, encoding="utf-8")

    result = await tool.execute({"path": "unicode.txt"})

    assert result["content"] == content


@pytest.mark.asyncio
async def test_execute_reads_full_file_content(
    tool: ReadTool,
    root: Path,
) -> None:
    content = "line\n" * 1000
    (root / "large.txt").write_text(content, encoding="utf-8")

    result = await tool.execute({"path": "large.txt"})

    assert result["content"] == content


@pytest.mark.asyncio
async def test_execute_returns_original_relative_path(
    tool: ReadTool,
    root: Path,
) -> None:
    (root / "main.py").write_text("content", encoding="utf-8")

    result = await tool.execute({"path": "nested/../main.py"})

    assert result["path"] == "nested/../main.py"
    assert result["content"] == "content"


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
    tool: ReadTool,
    path: str,
) -> None:
    with pytest.raises(ValueError, match="path must be inside workspace"):
        await tool.execute({"path": path})


@pytest.mark.asyncio
async def test_execute_rejects_symlink_escaping_workspace(
    tool: ReadTool,
    root: Path,
    tmp_path: Path,
) -> None:
    outside = tmp_path.parent / f"{tmp_path.name}-outside"
    outside.mkdir()
    (outside / "secret.txt").write_text("secret", encoding="utf-8")
    (root / "link").symlink_to(outside, target_is_directory=True)

    with pytest.raises(ValueError, match="path must be inside workspace"):
        await tool.execute({"path": "link/secret.txt"})


@pytest.mark.asyncio
async def test_execute_allows_symlink_inside_workspace(
    tool: ReadTool,
    root: Path,
) -> None:
    target = root / "target.txt"
    target.write_text("content", encoding="utf-8")
    (root / "link.txt").symlink_to(target)

    result = await tool.execute({"path": "link.txt"})

    assert result["content"] == "content"


@pytest.mark.asyncio
async def test_execute_raises_file_not_found_error_for_missing_file(
    tool: ReadTool,
) -> None:
    with pytest.raises(FileNotFoundError):
        await tool.execute({"path": "missing.txt"})


@pytest.mark.asyncio
async def test_execute_raises_is_a_directory_for_directory_path(
    tool: ReadTool,
    root: Path,
) -> None:
    (root / "directory").mkdir()

    with pytest.raises(IsADirectoryError):
        await tool.execute({"path": "directory"})


@pytest.mark.asyncio
async def test_execute_raises_key_error_when_path_is_missing(
    tool: ReadTool,
) -> None:
    with pytest.raises(KeyError):
        await tool.execute({})
