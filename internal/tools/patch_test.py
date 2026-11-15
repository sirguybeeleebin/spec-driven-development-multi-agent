import pytest

from internal.models import Tools
from internal.tools.patch import PatchTool


@pytest.fixture
def root(tmp_path):
    return tmp_path


@pytest.fixture
def tool(root):
    return PatchTool(root=root)


def test_name_returns_patch_tool_name(tool):
    assert tool.name == Tools.PATCH


def test_get_openai_schema_returns_expected_schema(tool):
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


def test_execute_replaces_single_occurrence(tool, root):
    path = root / "main.py"
    path.write_text("print('old')", encoding="utf-8")

    result = tool.execute(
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


def test_execute_replaces_all_occurrences(tool, root):
    path = root / "main.py"
    path.write_text("old old old", encoding="utf-8")

    result = tool.execute(
        {
            "path": "main.py",
            "search": "old",
            "replace": "new",
        }
    )

    assert path.read_text(encoding="utf-8") == "new new new"
    assert result["chars"] == len("new new new")


def test_execute_replaces_multiline_text(tool, root):
    path = root / "main.py"
    path.write_text(
        "def old():\n    return 1\n",
        encoding="utf-8",
    )

    tool.execute(
        {
            "path": "main.py",
            "search": "def old():\n    return 1",
            "replace": "def new():\n    return 2",
        }
    )

    assert path.read_text(encoding="utf-8") == ("def new():\n    return 2\n")


def test_execute_preserves_unmatched_content(tool, root):
    path = root / "main.py"
    original = "first\nsecond\nthird\n"
    path.write_text(original, encoding="utf-8")

    tool.execute(
        {
            "path": "main.py",
            "search": "second",
            "replace": "updated",
        }
    )

    assert path.read_text(encoding="utf-8") == "first\nupdated\nthird\n"


def test_execute_removes_matching_text(tool, root):
    path = root / "main.py"
    path.write_text("first old second", encoding="utf-8")

    tool.execute(
        {
            "path": "main.py",
            "search": "old ",
            "replace": "",
        }
    )

    assert path.read_text(encoding="utf-8") == "first second"


def test_execute_replaces_text_with_empty_string(tool, root):
    path = root / "main.py"
    path.write_text("old", encoding="utf-8")

    result = tool.execute(
        {
            "path": "main.py",
            "search": "old",
            "replace": "",
        }
    )

    assert path.read_text(encoding="utf-8") == ""
    assert result["chars"] == 0


def test_execute_returns_original_content_when_search_does_not_match(
    tool,
    root,
):
    path = root / "main.py"
    original = "print('hello')"
    path.write_text(original, encoding="utf-8")

    result = tool.execute(
        {
            "path": "main.py",
            "search": "missing",
            "replace": "new",
        }
    )

    assert path.read_text(encoding="utf-8") == original
    assert result == {
        "ok": True,
        "path": "main.py",
        "chars": len(original),
    }


def test_execute_does_not_change_file_when_search_does_not_match(
    tool,
    root,
    monkeypatch,
):
    path = root / "main.py"
    path.write_text("original", encoding="utf-8")

    def fail_write_text(*args, **kwargs):
        pytest.fail("write_text must not be called")

    monkeypatch.setattr(path.__class__, "write_text", fail_write_text)

    result = tool.execute(
        {
            "path": "main.py",
            "search": "missing",
            "replace": "new",
        }
    )

    assert result["ok"] is True


def test_execute_uses_case_sensitive_matching(tool, root):
    path = root / "main.py"
    path.write_text("Hello hello HELLO", encoding="utf-8")

    tool.execute(
        {
            "path": "main.py",
            "search": "hello",
            "replace": "world",
        }
    )

    assert path.read_text(encoding="utf-8") == "Hello world HELLO"


def test_execute_matches_whitespace_exactly(tool, root):
    path = root / "main.py"
    path.write_text("value =  1\nvalue = 1\n", encoding="utf-8")

    tool.execute(
        {
            "path": "main.py",
            "search": "value =  1",
            "replace": "value = 2",
        }
    )

    assert path.read_text(encoding="utf-8") == "value = 2\nvalue = 1\n"


def test_execute_supports_unicode_content(tool, root):
    path = root / "main.py"
    path.write_text("Привет, мир! 你好！", encoding="utf-8")

    tool.execute(
        {
            "path": "main.py",
            "search": "Привет",
            "replace": "Здравствуйте",
        }
    )

    assert path.read_text(encoding="utf-8") == "Здравствуйте, мир! 你好！"


def test_execute_supports_unicode_path(tool, root):
    path = root / "проект" / "файл.py"
    path.parent.mkdir()
    path.write_text("old", encoding="utf-8")

    result = tool.execute(
        {
            "path": "проект/файл.py",
            "search": "old",
            "replace": "new",
        }
    )

    assert path.read_text(encoding="utf-8") == "new"
    assert result["path"] == "проект/файл.py"


def test_execute_rejects_empty_search(tool, root):
    path = root / "main.py"
    path.write_text("content", encoding="utf-8")

    with pytest.raises(ValueError, match="search must not be empty"):
        tool.execute(
            {
                "path": "main.py",
                "search": "",
                "replace": "new",
            }
        )


@pytest.mark.parametrize(
    ("path", "search", "replace", "message"),
    [
        (None, "old", "new", "'path' must be a string"),
        (123, "old", "new", "'path' must be a string"),
        ("main.py", None, "new", "'search' must be a string"),
        ("main.py", 123, "new", "'search' must be a string"),
        ("main.py", "old", None, "'replace' must be a string"),
        ("main.py", "old", 123, "'replace' must be a string"),
    ],
)
def test_execute_rejects_non_string_arguments(
    tool,
    path,
    search,
    replace,
    message,
):
    with pytest.raises(TypeError, match=message):
        tool.execute(
            {
                "path": path,
                "search": search,
                "replace": replace,
            }
        )


def test_execute_raises_file_not_found_error(tool):
    with pytest.raises(FileNotFoundError):
        tool.execute(
            {
                "path": "missing.py",
                "search": "old",
                "replace": "new",
            }
        )


def test_execute_rejects_path_outside_workspace(tool, root):
    outside_path = root.parent / "outside.py"

    with pytest.raises(ValueError, match="path must be inside workspace"):
        tool.execute(
            {
                "path": "../outside.py",
                "search": "old",
                "replace": "new",
            }
        )

    assert not outside_path.exists()


def test_execute_rejects_absolute_path_outside_workspace(tool, root):
    outside_path = root.parent / "outside.py"

    with pytest.raises(ValueError, match="path must be inside workspace"):
        tool.execute(
            {
                "path": str(outside_path),
                "search": "old",
                "replace": "new",
            }
        )

    assert not outside_path.exists()


def test_execute_rejects_symlink_outside_workspace(tool, root, tmp_path):
    outside_dir = tmp_path.parent / "outside"
    outside_dir.mkdir(exist_ok=True)
    symlink = root / "external"
    symlink.symlink_to(outside_dir, target_is_directory=True)

    with pytest.raises(ValueError, match="path must be inside workspace"):
        tool.execute(
            {
                "path": "external/file.py",
                "search": "old",
                "replace": "new",
            }
        )

    assert not (outside_dir / "file.py").exists()


def test_execute_returns_character_count_after_replacement(tool, root):
    path = root / "main.py"
    path.write_text("old old", encoding="utf-8")

    result = tool.execute(
        {
            "path": "main.py",
            "search": "old",
            "replace": "replacement",
        }
    )

    expected = "replacement replacement"
    assert result["chars"] == len(expected)
    assert path.read_text(encoding="utf-8") == expected


def test_execute_preserves_file_when_replacement_is_identical(tool, root):
    path = root / "main.py"
    original = "old content"
    path.write_text(original, encoding="utf-8")

    result = tool.execute(
        {
            "path": "main.py",
            "search": "old",
            "replace": "old",
        }
    )

    assert path.read_text(encoding="utf-8") == original
    assert result["chars"] == len(original)
