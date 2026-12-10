#!/usr/bin/env python3
"""Write llms.txt and llms-full.txt into the built site.

llms.txt      An outline of tysonswetnam.com in the llmstxt.org format: a title,
              a one-paragraph summary, then one section per site area with a
              link and a one-line description for every page. Titles,
              descriptions and URLs come from the OKF bundle in okf/pages/.
llms-full.txt The text of every page in one Markdown file, for agents that
              want the whole site at once. Page text comes from docs/; the
              publication list, which the site renders from data in
              docs/javascripts/landing.js, is written out as Markdown.

Run after `zensical build`:  python3 scripts/gen_llms.py site
"""

from __future__ import annotations

import re
import sys
from datetime import date
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
OKF = ROOT / "okf"
SITE_URL = "https://tysonswetnam.com/"

SUMMARY = (
    "Professional website of Tyson L. Swetnam, PhD: Director of the Center for "
    "Advanced Research Computing (CARC) and Associate Professor of Computer "
    "Science at the University of New Mexico. Research computing, open science, "
    "geospatial data science, ecology and applied AI."
)


def frontmatter(text: str) -> tuple[dict, str]:
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n?", text, re.DOTALL)
    if not m:
        return {}, text
    try:
        data = yaml.safe_load(m.group(1)) or {}
    except yaml.YAMLError:
        data = {}
    return (data if isinstance(data, dict) else {}), text[m.end():]


def okf_sections() -> list[tuple[str, list[dict]]]:
    """Sections and pages in the order okf/index.md lists them."""
    _, body = frontmatter((OKF / "index.md").read_text(encoding="utf-8"))
    sections: list[tuple[str, list[dict]]] = []
    for line in body.splitlines():
        if line.startswith("# ") and sections is not None:
            heading = line[2:].strip()
            if heading != "tysonswetnam.com":
                sections.append((heading, []))
            continue
        m = re.match(r"\*\s+\[[^\]]+\]\((pages/[^)]+\.md)\)", line)
        if m and sections:
            meta, _ = frontmatter((OKF / m.group(1)).read_text(encoding="utf-8"))
            if meta.get("resource"):
                sections[-1][1].append(meta)
    return sections


def docs_file(url: str) -> Path | None:
    path = url.removeprefix(SITE_URL).strip("/")
    for candidate in (DOCS / f"{path}.md", DOCS / path / "index.md"):
        if path and candidate.exists():
            return candidate
    return None


def clean(md: str) -> str:
    md = re.sub(r"\{target=_blank\}", "", md)
    md = re.sub(r":(?:material|fontawesome|octicons|simple)-[a-z0-9-]+:", "", md)
    md = re.sub(r"</?div[^>]*>", "", md)
    md = re.sub(r"<details[^>]*>.*?</details>", "", md, flags=re.DOTALL)
    md = re.sub(r"\[!\[[^\]]*\]\([^)]*\)\]\([^)]*\)", "", md)  # badge images
    md = re.sub(r"\n{3,}", "\n\n", md).strip()
    return re.sub(r"\A# [^\n]*\n+", "", md)  # the section adds its own title


def publications() -> str:
    js = (DOCS / "javascripts" / "landing.js").read_text(encoding="utf-8")
    block = js[js.index("var ALL_PUBS"):]
    block = block[: block.index("];")]
    lines = []
    for m in re.finditer(r"\{[^{}]*\}", block):
        entry = m.group(0)
        get = lambda k: (re.search(rf'{k}:\s*"((?:[^"\\]|\\.)*)"', entry) or [None, ""])[1]
        year = (re.search(r"year:\s*(\d{4})", entry) or [None, ""])[1]
        doi = get("doi")
        ref = f" https://doi.org/{doi}" if doi else ""
        lines.append(f"- {get('authors')} ({year}) {get('title')}. *{get('venue')}*.{ref}")
    return "\n".join(lines)


def main(site: Path) -> None:
    sections = okf_sections()

    out = [f"# T.L. Swetnam", "", f"> {SUMMARY}", ""]
    out += [
        "Every page is open to AI agents (see /robots.txt). The full text of the "
        f"site is at {SITE_URL}llms-full.txt and a structured Open Knowledge "
        f"Format (OKF v0.3) bundle is at {SITE_URL}okf/index.md.",
        "",
    ]
    for heading, pages in sections:
        out += [f"## {heading}", ""]
        out += [f"- [{p['title']}]({p['resource']}): {p.get('description', '')}" for p in pages]
        out.append("")
    out += ["## Optional", "",
            f"- [OKF bundle]({SITE_URL}okf/index.md): Machine-readable index of every page",
            "- [Source repository](https://github.com/tyson-swetnam/home): Markdown sources of this site",
            ""]
    (site / "llms.txt").write_text("\n".join(out), encoding="utf-8")

    full = [f"# T.L. Swetnam — full site text", "", f"> {SUMMARY}", "",
            f"Generated {date.today().isoformat()} from {SITE_URL}. One section per page.", ""]
    for heading, pages in sections:
        for p in pages:
            full += ["---", "", f"# {p['title']}", "", f"Source: {p['resource']}", ""]
            if p["resource"].rstrip("/") + "/" == SITE_URL:
                _, body = frontmatter((OKF / "pages" / "home.md").read_text(encoding="utf-8"))
                full.append(clean(body))
            elif "publications" in p["resource"] and "epubs" not in p["resource"]:
                full.append(publications())
            else:
                f = docs_file(p["resource"])
                if f:
                    _, body = frontmatter(f.read_text(encoding="utf-8"))
                    full.append(clean(body))
                    if f.name == "index.md" and f.parent.name == "blog":
                        for post in sorted((DOCS / "blog" / "posts").glob("*.md"), reverse=True):
                            _, pbody = frontmatter(post.read_text(encoding="utf-8"))
                            full += ["", f"## Post: {post.stem}", "",
                                     f"Source: {SITE_URL}blog/posts/{post.stem}/", "", clean(pbody)]
                else:
                    full.append(p.get("description", ""))
            full.append("")
    (site / "llms-full.txt").write_text("\n".join(full), encoding="utf-8")


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else "site"))
