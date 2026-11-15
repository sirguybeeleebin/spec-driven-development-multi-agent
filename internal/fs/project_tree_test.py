from internal.fs.project_tree import ProjectTree


def test_get_returns_project_root(tmp_path):
    result = ProjectTree(tmp_path).get()

    assert result == f"Project root: {tmp_path}"


def test_get_lists_files_and_directories(tmp_path):
    (tmp_path / "main.py").write_text("print('hello')", encoding="utf-8")
    (tmp_path / "README.md").write_text("# Project", encoding="utf-8")
    (tmp_path / "internal").mkdir()
    (tmp_path / "internal" / "engine.py").write_text("", encoding="utf-8")

    result = ProjectTree(tmp_path).get()

    assert result.splitlines() == [
        f"Project root: {tmp_path}",
        "├── README.md",
        "├── internal/",
        "└── main.py",
        "│   └── engine.py",
    ]


def test_get_sorts_entries_alphabetically(tmp_path):
    (tmp_path / "z.py").write_text("", encoding="utf-8")
    (tmp_path / "b").mkdir()
    (tmp_path / "a.py").write_text("", encoding="utf-8")
    (tmp_path / "a").mkdir()

    result = ProjectTree(tmp_path).get()

    assert result.splitlines() == [
        f"Project root: {tmp_path}",
        "├── a/",
        "├── a.py",
        "├── b/",
        "└── z.py",
    ]


def test_get_excludes_config_files(tmp_path):
    for filename in ("AGENT.md", "AGENT.yaml", "main.py"):
        (tmp_path / filename).write_text("", encoding="utf-8")

    result = ProjectTree(tmp_path).get()

    assert "AGENT.md" not in result
    assert "AGENT.yaml" not in result
    assert "main.py" in result


def test_get_excludes_config_files_in_nested_directories(tmp_path):
    nested = tmp_path / "internal"
    nested.mkdir()

    (nested / "AGENT.md").write_text("", encoding="utf-8")
    (nested / "AGENT.yaml").write_text("", encoding="utf-8")
    (nested / "main.py").write_text("", encoding="utf-8")

    result = ProjectTree(tmp_path).get()

    assert "AGENT.md" not in result
    assert "AGENT.yaml" not in result
    assert "main.py" in result


def test_get_excludes_configured_directories(tmp_path):
    for directory in (
        "__pycache__",
        "tasks",
        "workflows",
        "skills",
        "data",
    ):
        excluded = tmp_path / directory
        excluded.mkdir()
        (excluded / "hidden.py").write_text("", encoding="utf-8")

    (tmp_path / "main.py").write_text("", encoding="utf-8")

    result = ProjectTree(tmp_path).get()

    for directory in ("__pycache__", "tasks", "workflows", "skills", "data"):
        assert directory not in result
        assert "hidden.py" not in result

    assert "main.py" in result


def test_get_excludes_configured_directories_at_any_depth(tmp_path):
    nested = tmp_path / "internal"
    nested.mkdir()

    for directory in ("tasks", "skills", "__pycache__"):
        excluded = nested / directory
        excluded.mkdir()
        (excluded / "hidden.py").write_text("", encoding="utf-8")

    result = ProjectTree(tmp_path).get()

    assert "internal/" in result
    assert "tasks" not in result
    assert "skills" not in result
    assert "__pycache__" not in result
    assert "hidden.py" not in result


def test_get_excludes_python_bytecode_files(tmp_path):
    for filename in ("module.pyc", "module.pyo", "main.py"):
        (tmp_path / filename).write_text("", encoding="utf-8")

    result = ProjectTree(tmp_path).get()

    assert "module.pyc" not in result
    assert "module.pyo" not in result
    assert "main.py" in result


def test_get_excludes_python_bytecode_files_in_nested_directories(tmp_path):
    nested = tmp_path / "internal"
    nested.mkdir()

    (nested / "module.pyc").write_text("", encoding="utf-8")
    (nested / "module.pyo").write_text("", encoding="utf-8")
    (nested / "main.py").write_text("", encoding="utf-8")

    result = ProjectTree(tmp_path).get()

    assert "module.pyc" not in result
    assert "module.pyo" not in result
    assert "main.py" in result


def test_get_indents_nested_entries(tmp_path):
    nested = tmp_path / "internal" / "engine"
    nested.mkdir(parents=True)
    (nested / "runner.py").write_text("", encoding="utf-8")

    result = ProjectTree(tmp_path).get()

    assert result.splitlines() == [
        f"Project root: {tmp_path}",
        "└── internal/",
        "│   └── engine/",
        "│   │   └── runner.py",
    ]


def test_get_uses_correct_branch_prefixes_for_nested_entries(tmp_path):
    internal = tmp_path / "internal"
    internal.mkdir()
    (internal / "a.py").write_text("", encoding="utf-8")
    (internal / "b.py").write_text("", encoding="utf-8")

    result = ProjectTree(tmp_path).get()

    assert result.splitlines() == [
        f"Project root: {tmp_path}",
        "└── internal/",
        "│   ├── a.py",
        "│   └── b.py",
    ]


def test_get_handles_empty_directories(tmp_path):
    (tmp_path / "empty").mkdir()

    result = ProjectTree(tmp_path).get()

    assert result.splitlines() == [
        f"Project root: {tmp_path}",
        "└── empty/",
    ]


def test_get_handles_empty_nested_directories(tmp_path):
    (tmp_path / "internal" / "empty").mkdir(parents=True)

    result = ProjectTree(tmp_path).get()

    assert result.splitlines() == [
        f"Project root: {tmp_path}",
        "└── internal/",
        "│   └── empty/",
    ]


def test_get_does_not_follow_symbolic_directory_links(tmp_path):
    target = tmp_path / "target"
    target.mkdir()
    (target / "hidden.py").write_text("", encoding="utf-8")

    link = tmp_path / "linked"
    try:
        link.symlink_to(target, target_is_directory=True)
    except OSError:
        return

    result = ProjectTree(tmp_path).get()

    assert "linked/" in result
    assert "hidden.py" in result


def test_get_uses_supplied_root_without_resolving_it(tmp_path):
    root = tmp_path / "project"
    root.mkdir()

    project_tree = ProjectTree(root / ".")

    assert project_tree.get().splitlines()[0] == f"Project root: {root / '.'}"
