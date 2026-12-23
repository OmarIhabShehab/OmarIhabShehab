"""Refresh the two live profile cards from the public GitHub API. Standard library only."""
import json
import os
import pathlib
import urllib.request
from collections import Counter
from datetime import datetime
from html import escape

USER = os.environ.get("GITHUB_REPOSITORY_OWNER", "OmarIhabShehab")
ROOT = pathlib.Path(__file__).resolve().parent.parent
SANS = "font-family=\"-apple-system,'Segoe UI',Helvetica,Arial,sans-serif\""


def api(url):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "profile-cards"}
    if os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as response:
        return json.load(response)


def text(x, y, value, fill="#f4efe6", anchor="start", size=14):
    return f'<text x="{x}" y="{y}" {SANS} font-size="{size}" fill="{fill}" text-anchor="{anchor}">{escape(value)}</text>'


def language_rows(repos):
    total = Counter()
    for repo in repos:
        total.update(api(repo["languages_url"]))
    size = sum(total.values())
    if not size:
        return text(20, 88, "No code yet", "#a3aca6")
    rows = []
    shown = [(name, count / size) for name, count in total.most_common(5) if count / size >= 0.01]
    for i, (name, share) in enumerate(shown):
        y = 84 + i * 32
        rows.append(text(20, y, name))
        rows.append(f'<rect x="150" y="{y - 10}" width="190" height="10" rx="5" fill="#1e2b28"/>')
        rows.append(f'<rect x="150" y="{y - 10}" width="{max(190 * share, 10):.1f}" height="10" rx="5" fill="url(#bar)"/>')
        rows.append(text(390, y, f"{share:.0%}", "#a3aca6", "end"))
    return "".join(rows)


def recent_rows(repos):
    rows = []
    for i, repo in enumerate(sorted(repos, key=lambda r: r["pushed_at"], reverse=True)[:5]):
        y = 84 + i * 32
        name = repo["name"].replace("-", " ")
        name = name if len(name) <= 38 else name[:37].rstrip() + "\u2026"
        date = datetime.strptime(repo["pushed_at"], "%Y-%m-%dT%H:%M:%SZ")
        rows.append(text(20, y, name))
        rows.append(text(390, y, f"{date:%b %Y}", "#a3aca6", "end", 13))
    return "".join(rows)


def main():
    repos = [
        repo
        for repo in api(f"https://api.github.com/users/{USER}/repos?per_page=100")
        if not repo["fork"] and not repo["archived"] and repo["name"].lower() != USER.lower()
    ]
    for card, rows in (("languages", language_rows(repos)), ("recent", recent_rows(repos))):
        template = (ROOT / "scripts" / f"{card}.template.svg").read_text(encoding="utf-8")
        (ROOT / "assets" / f"{card}.svg").write_text(template.replace("<!--ROWS-->", rows), encoding="utf-8")
        print("updated", card)


if __name__ == "__main__":
    main()
