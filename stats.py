"""Draw img/stats.svg from public GitHub data. Run weekly by .github/workflows/stats.yml."""

import json
import os
import re
import sys
import urllib.request
from collections import Counter
from datetime import date
from html import escape
from pathlib import Path

USER = "Humna05"
CARD = Path(__file__).parent / "img" / "stats.svg"
QUERY = """query($user: String!) { user(login: $user) {
  contributionsCollection { contributionCalendar { totalContributions } totalCommitContributions }
  repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
    totalCount
    nodes { languages(first: 20) { edges { size node { name color } } } }
  } } }"""


def fetch():
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": QUERY, "variables": {"user": USER}}).encode(),
        {"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        answer = json.load(response)
    if answer.get("errors"):
        sys.exit(f"GitHub returned errors: {answer['errors']}")
    user = answer["data"]["user"]
    sizes, colours = Counter(), {}
    for repo in user["repositories"]["nodes"]:
        for edge in repo["languages"]["edges"]:
            sizes[edge["node"]["name"]] += edge["size"]
            colours[edge["node"]["name"]] = edge["node"]["color"] or "#b8acae"
    activity = user["contributionsCollection"]
    numbers = [
        ("Contributions, last year", activity["contributionCalendar"]["totalContributions"]),
        ("Commits, last year", activity["totalCommitContributions"]),
        ("Public repositories", user["repositories"]["totalCount"]),
    ]
    return numbers, [(name, size, colours[name]) for name, size in sizes.most_common(5)]


def draw(numbers, languages):
    parts = []
    for i, (label, value) in enumerate(numbers):
        x = 32 + i * 260
        parts.append(f'<text x="{x}" y="66" class="n">{value:,}</text>')
        parts.append(f'<text x="{x}" y="92" class="l">{escape(label)}</text>')
    total, x = sum(size for _, size, _ in languages) or 1, 32.0
    for i, (name, size, colour) in enumerate(languages):
        width = 776 * size / total
        parts.append(f'<rect x="{x:.1f}" y="126" width="{max(width - 2, 1):.1f}" height="10" fill="{colour}"/>')
        x += width
        key = 32 + i * 156
        parts.append(f'<circle cx="{key + 5}" cy="163" r="5" fill="{colour}"/>')
        parts.append(f'<text x="{key + 17}" y="168" class="k">{escape(name)} {size / total:.0%}</text>')
    label = ", ".join(f"{name}: {value}" for name, value in numbers)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 194" role="img" aria-label="{escape(label)}">
<style>text{{font-family:'Segoe UI',system-ui,sans-serif}}.n{{font-size:38px;font-weight:700;fill:#ffd21f}}.l{{font-size:15px;fill:#d6cacc}}.k{{font-size:14px;fill:#f7f2f2}}</style>
<rect x=".5" y=".5" width="839" height="193" rx="12" fill="#161012" stroke="#5c0d1a"/>
{chr(10).join(parts)}
</svg>
"""


if __name__ == "__main__":
    card = draw(*fetch())
    if CARD.exists() and CARD.read_text("utf-8") == card:
        print("Nothing changed")
        sys.exit()
    CARD.write_text(card, "utf-8", newline="\n")
    readme = Path(__file__).parent / "README.md"
    text = re.sub(r"Stats updated [\d-]+", f"Stats updated {date.today()}", readme.read_text("utf-8"))
    readme.write_text(text, "utf-8", newline="\n")
