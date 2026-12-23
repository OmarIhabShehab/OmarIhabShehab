"""Refresh the two live profile cards from the public GitHub API. Standard library only."""
import json
import os
import pathlib
import urllib.request
from collections import Counter
from datetime import datetime
from html import escape
from urllib.error import HTTPError

USER = os.environ.get("GITHUB_REPOSITORY_OWNER", "OmarIhabShehab")
ROOT = pathlib.Path(__file__).resolve().parent.parent
SANS = "font-family=\"-apple-system,'Segoe UI',Helvetica,Arial,sans-serif\""
LANGUAGES = {
    ".py": "Python", ".cpp": "C++", ".h": "C++", ".ino": "C++", ".js": "JavaScript", ".mjs": "JavaScript",
    ".m": "MATLAB", ".sv": "SystemVerilog", ".asm": "Assembly", ".s": "Assembly", ".html": "HTML",
    ".css": "CSS", ".sh": "Shell",
}
# Used in a project, but not as files of its own, so it has a note instead of a share.
# The ARM test program is in tb_top.sv of the 32-bit pipelined processor.
NOTES = {"Assembly": "ARM, to test the 32-bit processor"}


def api(url):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "profile-cards"}
    if os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as response:
        return json.load(response)


def text(x, y, value, fill="#f4efe6", anchor="start", size=14):
    return f'<text x="{x}" y="{y}" {SANS} font-size="{size}" fill="{fill}" text-anchor="{anchor}">{escape(value)}</text>'


def code_bytes(repo):
    """Size of the code in one repository, by language. GitHub's own count can lag behind after an upload."""
    try:
        tree = api(f"{repo['url']}/git/trees/{repo['default_branch']}?recursive=1")["tree"]
    except HTTPError as error:
        if error.code == 409:  # an empty repository
            return Counter()
        raise
    total = Counter()
    for file in tree:
        path = pathlib.PurePosixPath(file["path"])
        if file["type"] == "blob" and path.suffix.lower() in LANGUAGES and path.parts[0] != "docs":
            total[LANGUAGES[path.suffix.lower()]] += file["size"]
    return total


def language_rows(repos):
    total = sum((code_bytes(repo) for repo in repos), Counter())
    size = sum(total.values())
    if not size:
        return text(20, 88, "No code yet", "#a3aca6")
    rows = []
    shown = [(name, count / size) for name, count in total.most_common(5) if count / size >= 0.01]
    shown += [(name, None) for name in NOTES if name not in dict(shown)]
    for i, (name, share) in enumerate(shown):
        y = 80 + i * 27
        rows.append(text(20, y, name))
        if share is None:
            rows.append(text(150, y, NOTES[name], "#a3aca6", size=13))
            continue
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
