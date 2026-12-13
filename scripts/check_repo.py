"""Validate kar-plain plugin manifests, SKILL.md frontmatter, and README relative links."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent.parent

MD_LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)(?:\s+[^)]*)?\)")
HTML_ATTR_RE = re.compile(r"""(?:href|src)\s*=\s*["']([^"']+)["']""", re.IGNORECASE)
EXTERNAL_SCHEME_RE = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*:")


def fail(errors: list[str], message: str) -> None:
    errors.append(message)


def check_manifests(errors: list[str]) -> None:
    marketplace_path = ROOT / ".claude-plugin" / "marketplace.json"
    plugin_path = ROOT / "plugins" / "kar-plain" / ".claude-plugin" / "plugin.json"

    try:
        marketplace = json.loads(marketplace_path.read_text(encoding="utf-8"))
    except Exception as exc:
        fail(errors, f"{marketplace_path.relative_to(ROOT)}: invalid JSON ({exc})")
        return

    try:
        plugin = json.loads(plugin_path.read_text(encoding="utf-8"))
    except Exception as exc:
        fail(errors, f"{plugin_path.relative_to(ROOT)}: invalid JSON ({exc})")
        return

    for key in ("name", "owner", "plugins"):
        if key not in marketplace:
            fail(errors, f"marketplace.json missing required key: {key}")

    if not isinstance(marketplace.get("owner"), dict) or not marketplace["owner"].get("name"):
        fail(errors, "marketplace.json missing owner.name")

    plugins = marketplace.get("plugins")
    if not isinstance(plugins, list) or not plugins:
        fail(errors, "marketplace.json plugins must be a non-empty list")
    else:
        for entry in plugins:
            if not isinstance(entry, dict):
                fail(errors, "marketplace.json plugin entry must be an object")
                continue
            source = entry.get("source")
            if not isinstance(source, str) or not source:
                fail(errors, "marketplace.json plugin entry missing source")
                continue
            resolved = (ROOT / source).resolve()
            if not resolved.exists():
                fail(errors, f"marketplace.json plugin source does not exist: {source}")
            if not resolved.is_relative_to(ROOT):
                fail(errors, f"marketplace.json plugin source escapes repo root: {source}")

    for key in ("name", "version", "description", "author"):
        if key not in plugin:
            fail(errors, f"plugin.json missing required key: {key}")
    if not isinstance(plugin.get("author"), dict) or not plugin["author"].get("name"):
        fail(errors, "plugin.json missing author.name")

    plugin_names = {p.get("name") for p in plugins if isinstance(p, dict)} if isinstance(plugins, list) else set()
    if plugin.get("name") not in plugin_names:
        fail(errors, f"plugin.json name {plugin.get('name')!r} not listed in marketplace.json")


def check_skill_frontmatter(errors: list[str]) -> None:
    skill_path = ROOT / "plugins" / "kar-plain" / "skills" / "kar-plain" / "SKILL.md"
    if not skill_path.is_file():
        fail(errors, f"missing skill file: {skill_path.relative_to(ROOT)}")
        return

    text = skill_path.read_text(encoding="utf-8")
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        fail(errors, "SKILL.md must start with YAML frontmatter delimiter '---'")
        return

    end_index = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_index = idx
            break
    if end_index is None:
        fail(errors, "SKILL.md frontmatter is missing closing '---'")
        return

    fields: dict[str, str] = {}
    for line in lines[1:end_index]:
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if ":" not in stripped:
            fail(errors, f"SKILL.md frontmatter invalid line: {line!r}")
            continue
        key, value = stripped.split(":", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key in fields:
            fail(errors, f"SKILL.md frontmatter duplicate key: {key}")
        fields[key] = value

    if fields.get("name") != "kar-plain":
        fail(errors, f"SKILL.md frontmatter name must be 'kar-plain', got {fields.get('name')!r}")
    if not fields.get("description"):
        fail(errors, "SKILL.md frontmatter description must be non-empty")


def check_readme_links(errors: list[str]) -> None:
    for name in ("README.md", "README.en.md"):
        readme_path = ROOT / name
        if not readme_path.is_file():
            fail(errors, f"missing {name}")
            continue

        content = readme_path.read_text(encoding="utf-8")
        # Strip fenced code blocks before scanning links.
        content_no_code = re.sub(r"```.*?```", "", content, flags=re.DOTALL)
        targets = MD_LINK_RE.findall(content_no_code) + HTML_ATTR_RE.findall(content_no_code)

        for raw_target in targets:
            target = raw_target.strip().strip("<>")
            if not target or target.startswith("#") or EXTERNAL_SCHEME_RE.match(target) or target.startswith("//"):
                continue
            path_part = unquote(target.split("#", 1)[0].split("?", 1)[0])
            if not path_part:
                continue
            resolved = (readme_path.parent / path_part).resolve()
            if not resolved.is_relative_to(ROOT):
                fail(errors, f"{name}: relative link escapes repo root: {raw_target}")
            elif not resolved.exists():
                fail(errors, f"{name}: broken relative link: {raw_target}")


def main() -> int:
    errors: list[str] = []
    check_manifests(errors)
    check_skill_frontmatter(errors)
    check_readme_links(errors)

    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1

    print("All kar-plain repository checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
