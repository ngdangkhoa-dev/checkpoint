"""Checkpoint CLI.

`checkpoint new` creates or refreshes CHECKPOINT.md in the current
directory. Hand-written sections are preserved verbatim across runs; only
the auto-generated context section (git state + timestamp) is rebuilt.

`checkpoint show` prints CHECKPOINT.md to the terminal.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from datetime import datetime
from pathlib import Path

FILENAME = "CHECKPOINT.md"

# (flag key, heading, hint comment for a freshly created empty section)
MANUAL_SECTIONS = [
    ("done", "Đã xong", 'Ghi tay vào đây, hoặc: checkpoint new --done "…"'),
    ("doing", "Đang làm", 'Ghi tay vào đây, hoặc: checkpoint new --doing "…"'),
    ("blocked", "Đang kẹt", 'Ghi tay vào đây, hoặc: checkpoint new --blocked "…"'),
    ("next", "Bước tiếp theo", 'Ghi tay vào đây, hoặc: checkpoint new --next "…"'),
    ("decision", "Quyết định quan trọng", 'Ghi tay vào đây, hoặc: checkpoint new --decision "…"'),
    ("verify", "Cách kiểm chứng", "Ghi tay vào đây: lệnh test, bước chạy thử, tiêu chí đạt."),
]
AUTO_HEADING = "Bối cảnh tự động"
ALL_HEADINGS = [h for _, h, _ in MANUAL_SECTIONS] + [AUTO_HEADING]

UPDATED_PREFIX = "Cập nhật lần cuối:"


def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _git(args: list[str], cwd: Path) -> str | None:
    """Run a git command; return stripped stdout, or None on any failure."""
    try:
        result = subprocess.run(
            ["git", *args],
            cwd=str(cwd),
            capture_output=True,
            text=True,
            timeout=10,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return None
    if result.returncode != 0:
        return None
    return result.stdout.strip()


def build_auto_section(cwd: Path) -> list[str]:
    """Lines of the auto-generated context section (without the heading)."""
    lines = [
        "<!-- Mục này do Checkpoint tự sinh mỗi lần chạy `checkpoint new` — sửa tay sẽ bị ghi đè. -->",
        "",
        f"- Sinh lúc: {_now()}",
        f"- Thư mục: {cwd}",
    ]
    inside = _git(["rev-parse", "--is-inside-work-tree"], cwd)
    if inside != "true":
        lines.append("- Git: không phải git repo.")
        return lines

    branch = _git(["branch", "--show-current"], cwd)
    if branch:
        lines.append(f"- Nhánh hiện tại: `{branch}`")
    else:
        lines.append("- Nhánh hiện tại: (không xác định được)")

    log = _git(["log", "-5", "--pretty=format:%h %s"], cwd)
    lines.append("- Commit gần nhất:")
    if log:
        for entry in log.splitlines():
            lines.append(f"  - `{entry}`")
    else:
        lines.append("  - (chưa có commit nào)")

    status = _git(["status", "--porcelain"], cwd)
    lines.append("- File đang thay đổi:")
    if status:
        for entry in status.splitlines():
            lines.append(f"  - `{entry}`")
    else:
        lines.append("  - (sạch — không có thay đổi chưa commit)")
    return lines


def parse_document(text: str) -> tuple[list[str], dict[str, list[str]], list[tuple[str, list[str]]]]:
    """Split an existing CHECKPOINT.md into (preamble, known sections, unknown sections).

    Section content is kept verbatim (only leading/trailing blank lines are
    trimmed so the rebuilt file stays tidy).
    """
    preamble: list[str] = []
    known: dict[str, list[str]] = {}
    unknown: list[tuple[str, list[str]]] = []
    current: list[str] | None = None
    current_is_known = False

    for line in text.splitlines():
        if line.startswith("## "):
            heading = line[3:].strip()
            current = []
            if heading in ALL_HEADINGS:
                known[heading] = current
                current_is_known = True
            else:
                unknown.append((heading, current))
                current_is_known = False
            continue
        if current is None:
            preamble.append(line)
        else:
            current.append(line)

    def trim(lines: list[str]) -> list[str]:
        out = list(lines)
        while out and not out[0].strip():
            out.pop(0)
        while out and not out[-1].strip():
            out.pop()
        return out

    preamble = trim(preamble)
    known = {h: trim(c) for h, c in known.items()}
    unknown = [(h, trim(c)) for h, c in unknown]
    return preamble, known, unknown


def default_preamble(now: str) -> list[str]:
    return [
        "# CHECKPOINT — Biên bản bàn giao",
        "",
        "> File này do Checkpoint (`checkpoint new`) tạo và cập nhật.",
        "> Các mục tay được giữ nguyên khi chạy lại — chỉ mục \"Bối cảnh tự động\" được làm mới.",
        "> Phiên làm việc sau (người hoặc AI) đọc file này là nắm được toàn cảnh.",
        "",
        f"Tạo lúc: {now}",
        f"{UPDATED_PREFIX} {now}",
    ]


def refresh_preamble(preamble: list[str], now: str) -> list[str]:
    out = []
    replaced = False
    for line in preamble:
        if line.startswith(UPDATED_PREFIX):
            out.append(f"{UPDATED_PREFIX} {now}")
            replaced = True
        else:
            out.append(line)
    if not replaced:
        out.append(f"{UPDATED_PREFIX} {now}")
    return out


def cmd_new(args: argparse.Namespace) -> int:
    cwd = Path.cwd()
    path = cwd / FILENAME
    now = _now()
    created = not path.exists()

    if created:
        preamble = default_preamble(now)
        known: dict[str, list[str]] = {}
        unknown: list[tuple[str, list[str]]] = []
    else:
        preamble, known, unknown = parse_document(path.read_text(encoding="utf-8"))
        preamble = refresh_preamble(preamble, now)

    flag_values: dict[str, list[str]] = {
        key: (getattr(args, key, None) or []) for key, _, _ in MANUAL_SECTIONS
    }

    out: list[str] = []
    out.extend(preamble)
    out.append("")

    for key, heading, hint in MANUAL_SECTIONS:
        out.append(f"## {heading}")
        out.append("")
        content = known.get(heading, [])
        if not content:
            content = [f"<!-- {hint} -->"]
        out.extend(content)
        for item in flag_values[key]:
            out.append(f"- {item}")
        out.append("")

    for heading, content in unknown:
        out.append(f"## {heading}")
        out.append("")
        out.extend(content)
        out.append("")

    out.append(f"## {AUTO_HEADING}")
    out.append("")
    out.extend(build_auto_section(cwd))
    out.append("")

    path.write_text("\n".join(out), encoding="utf-8")
    verb = "Đã tạo" if created else "Đã cập nhật"
    print(f"{verb} {FILENAME} — bối cảnh tự động đã làm mới, nội dung tay được giữ nguyên.")
    return 0


def cmd_show(_args: argparse.Namespace) -> int:
    path = Path.cwd() / FILENAME
    if not path.exists():
        print(
            f"Chưa có {FILENAME} ở thư mục này. "
            "Chạy `checkpoint new` để tạo biên bản bàn giao."
        )
        return 1
    print(path.read_text(encoding="utf-8"), end="")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="checkpoint",
        description="Session handoff notes your next AI session can actually use.",
    )
    parser.add_argument("--version", action="version", version="%(prog)s 0.1.0")
    sub = parser.add_subparsers(dest="command", required=True)

    p_new = sub.add_parser("new", help="Tạo hoặc cập nhật CHECKPOINT.md")
    for key, heading, _ in MANUAL_SECTIONS:
        if key == "verify":
            continue
        p_new.add_argument(
            f"--{key}",
            action="append",
            metavar="TEXT",
            help=f'Thêm một dòng vào mục "{heading}" (dùng nhiều lần được)',
        )
    p_new.set_defaults(func=cmd_new)

    p_show = sub.add_parser("show", help="In CHECKPOINT.md ra terminal")
    p_show.set_defaults(func=cmd_show)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
