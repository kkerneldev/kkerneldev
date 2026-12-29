"""Render the profile cards from GitHub data."""
import base64
import json
import subprocess
from pathlib import Path
from urllib.request import urlopen
from xml.sax.saxutils import escape

QUERY = """{
  user(login: "kkerneldev") {
    avatarUrl(size: 188)
    followers { totalCount }
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      totalPullRequestReviewContributions
      contributionCalendar { totalContributions weeks { contributionDays { contributionCount } } }
    }
  }
}"""

GREEN = "#3dff8f"
DIM = "#7d9488"
BOLD = 'font-weight="800"'
TILES = Path(__file__).with_name("tiles")


def box(width, height, fill="#0b1014", stroke="#1c2a24"):
    return (f'<rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" '
            f'rx="18" fill="{fill}" stroke="{stroke}"/>')


def text(x, y, label, size=16, fill="#e8fff1", weight=""):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" {weight}>{escape(label)}</text>'


def stars(count):
    return f"★ {count / 1000:.1f}k" if count >= 1000 else f"★ {count}"


def save(name, width, height, *parts, left=-5, gutter=10):
    width += gutter
    height += 10
    (TILES / f"{name}.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="{left} -5 {width} {height}" '
        f'font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">'
        f'{"".join(parts)}</svg>\n', encoding="utf-8", newline="\n",
    )


def main():
    data = json.loads(subprocess.check_output(
        ["gh", "api", "graphql", "-F", "query=@-"], input=QUERY, text=True, encoding="utf-8",
    ))["data"]
    user = data["user"]
    year = user["contributionsCollection"]
    calendar = year["contributionCalendar"]
    with urlopen(user["avatarUrl"], timeout=30) as response:
        avatar = f'data:{response.headers.get_content_type()};base64,{base64.b64encode(response.read()).decode("ascii")}'
    projects = (
        ("kkerneldev/Elyhorizon", "Minecraft Java Edition in Rust"),
        ("LCEReborn-Live/LCEReborn", "Minecraft Wii U Edition reimagined for PC"),
    )
    project_stars = [json.loads(subprocess.check_output(
        ["gh", "api", f"repos/{repo}"],
    ))["stargazers_count"] for repo, _ in projects]

    weeks = [sum(day["contributionCount"] for day in week["contributionDays"]) for week in calendar["weeks"]]
    peak = max(max(weeks), 1) ** 0.5
    step = 784 / len(weeks)
    bars = []
    for index, count in enumerate(weeks):
        height = max(3, count ** 0.5 / peak * 130)
        bars.append(f'<rect x="{28 + index * step:.1f}" y="{246 - height:.1f}" '
                    f'width="{step - 4:.1f}" height="{height:.1f}" rx="2" fill="{GREEN}"/>')

    TILES.mkdir(exist_ok=True)
    save("hello", 550, 150, box(550, 150),
         '<clipPath id="avatar"><circle cx="75" cy="75" r="47"/></clipPath>',
         f'<image href="{avatar}" x="28" y="28" width="94" height="94" clip-path="url(#avatar)"/>',
         text(146, 72, "hey, I'm kkerneldev", 32, weight=BOLD),
         text(146, 104, "Minecraft · Rust · iOS", 15, DIM))
    save("followers", 280, 150, box(280, 150, GREEN, GREEN),
         text(24, 78, f'{user["followers"]["totalCount"]:,}', 48, "#04210f", BOLD),
         text(24, 110, "followers", 16, "#04210f"))

    total = f'{calendar["totalContributions"]:,}'
    save("year", 840, 270, box(840, 270, "#05080a"),
         text(28, 34, "last 12 months", 14, DIM), text(28, 94, total, 58, GREEN, BOLD),
         text(50 + len(total) * 35, 94, "contributions"), *bars)

    # Crop one shared panel into two halves so each project can link separately.
    panel = (
        '<linearGradient id="orange" x2="1" y2="1"><stop stop-color="#c2410c"/>'
        '<stop offset="1" stop-color="#63230e"/></linearGradient>',
        box(840, 150, "url(#orange)", "#d9622b"),
        '<path d="M420 23v104" stroke="#d9622b"/>',
    )
    for (repo, description), count, left, x in zip(projects, project_stars, (-5, 420), (28, 448)):
        name = repo.split("/")[1]
        save(name.lower(), 420, 150, *panel,
             text(x, 56, stars(count), 40, weight=BOLD),
             text(x, 94, name, 20, weight=BOLD), text(x, 122, description, 15),
             left=left, gutter=5)

    for label, width, key in (
        ("commits", 273, "totalCommitContributions"),
        ("pull requests", 274, "totalPullRequestContributions"),
        ("reviews", 273, "totalPullRequestReviewContributions"),
    ):
        save(label.replace(" ", "-"), width, 90, box(width, 90),
             text(22, 40, f"{year[key]:,}", 28, weight=BOLD), text(22, 68, label, 14, DIM))


if __name__ == "__main__":
    main()
