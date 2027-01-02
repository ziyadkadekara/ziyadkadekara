"""Draws dots.svg: the last year of GitHub contributions, one dot per day.

Run by .github/workflows/dots.yml. Needs GITHUB_TOKEN and USERNAME. No packages to install.
"""
import json
import os
import urllib.request
from datetime import date

RAINBOW = ["#FF5C8A", "#FF9F43", "#F5C518", "#3DDC97", "#33C7FF", "#5B7CFF", "#B06BFF"]
LEVELS = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]
FONT = 'text{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,"Liberation Mono",monospace}'

QUERY = """query($login: String!) { user(login: $login) { contributionsCollection {
  contributionCalendar { totalContributions weeks { contributionDays {
    date weekday contributionLevel } } } } } }"""


def fetch(login, token):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"Bearer {token}", "User-Agent": "dots"},
    )
    with urllib.request.urlopen(req, timeout=30) as res:
        return parse(json.load(res))


def parse(body):
    """Returns (total, [(date, week, weekday, level 0-4), ...])."""
    if body.get("errors"):
        raise SystemExit(body["errors"])
    cal = body["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    return cal["totalContributions"], [
        (date.fromisoformat(d["date"]), w, d["weekday"], LEVELS.index(d["contributionLevel"]))
        for w, week in enumerate(cal["weeks"]) for d in week["contributionDays"]]


def draw(total, days):
    step, r, out = 22.3, 7.5, ""
    for _, week, wd, level in days:
        # quiet days are faint grey, active days get a colour that is stronger the busier the day
        color = RAINBOW[(week + wd) % 7] if level else "#8B949E"
        alpha = [.18, .55, .7, .85, 1][level]
        out += (f'<circle cx="{11 + week * step:.1f}" cy="{12 + wd * step:.1f}" r="{r}" '
                f'fill="{color}" opacity="{alpha}"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 206" role="img" '
            f'aria-label="{total} GitHub contributions in the last year, one dot per day">'
            f'<style>{FONT}</style>{out}'
            f'<text x="4" y="194" font-size="22" fill="#8B949E">one dot a day</text>'
            f'<text x="1177" y="194" font-size="22" text-anchor="end" fill="#8B949E">{total:,} in the past year</text></svg>\n')


def save(total, days):
    with open("dots.svg", "w") as f:
        f.write(draw(total, days))


if __name__ == "__main__":
    save(*fetch(os.environ["USERNAME"], os.environ["GITHUB_TOKEN"]))
