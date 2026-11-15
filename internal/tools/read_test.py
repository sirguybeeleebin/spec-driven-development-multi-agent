import pytest

from internal.models import Tools
from internal.tools.read import ReadTool


@pytest.fixture
def root(tmp_path):
    return tmp_path


@pytest.fixture
def tool(root):
    return ReadTool(root=root)


def test_name_returns_read_tool_name(tool):
    assert tool.name == Tools.READ


def test_get_openai_schema_returns_expected_schema(tool):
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


def test_execute_reads_file_content(tool, root):
    path = root / "main.py"
    path.write_text("print('hello')", encoding="utf-8")

    result = tool.execute({"path": "main.py"})

    assert result == {
        "ok": True,
        "path": "main.py",
        "content": "print('hello')",
    }


def test_execute_reads_multiline_file(tool, root):
    content = "def main():\n    print('hello')\n\nmain()\n"
    (root / "main.py").write_text(content, encoding="utf-8")

    result = tool.execute({"path": "main.py"})

    assert result["content"] == content


def test_execute_reads_empty_file(tool, root):
    (root / "empty.py").write_text("", encoding="utf-8")

    result = tool.execute({"path": "empty.py"})

    assert result == {
        "ok": True,
        "path": "empty.py",
        "content": "",
    }


def test_execute_reads_file_from_nested_directory(tool, root):
    path = root / "src" / "internal" / "main.py"
    path.parent.mkdir(parents=True)
    path.write_text("content", encoding="utf-8")

    result = tool.execute({"path": "src/internal/main.py"})

    assert result["content"] == "content"
    assert result["path"] == "src/internal/main.py"


def test_execute_reads_unicode_content(tool, root):
    content = "Привет, мир! 你好！"
    (root / "main.py").write_text(content, encoding="utf-8")

    result = tool.execute({"path": "main.py"})

    assert result["content"] == content


def test_execute_reads_unicode_path(tool, root):
    path = root / "проект" / "файл.py"
    path.parent.mkdir()
    path.write_text("content", encoding="utf-8")

    result = tool.execute({"path": "проект/файл.py"})

    assert result == {
        "ok": True,
        "path": "проект/файл.py",
        "content": "content",
    }


def test_execute_preserves_relative_path_in_result(tool, root):
    (root / "main.py").write_text("content", encoding="utf-8")

    result = tool.execute({"path": "./main.py"})

    assert result["path"] == "./main.py"


def test_execute_supports_path_with_parent_directory_inside_workspace(
    tool,
    root,
):
    directory = root / "src"
    directory.mkdir()
    (directory / "main.py").write_text("content", encoding="utf-8")

    result = tool.execute({"path": "src/../src/main.py"})

    assert result["content"] == "content"


def test_execute_raises_file_not_found_error(tool):
    with pytest.raises(FileNotFoundError):
        tool.execute({"path": "missing.py"})


def test_execute_rejects_path_outside_workspace(tool, root):
    outside_path = root.parent / "outside.py"
    outside_path.write_text("secret", encoding="utf-8")

    with pytest.raises(ValueError, match="path must be inside workspace"):
        tool.execute({"path": "../outside.py"})


def test_execute_rejects_absolute_path_outside_workspace(tool, root):
    outside_path = root.parent / "outside.py"
    outside_path.write_text("secret", encoding="utf-8")

    with pytest.raises(ValueError, match="path must be inside workspace"):
        tool.execute({"path": str(outside_path)})


def test_execute_rejects_symlink_outside_workspace(tool, root, tmp_path):
    outside_dir = tmp_path.parent / "outside"
    outside_dir.mkdir(exist_ok=True)
    outside_file = outside_dir / "secret.py"
    outside_file.write_text("secret", encoding="utf-8")

    symlink = root / "external"
    symlink.symlink_to(outside_dir, target_is_directory=True)

    with pytest.raises(ValueError, match="path must be inside workspace"):
        tool.execute({"path": "external/secret.py"})


def test_execute_allows_symlink_inside_workspace(tool, root):
    target = root / "target.py"
    target.write_text("content", encoding="utf-8")
    symlink = root / "link.py"
    symlink.symlink_to(target)

    result = tool.execute({"path": "link.py"})

    assert result["content"] == "content"


def test_execute_raises_is_a_directory_error(tool, root):
    (root / "directory").mkdir()

    with pytest.raises(IsADirectoryError):
        tool.execute({"path": "directory"})


def test_execute_does_not_modify_file(tool, root):
    path = root / "main.py"
    original = "original content"
    path.write_text(original, encoding="utf-8")

    tool.execute({"path": "main.py"})

    assert path.read_text(encoding="utf-8") == original
