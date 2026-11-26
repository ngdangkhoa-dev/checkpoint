"""Tests for Checkpoint — run with real temp dirs and real git repos."""

import subprocess
from pathlib import Path

import pytest

from checkpoint.cli import ALL_HEADINGS, main

GIT_ENV = {
    "GIT_AUTHOR_NAME": "Test",
    "GIT_AUTHOR_EMAIL": "test@example.com",
    "GIT_COMMITTER_NAME": "Test",
    "GIT_COMMITTER_EMAIL": "test@example.com",
}


def section(text: str, heading: str) -> str:
    """Return the body of one '## heading' section (without the heading)."""
    marker = f"## {heading}"
    assert marker in text, f"missing section {heading!r}"
    rest = text.split(marker, 1)[1]
    nxt = rest.find("\n## ")
    return rest if nxt == -1 else rest[:nxt]


def git(cwd: Path, *args: str) -> None:
    subprocess.run(
        ["git", *args], cwd=str(cwd), env={**__import__("os").environ, **GIT_ENV},
        check=True, capture_output=True, text=True,
    )


@pytest.fixture()
def plain_dir(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    return tmp_path


@pytest.fixture()
def git_repo(tmp_path, monkeypatch):
    git(tmp_path, "init")
    (tmp_path / "app.py").write_text("print('v1')\n", encoding="utf-8")
    git(tmp_path, "add", ".")
    git(tmp_path, "commit", "-m", "first commit")
    monkeypatch.chdir(tmp_path)
    return tmp_path


def test_new_creates_all_seven_sections(plain_dir):
    assert main(["new"]) == 0
    text = (plain_dir / "CHECKPOINT.md").read_text(encoding="utf-8")
    assert len(ALL_HEADINGS) == 7
    for heading in ALL_HEADINGS:
        assert f"## {heading}" in text


def test_new_flags_land_in_the_right_sections(plain_dir):
    assert main([
        "new",
        "--done", "Xong việc A",
        "--done", "Xong việc B",
        "--doing", "Đang làm C",
        "--blocked", "Kẹt ở D",
        "--next", "Tiếp theo E",
        "--decision", "Đã chốt F",
    ]) == 0
    text = (plain_dir / "CHECKPOINT.md").read_text(encoding="utf-8")
    assert "- Xong việc A" in section(text, "Đã xong")
    assert "- Xong việc B" in section(text, "Đã xong")
    assert "- Đang làm C" in section(text, "Đang làm")
    assert "- Kẹt ở D" in section(text, "Đang kẹt")
    assert "- Tiếp theo E" in section(text, "Bước tiếp theo")
    assert "- Đã chốt F" in section(text, "Quyết định quan trọng")
    # Nothing leaked into a wrong section.
    assert "Xong việc A" not in section(text, "Đang làm")
    assert "Đang làm C" not in section(text, "Đã xong")


def test_new_without_git_still_creates_file(plain_dir):
    assert main(["new"]) == 0
    text = (plain_dir / "CHECKPOINT.md").read_text(encoding="utf-8")
    assert "không phải git repo" in section(text, "Bối cảnh tự động")


def test_rerun_preserves_handwritten_and_refreshes_auto(git_repo):
    assert main(["new", "--done", "Việc từ cờ"]) == 0

    # Simulate the user hand-editing one section between runs.
    path = git_repo / "CHECKPOINT.md"
    text = path.read_text(encoding="utf-8")
    text = text.replace(
        "## Đang làm\n", "## Đang làm\n\nDòng viết tay quan trọng — không được mất.\n", 1
    )
    path.write_text(text, encoding="utf-8")

    # New work happens: a second commit lands.
    (git_repo / "app.py").write_text("print('v2')\n", encoding="utf-8")
    git(git_repo, "add", "app.py")
    git(git_repo, "commit", "-m", "second commit marker")

    assert main(["new", "--next", "Bước mới thêm sau"]) == 0
    text = path.read_text(encoding="utf-8")

    # Hand-written content survived the re-run.
    assert "Dòng viết tay quan trọng — không được mất." in section(text, "Đang làm")
    # Earlier flag bullet survived too.
    assert "- Việc từ cờ" in section(text, "Đã xong")
    # New flag bullet appended on the re-run.
    assert "- Bước mới thêm sau" in section(text, "Bước tiếp theo")
    # Auto context was refreshed: the second commit is now listed.
    assert "second commit marker" in section(text, "Bối cảnh tự động")


def test_auto_section_shows_branch_and_dirty_files(git_repo):
    (git_repo / "dirty.txt").write_text("chưa commit\n", encoding="utf-8")
    assert main(["new"]) == 0
    text = (git_repo / "CHECKPOINT.md").read_text(encoding="utf-8")
    auto = section(text, "Bối cảnh tự động")
    assert "first commit" in auto
    assert "dirty.txt" in auto


def test_show_without_file_guides_to_new(plain_dir, capsys):
    assert main(["show"]) == 1
    out = capsys.readouterr().out
    assert "checkpoint new" in out


def test_show_prints_existing_file(plain_dir, capsys):
    assert main(["new", "--done", "Việc để show"]) == 0
    capsys.readouterr()
    assert main(["show"]) == 0
    out = capsys.readouterr().out
    assert "Việc để show" in out
    assert "## Bối cảnh tự động" in out
