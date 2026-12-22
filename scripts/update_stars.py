"""Generate the language index from a GitHub user's public stars."""

import argparse
from collections import Counter, defaultdict
from html import escape
import json
import os
from pathlib import Path
import re
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen


def fetch_stars(username, token=None):
    headers = {
        "Accept": "application/vnd.github.star+json",
        "User-Agent": "awesome-stars",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"

    url = f"https://api.github.com/users/{quote(username, safe='')}/starred"
    page = 1
    while True:
        query = urlencode(dict(sort="created", direction="desc", per_page=100, page=page))
        request = Request(f"{url}?{query}", headers=headers)
        with urlopen(request, timeout=30) as response:
            stars = json.load(response)
        yield from stars
        if len(stars) < 100:
            break
        page += 1


def render_readme(stars):
    by_language = defaultdict(list)
    for star in stars:
        repo = star["repo"]
        if not repo["private"]:
            by_language[repo["language"] or "Others"].append(star)

    lines = [
        "<!--lint disable awesome-contributing awesome-license awesome-list-item match-punctuation no-repeat-punctuation no-undefined-references awesome-spell-check-->",
        "# Awesome Stars [![Awesome](https://awesome.re/badge.svg)](https://github.com/sindresorhus/awesome)",
        "",
        "> A curated list of my GitHub stars, grouped by language and ordered by most recently starred.",
        "",
        "## Contents",
        "",
    ]
    languages = sorted(by_language)
    anchors = Counter()
    for language in languages:
        anchor = re.sub(r"[^\w-]", "", language.lower().replace(" ", "-"))
        occurrence = anchors[anchor]
        anchors[anchor] += 1
        suffix = f"-{occurrence}" if occurrence else ""
        lines.append(f"- [{language}](#{anchor}{suffix})")
    lines.append("")

    for language in languages:
        lines.extend([f"## {language}", ""])
        for star in sorted(by_language[language], key=lambda entry: entry["starred_at"], reverse=True):
            repo = star["repo"]
            description = escape(" ".join((repo["description"] or "").split())[:200].rstrip(), quote=False)
            entry = f'- [{repo["full_name"]}]({repo["html_url"]})'
            lines.append(f"{entry} - {description}" if description else entry)
        lines.append("")

    lines.extend([
        "## License",
        "",
        "[![CC0](http://mirrors.creativecommons.org/presskit/buttons/88x31/svg/cc-zero.svg)](https://creativecommons.org/publicdomain/zero/1.0/)",
        "",
        "To the extent possible under law, [maguowei](https://github.com/maguowei) has waived all copyright and related or neighboring rights to this work.",
        "",
    ])
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("username")
    parser.add_argument("--output", type=Path, default=Path(__file__).resolve().parents[1] / "README.md")
    args = parser.parse_args()

    stars = fetch_stars(args.username, os.environ.get("GITHUB_TOKEN"))
    args.output.write_text(render_readme(stars), encoding="utf-8")


if __name__ == "__main__":
    main()
