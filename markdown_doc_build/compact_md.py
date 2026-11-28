"""Compact Markdown links and tables while preserving fenced and inline code."""

import posixpath
import re
from pathlib import Path


ROOT = Path("markdown_docs")
FENCE_RE = re.compile(r"^(?:[ \t]*>[ \t]?)*[ \t]*(`{3,}|~{3,})([^\r\n]*)")
# Consume escaped characters before looking for an opening backtick run.
# A closing run must have exactly the same length as the opening run.
INLINE_RE = re.compile(
    r"\\[\s\S]|(?P<code>(?<!`)(?P<ticks>`+)(?!`)"
    r"(?:(?!\r?\n[ \t]*\r?\n)[\s\S])*?(?<!`)(?P=ticks)(?!`))"
)
# Labels may wrap within a paragraph, including inside one nested bracket pair.
LABEL_CHAR = r"(?:[^\[\]\r\n]|\r?\n(?![ \t]*(?:>[ \t]*)*(?:\r?\n|$)))"
LINK_RE = re.compile(
    rf"(?<!!)\[((?:{LABEL_CHAR}|\[{LABEL_CHAR}*\])*)\]"
    r"\(([^)\s]+)(\s+\"[^\"]*\")?\)"
)
LOCAL_MD_RE = re.compile(r"(?!(?:[a-zA-Z][a-zA-Z0-9+.-]*:|//))([^#?]+\.md)(?:#.*)?$")
TABLE_RE = re.compile(r"^([ \t]*)(\|[^\r\n]*)(\r?\n)?$", re.MULTILINE)
DELIMITER_RE = re.compile(r"\|(?:[ \t]*:?-+:?[ \t]*\|)+[ \t]*$")


def compact_link(match):
    label, target, title = match.groups()
    local = LOCAL_MD_RE.fullmatch(target)
    if local is None:
        return match.group(0)
    path = local.group(1)
    if posixpath.basename(path).startswith("class_"):
        return label
    return f"[{label}]({path}{title or ''})"


def compact_table(match):
    indent, row, newline = match.groups()
    if DELIMITER_RE.fullmatch(row):
        row = re.sub(r"[ \t]*(:?)-+(:?)[ \t]*", r"\1---\2", row).rstrip(" \t")
    else:
        row = re.sub(r"(?<=\|)[ \t]+|[ \t]+(?=\|)", " ", row)
    return indent + row + (newline or "")


def compact_prose(text):
    # Mask inline code during rewriting, including code inside link labels.
    # Preserve line breaks so tables are still detected on the original lines.
    marker = "\0"
    while marker in text:
        marker += "\0"
    code = []

    def save_code(match):
        code.append(match.group(0))
        return f"{marker}{len(code) - 1}{marker}"

    def protect(match):
        span = match.group("code")
        if span is None:
            return match.group(0)
        return re.sub(r"[^\r\n]+", save_code, span)

    text = INLINE_RE.sub(protect, text)
    text = LINK_RE.sub(compact_link, text)
    text = TABLE_RE.sub(compact_table, text)
    token_re = re.compile(re.escape(marker) + r"(\d+)" + re.escape(marker))
    return token_re.sub(lambda match: code[int(match.group(1))], text)


def compact_text(text):
    output = []
    prose = []
    fence = ""
    for line in text.splitlines(keepends=True):
        match = FENCE_RE.match(line)
        if fence:
            output.append(line)
            if (match and match.group(1)[0] == fence[0]
                    and len(match.group(1)) >= len(fence)
                    and not match.group(2).strip()):
                fence = ""
        elif match and not (match.group(1)[0] == "`" and "`" in match.group(2)):
            output.append(compact_prose("".join(prose)))
            prose.clear()
            output.append(line)
            fence = match.group(1)
        else:
            prose.append(line)
    output.append(compact_prose("".join(prose)))
    return "".join(output)


def main():
    changed = 0
    before = 0
    after = 0
    for path in sorted(ROOT.rglob("*.md")):
        with path.open(encoding="utf-8", newline="") as stream:
            original = stream.read()
        compacted = compact_text(original)
        before += len(original)
        after += len(compacted)
        if compacted != original:
            with path.open("w", encoding="utf-8", newline="") as stream:
                stream.write(compacted)
            changed += 1

    saved = before - after
    percent = saved / before * 100 if before else 0
    print(f"compacted files: {changed}")
    print(f"characters: {before} -> {after} (saved {saved}, {percent:.2f}%)")


if __name__ == "__main__":
    main()
