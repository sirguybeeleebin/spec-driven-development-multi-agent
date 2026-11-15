import pytest

from internal.models import Tools
from internal.tools.append import AppendTool


@pytest.fixture
def root(tmp_path):
    return tmp_path


@pytest.fixture
def tool(root):
    return AppendTool(root=root)


def test_name_returns_append_tool_name(tool):
    assert tool.name == Tools.APPEND


def test_get_openai_schema_returns_expected_schema(tool):
    schema = tool.get_openai_schema()

    assert schema == {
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


def test_execute_creates_file(tool, root):
    result = tool.execute({"path": "main.py", "content": "print('hello')"})

    assert (root / "main.py").read_text(encoding="utf-8") == "print('hello')"
    assert result == {
        "ok": True,
        "path": "main.py",
        "chars": len("print('hello')"),
    }


def test_execute_creates_parent_directories(tool, root):
    result = tool.execute(
        {
            "path": "src/internal/main.py",
            "content": "print('hello')",
        }
    )

    assert (root / "src/internal/main.py").read_text(encoding="utf-8") == ("print('hello')")
    assert result["ok"] is True


def test_execute_appends_content_to_existing_file(tool, root):
    path = root / "main.py"
    path.write_text("first", encoding="utf-8")

    result = tool.execute({"path": "main.py", "content": "second"})

    assert path.read_text(encoding="utf-8") == "first\nsecond"
    assert result == {
        "ok": True,
        "path": "main.py",
        "chars": len("\nsecond"),
    }


def test_execute_appends_content_without_extra_newline_when_existing_file_ends_with_newline(
    tool,
    root,
):
    path = root / "main.py"
    path.write_text("first\n", encoding="utf-8")

    tool.execute({"path": "main.py", "content": "second"})

    assert path.read_text(encoding="utf-8") == "first\nsecond"


def test_execute_appends_content_without_extra_newline_when_file_is_empty(
    tool,
    root,
):
    path = root / "main.py"
    path.write_text("", encoding="utf-8")

    tool.execute({"path": "main.py", "content": "first"})

    assert path.read_text(encoding="utf-8") == "first"


def test_execute_appends_multiple_content_blocks(tool, root):
    tool.execute({"path": "main.py", "content": "first"})
    tool.execute({"path": "main.py", "content": "second"})
    tool.execute({"path": "main.py", "content": "third"})

    assert (root / "main.py").read_text(encoding="utf-8") == ("first\nsecond\nthird")


def test_execute_preserves_existing_newlines(tool, root):
    path = root / "main.py"
    path.write_text("first\n\n", encoding="utf-8")

    tool.execute({"path": "main.py", "content": "second"})

    assert path.read_text(encoding="utf-8") == "first\n\nsecond"


def test_execute_appends_empty_content(tool, root):
    path = root / "main.py"
    path.write_text("first", encoding="utf-8")

    result = tool.execute({"path": "main.py", "content": ""})

    assert path.read_text(encoding="utf-8") == "first\n"
    assert result == {
        "ok": True,
        "path": "main.py",
        "chars": 1,
    }


def test_execute_returns_content_length_including_inserted_newline(tool, root):
    path = root / "main.py"
    path.write_text("first", encoding="utf-8")

    result = tool.execute({"path": "main.py", "content": "second"})

    assert result["chars"] == len("\nsecond")


@pytest.mark.parametrize(
    ("path", "content"),
    [
        (None, "content"),
        (123, "content"),
        ("main.py", None),
        ("main.py", 123),
    ],
)
def test_execute_rejects_non_string_arguments(tool, path, content):
    with pytest.raises(TypeError, match="'path' and 'content' must be strings"):
        tool.execute({"path": path, "content": content})


def test_execute_rejects_path_outside_workspace(tool, root):
    outside_file = root.parent / "outside.py"

    with pytest.raises(ValueError, match="Path must be workspace-relative"):
        tool.execute(
            {
                "path": "../outside.py",
                "content": "malicious",
            }
        )

    assert not outside_file.exists()


def test_execute_rejects_absolute_path_outside_workspace(tool, root):
    outside_file = root.parent / "outside.py"

    with pytest.raises(ValueError, match="Path must be workspace-relative"):
        tool.execute(
            {
                "path": str(outside_file),
                "content": "malicious",
            }
        )

    assert not outside_file.exists()


def test_execute_rejects_symlink_outside_workspace(tool, root, tmp_path):
    outside_dir = tmp_path.parent / "outside"
    outside_dir.mkdir(exist_ok=True)
    symlink = root / "external"
    symlink.symlink_to(outside_dir, target_is_directory=True)

    with pytest.raises(ValueError, match="Path must be workspace-relative"):
        tool.execute(
            {
                "path": "external/file.py",
                "content": "malicious",
            }
        )

    assert not (outside_dir / "file.py").exists()


def test_execute_supports_unicode_content(tool, root):
    content = "Привет, мир! 你好！"

    result = tool.execute({"path": "main.py", "content": content})

    assert (root / "main.py").read_text(encoding="utf-8") == content
    assert result["chars"] == len(content)


def test_execute_supports_unicode_path(tool, root):
    result = tool.execute(
        {
            "path": "проект/файл.py",
            "content": "print('hello')",
        }
    )

    assert (root / "проект/файл.py").read_text(encoding="utf-8") == ("print('hello')")
    assert result["path"] == "проект/файл.py"


def test_execute_does_not_follow_symlink_inside_workspace(tool, root):
    target = root / "target.py"
    target.write_text("first", encoding="utf-8")
    symlink = root / "link.py"
    symlink.symlink_to(target)

    tool.execute({"path": "link.py", "content": "second"})

    assert target.read_text(encoding="utf-8") == "first\nsecond"
