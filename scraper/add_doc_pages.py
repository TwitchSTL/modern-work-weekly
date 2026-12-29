#!/usr/bin/env python3
"""
add_doc_pages.py - write the Microsoft Learn "page updated" entries into a
published post's Documentation Updates section.

The digest model only keeps documentation items where it can say what changed,
so it drops Learn pages, where only the update date is known. This adds them in
code. Safe to run twice: pages already linked in the post are skipped.

Usage:  python add_doc_pages.py [path/to/post.md]   (default: newest post)
"""

import logging
import re
import sys
from pathlib import Path

import learn_updates

log = logging.getLogger(__name__)

POSTS = Path(__file__).resolve().parent.parent / "site" / "content" / "posts"
HEADING = "## Documentation Updates"
GLUED_HEADING = re.compile(
    r"^[^.!?:;,]{10,100}? (?=(?:Learn|Find|Use|For|This article|Microsoft Defender provides)\b)"
)


def _plain(text):
    # No em dashes on the site, and nothing Hugo or Markdown could read as code.
    text = re.sub(r"\s*\u2014\s*", ", ", text).replace("\u2013", "-")
    return re.sub(r"[\[\]<>{}\\|*]", "", text).strip()


def _first_sentence(summary, title):
    """One clean sentence from the page summary, or nothing if it looks cut off."""
    text = _plain(summary)
    if text.startswith(title):  # many summaries open by repeating the heading
        text = text[len(title):].lstrip(" :.-")
    text = re.sub(r"^Summary\s+", "", text)
    # Some summaries run a page heading straight into the first sentence.
    text = GLUED_HEADING.sub("", text)
    m = re.match(r"(.{20,200}?[.!?])(\s|$)", text)
    if m:
        sentence = m.group(1)
    elif 20 <= len(text) <= 150:  # short descriptions often have no full stop
        sentence = f"{text}."
    else:
        return ""
    # "..." or an open bracket means the summary was cut off mid-thought.
    cut_off = "..." in sentence or sentence.count("(") != sentence.count(")")
    return "" if cut_off else sentence


def _line(item):
    title = _plain(item["title"])
    sentence = _first_sentence(item.get("summary", ""), title)
    tail = f": {sentence}" if sentence else ""
    return f"- **[{title}]({item['url']})** (page updated){tail}"


def add_to_post(text, updates):
    """Return (new_text, number_added). Works on text with \\n line endings."""
    body, marker, section = text.partition(f"\n{HEADING}\n")
    # The model's own entries render with a stray leading dash; remove it.
    section = section.replace(")** - ", ")** ")
    rest = ""
    end = re.search(r"^## ", section, re.M)
    if end:
        section, rest = section[:end.start()], section[end.start():]

    added = 0
    for pillar, items in updates.items():
        lines = [_line(i) for i in items if f"({i['url']})" not in text]
        if not lines:
            continue
        added += len(lines)
        block = "\n\n".join(lines)
        header = re.search(rf"^\*\*{re.escape(pillar)}\*\*[ \t]*$", section, re.M)
        if header:  # append to the end of this pillar's existing list
            nxt = re.search(r"^\*\*[^*\[]+\*\*[ \t]*$", section[header.end():], re.M)
            at = header.end() + nxt.start() if nxt else len(section)
            section = f"{section[:at].rstrip()}\n\n{block}\n\n{section[at:]}"
        else:
            section = f"{section.rstrip()}\n\n**{pillar}**\n\n{block}\n"

    if not marker and not added:
        return text, 0
    return f"{body.rstrip()}\n\n{HEADING}\n\n{section.strip()}\n\n{rest}".rstrip() + "\n", added


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    if len(sys.argv) > 1:
        post = Path(sys.argv[1])
    else:
        post = max(POSTS.glob("20??-??-??.md"))
    raw = post.read_bytes().decode("utf-8")
    newline = "\r\n" if "\r\n" in raw else "\n"
    text, added = add_to_post(raw.replace("\r\n", "\n"), learn_updates.fetch_all_learn_updates())
    post.write_bytes(text.replace("\n", newline).encode("utf-8"))
    log.info(f"Added {added} documentation page(s) to {post.name}")


if __name__ == "__main__":
    main()
