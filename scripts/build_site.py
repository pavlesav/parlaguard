"""Build the blog's web page: docs/blog_post.md -> docs/index.html, served by GitHub Pages from main:/docs.

    python scripts/build_site.py

The page is plain HTML (docs/.nojekyll turns GitHub's Jekyll step off), so the file you open
locally is exactly what Pages serves. Figures load from docs/figures/ by relative path. The
output has no timestamp, so the same Markdown always gives the same bytes. Re-run after every
edit to the blog.
"""
from __future__ import annotations

import html
import re
from pathlib import Path

from markdown_it import MarkdownIt

from parlaguard.config import REPO_ROOT

SRC = REPO_ROOT / "docs" / "blog_post.md"
OUT = REPO_ROOT / "docs" / "index.html"
SITE = "https://pavlesav.github.io/parlaguard/"
REPO = "https://github.com/pavlesav/parlaguard"
PREVIEW_IMAGE = "figures/recall_vs_mirror_fpr.png"   # the card LinkedIn and others show for the link
NAV = [("Code and full report", REPO),
       ("Model", "https://huggingface.co/PavleSav/parlaguard-mmbert-small-v3"),
       ("Live demo", "https://huggingface.co/spaces/PavleSav/parlaguard")]
WIDE = {"how_a_test_works.png", "shortcuts.png", "fpr_script_translation.png", "recall_by_position.png",
        "e2e_guard_actions.png"}
DESCRIPTION = ("What open prompt-injection guards do with Croatian, Serbian and Bosnian parliamentary "
               "records, and why every easy way of grading them gave the wrong answer.")   # link previews

CSS = """
:root { color-scheme: light; }
body { max-width: 760px; margin: 0 auto; padding: 24px 20px 64px; color: #1f2328; background: #fff;
       font: 19px/1.65 Georgia, 'Times New Roman', serif; }
nav { font: 14px -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif; padding: 8px 0 24px;
      border-bottom: 1px solid #d8dee4; margin-bottom: 32px; }
nav a { margin-right: 18px; }
h1, h2 { font-family: -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif; line-height: 1.25; }
h1 { font-size: 2.05em; margin: 0 0 .4em; }
h2 { font-size: 1.35em; margin-top: 2em; }
a { color: #0969da; }
code { font: .82em Consolas, 'Courier New', monospace; background: #f6f8fa; padding: .1em .3em;
       border-radius: 4px; }
img { display: block; max-width: 100%; margin: 28px auto 8px; }
img.wide { width: min(1100px, 96vw); max-width: none; position: relative; left: 50%;
           transform: translateX(-50%); }   /* wide figures break out of the text column */
p.caption { font: 14px/1.45 -apple-system, 'Segoe UI', Arial, sans-serif; color: #59636e;
            margin: 0 0 28px; text-align: center; }
li { margin: .3em 0; }
@media (max-width: 600px) { body { font-size: 17px; } h1 { font-size: 1.6em; } }
"""


def plain(markdown: str) -> str:
    """Markdown inline text as plain text, for the page description."""
    text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", markdown)
    return re.sub(r"[*_`]", "", text).replace("\n", " ").strip()


def build() -> str:
    md_text = SRC.read_text(encoding="utf-8")
    title = re.search(r"^# (.+)$", md_text, re.M).group(1).strip()
    description = DESCRIPTION
    body = MarkdownIt("commonmark", {"html": False}).render(md_text)
    # An image's alt text doubles as its caption; every figure opens full size when clicked, and
    # wide ones (multi-panel, small text) get more room than the text column.
    def figure(m: re.Match) -> str:
        src, alt = m.groups()
        wide = ' class="wide"' if Path(src).name in WIDE else ""
        return (f'<a href="{src}"><img{wide} src="{src}" alt="{alt}" loading="lazy" /></a>'
                f'<p class="caption">{alt}</p>')
    body = re.sub(r'<p><img src="([^"]+)" alt="([^"]*)" /></p>', figure, body)
    nav = "".join(f'<a href="{html.escape(url)}">{html.escape(label)}</a>' for label, url in NAV)
    t, d = html.escape(plain(title)), html.escape(description)
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{t}</title>
<meta name="description" content="{d}">
<link rel="canonical" href="{SITE}">
<meta property="og:type" content="article">
<meta property="og:title" content="{t}">
<meta property="og:description" content="{d}">
<meta property="og:url" content="{SITE}">
<meta property="og:image" content="{SITE}{PREVIEW_IMAGE}">
<meta name="twitter:card" content="summary_large_image">
<style>{CSS}</style>
</head>
<body>
<nav>{nav}</nav>
{body}</body>
</html>
"""


def main() -> None:
    OUT.write_text(build(), encoding="utf-8", newline="\n")
    (OUT.parent / ".nojekyll").write_text("", encoding="utf-8")
    print(f"wrote {OUT.relative_to(REPO_ROOT)} ({OUT.stat().st_size:,} bytes); serve from main:/docs -> {SITE}")


if __name__ == "__main__":
    main()
