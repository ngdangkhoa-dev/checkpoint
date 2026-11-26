# Checkpoint 📝

**Session handoff notes your next AI session can actually use.**

Long AI coding sessions end. Context windows fill up, chats get compacted,
and the next session — human or AI — starts by asking *"so… where were we?"*

Checkpoint keeps one small file, `CHECKPOINT.md`, at the root of your
project: what is done, what is in progress, what is blocked, what the next
step is, and which decisions were made. Run one command before you stop;
the next session reads one file for 30 seconds and picks up exactly where
you left off.

```console
$ checkpoint new --done "Auth flow finished" --doing "Wiring the dyno graph" \
    --blocked "Waiting on the brand reply" --next "Run the full test suite"
Đã tạo CHECKPOINT.md — bối cảnh tự động đã làm mới, nội dung tay được giữ nguyên.

$ checkpoint show
```

## The one guarantee that matters

Running `checkpoint new` again **never overwrites what you wrote by hand**.
Only the auto-generated context section is rebuilt (current branch, last 5
commits, files with uncommitted changes, timestamp). Everything else —
including sections you renamed or added yourself — is preserved verbatim.
The flags *append* bullet points to their sections; they never replace them.

## The file format

`CHECKPOINT.md` has seven fixed sections. The headings are in Vietnamese
because Checkpoint was built for a real Vietnamese indie-studio workflow
(K-tech) — and because the headings double as stable anchors the tool uses
to find and preserve your hand-written content between runs. The content
inside each section is yours, in any language:

| Heading | Meaning |
|---|---|
| `## Đã xong` | Done — what has been finished |
| `## Đang làm` | In progress — what is currently being worked on |
| `## Đang kẹt` | Blocked — what is stuck, and on what |
| `## Bước tiếp theo` | Next steps — the immediate following actions |
| `## Quyết định quan trọng` | Important decisions — choices already made, so they are not re-litigated |
| `## Cách kiểm chứng` | How to verify — test commands, smoke checks, acceptance criteria |
| `## Bối cảnh tự động` | Auto context — regenerated on every run: generation time, directory, git branch, last 5 commits, dirty files. Outside a git repo it simply says so. |

## Install

```console
pip install git+https://github.com/ngdangkhoa-dev/checkpoint.git
```

Or from a clone:

```console
git clone https://github.com/ngdangkhoa-dev/checkpoint.git
cd checkpoint
pip install .
```

Requires Python 3.9+. Standard library only — no dependencies. Git is
optional: used (via subprocess) when present to fill the auto-context
section, never required.

## Usage

```console
# Create CHECKPOINT.md, or refresh its auto context on later runs
checkpoint new

# Append quick notes without opening an editor (each flag can repeat)
checkpoint new --done "Fixed the wheel bug" --done "Suite green" \
               --doing "Garage scene pass" \
               --blocked "Needs a real JZA80 model" \
               --next "Record the acceptance video" \
               --decision "Godot stays; no engine switch"

# Read the current handoff note
checkpoint show
```

## Why not just write notes in a random NOTES.md?

You can — until the file rots. Checkpoint's value is the *contract*: a
fixed structure the next session can rely on, flags that let both humans
and AI agents append structured updates without opening an editor, and an
auto-context block that is always fresh because the tool regenerates it.
The note stays trustworthy because the boring part maintains itself.

## Tiếng Việt (tóm tắt)

Checkpoint giữ một file `CHECKPOINT.md` ở gốc dự án: đã xong gì, đang làm
gì, đang kẹt đâu, bước tiếp theo là gì, đã chốt quyết định nào, kiểm chứng
bằng cách nào. Chạy `checkpoint new` trước khi nghỉ — phiên sau (người hay
AI) đọc 30 giây là làm tiếp đúng chỗ. Chạy lại bao nhiêu lần cũng không mất
nội dung viết tay; chỉ mục "Bối cảnh tự động" (nhánh git, 5 commit gần
nhất, file đang sửa dở, thời gian) được làm mới. Cờ `--done/--doing/
--blocked/--next/--decision` thêm ghi chú nhanh không cần mở editor.

## License

MIT © 2026 Nguyen Dang Khoa / K-tech
