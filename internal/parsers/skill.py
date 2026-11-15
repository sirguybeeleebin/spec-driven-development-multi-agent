import re

_FRONTMATTER = re.compile(
    r"\A---[ \t]*\n(.*?)\n---[ \t]*\n",
    re.DOTALL,
)

_NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
_KEY = re.compile(r"[a-zA-Z][a-zA-Z0-9_-]*")

_MAX_NAME_LENGTH = 64
_MAX_DESCRIPTION_LENGTH = 1024


def parse_skill(text: str) -> dict:
    fm = _FRONTMATTER.match(text)

    if fm is None:
        raise ValueError("Skill: missing frontmatter block")

    meta: dict[str, str] = {}
    current_key: str | None = None
    current_lines: list[str] = []

    for raw_line in fm.group(1).splitlines():
        if not raw_line.strip():
            continue

        if raw_line[0] not in (" ", "\t") and ":" in raw_line:
            if current_key is not None:
                meta[current_key] = " ".join(current_lines).strip()

            key, _, value = raw_line.partition(":")
            key = key.strip()

            if not _KEY.fullmatch(key):
                raise ValueError(f"Skill: invalid frontmatter key: {key}")

            if key in meta or key == current_key:
                raise ValueError(f"Skill: duplicate frontmatter key: {key}")

            current_key = key
            current_lines = [value.strip()]

        elif current_key is not None and raw_line.startswith((" ", "\t")):
            current_lines.append(raw_line.strip())

        else:
            raise ValueError(f"Skill: invalid frontmatter line: {raw_line}")

    if current_key is not None:
        meta[current_key] = " ".join(current_lines).strip()

    for key in ("name", "description"):
        if key not in meta or not meta[key]:
            raise ValueError(f"Skill: missing or empty '{key}'")

    name = meta["name"]
    description = meta["description"]

    if len(name) > _MAX_NAME_LENGTH or not _NAME.fullmatch(name):
        raise ValueError("Skill: invalid name format")

    if len(description) > _MAX_DESCRIPTION_LENGTH:
        raise ValueError("Skill: description exceeds 1024 characters")

    content = text[fm.end() :].strip()

    if not content:
        raise ValueError("Skill: content cannot be empty")

    return {
        "name": name,
        "description": description,
        "content": content,
        "scripts": [],
        "references": [],
        "assets": [],
    }
