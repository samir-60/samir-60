#!/usr/bin/env python3
"""Generate animated SVG profile cards for samir-60's GitHub profile README.

Produces all cards in profile/cards/ with:
- Zero JavaScript (inline CSS keyframes + SMIL only, safe in GitHub's img sandbox)
- Bricolage Grotesque (500/700/800) and Fragment Mono (400) subset per card via fontTools
- Exact text width measurements from font hmtx tables
- Simple-Icons vector paths from profile/icons.json
- Real GitHub data via GraphQL (with GITHUB_TOKEN) or public REST/HTML fallback
- prefers-reduced-motion support and STATIC=1 final-frame mode
"""

from __future__ import annotations

import base64
import colorsys
import datetime as dt
import html
import io
import json
import math
import os
import random
import re
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from fontTools import subset
from fontTools.ttLib import TTFont
from PIL import Image

ROOT = Path(__file__).resolve().parent
FONTS_DIR = ROOT / "fonts"
ICONS_PATH = ROOT / "icons.json"
CARDS_DIR = ROOT / "cards"

STATIC = os.environ.get("STATIC", "0") == "1"
GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN", "").strip()

# ---------------------------------------------------------------------------
# Palette (charcoal + warm accents; never purple or cyan neon)
# ---------------------------------------------------------------------------
BG_CARD = "#0F1012"
BORDER = "#26292E"
TEXT = "#F3EEE6"
MUTED = "#A29C94"
SURFACE = "#17191D"
TANGERINE = "#FF8A3D"
BUTTER = "#FFD45C"
SAGE = "#8FD694"
BLUSH = "#FF9EB1"
HEAT = ["#1C1E22", "#2E4429", "#4C7A38", "#8FD694", "#FFD45C", "#FF8A3D"]

# ---------------------------------------------------------------------------
# Profile Configuration (real details from github.com/samir-60 & samir-protfolio)
# ---------------------------------------------------------------------------
PROFILE: dict[str, Any] = {
    "username": "samir-60",
    "name": "Samir Qureshi",
    "roles": [
        "Business Buff | Lifelong Learner | Tech Explorer",
    ],
    "college": "Metropolitan University, Sylhet (2025 - 2029)",
    "location": "Sylhet, Bangladesh",
    "learning": "AI, Data Science & Scalable Systems",
    "status": "Building Softyx",
    "email": "samir-60@users.noreply.github.com",  # Update with your preferred email
    "linkedin": "https://www.linkedin.com/in/samir-qureshi-b13b27261/",
    "website": "https://softyx.shop/",
    "projects": [
        {
            "name": "Profix-shine-uk",
            "desc": "UK-based commercial & residential cleaning platform with instant quotation and booking.",
            "lang": "TypeScript",
            "tech": ["typescript", "react", "tailwindcss", "vercel"],
            "url": "https://github.com/samir-60/Profix-shine-uk",
            "color": TANGERINE,
        },
        {
            "name": "-SMART-LOST-FINDER-",
            "desc": "Smart campus lost-and-found tracker with real-time item matching and alerts.",
            "lang": "Java",
            "tech": ["openjdk", "mysql", "git", "github"],
            "url": "https://github.com/samir-60/-SMART-LOST-FINDER-",
            "color": BLUSH,
        },
        {
            "name": "WIFI-SECURITY-HUMAN-RF-RADAR",
            "desc": "Wi-Fi RF signal sensing and human presence security radar built in Python.",
            "lang": "Python",
            "tech": ["python", "linux", "gnubash", "git"],
            "url": "https://github.com/samir-60/WIFI-SECURITY-HUMAN-RF-RADAR",
            "color": SAGE,
        },
        {
            "name": "Softyx-Fruad-Checker-For-Ecommerce-",
            "desc": "E-commerce transaction risk scoring and velocity-based fraud detection engine.",
            "lang": "PHP",
            "tech": ["php", "typescript", "mysql", "cloudflare"],
            "url": "https://github.com/samir-60/Softyx-Fruad-Checker-For-Ecommerce-",
            "color": BUTTER,
        },
    ],
    # Competitive programming counts: set to your real solved counts & handles
    "cp": [
        {
            "name": "LeetCode",
            "slug": "leetcode",
            "handle": "samir-60",
            "count": 0,
            "target": 250,
            "label": "Problems Solved",
            "url": "https://leetcode.com/",
            "color": TANGERINE,
        },
        {
            "name": "CodeChef",
            "slug": "codechef",
            "handle": "samir-60",
            "count": 0,
            "target": 150,
            "label": "Problems Solved",
            "url": "https://www.codechef.com/",
            "color": BLUSH,
        },
        {
            "name": "GeeksforGeeks",
            "slug": "geeksforgeeks",
            "handle": "samir-60",
            "count": 0,
            "target": 200,
            "label": "Problems Solved",
            "url": "https://www.geeksforgeeks.org/",
            "color": SAGE,
        },
        {
            "name": "HackerRank",
            "slug": "hackerrank",
            "handle": "samir-60",
            "count": 0,
            "target": 100,
            "label": "Challenges Solved",
            "url": "https://www.hackerrank.com/",
            "color": BUTTER,
        },
    ],
}

# 36 tools across 3 rings (12 per ring)
TECH_RINGS = [
    {
        "title": "01 // LANGUAGES & CORE",
        "color": TANGERINE,
        "dir": 1,
        "dur": 26,
        "tools": [
            ("typescript", "TypeScript"),
            ("javascript", "JavaScript"),
            ("python", "Python"),
            ("openjdk", "Java"),
            ("cplusplus", "C++"),
            ("c", "C"),
            ("php", "PHP"),
            ("html5", "HTML5"),
            ("css", "CSS3"),
            ("gnubash", "Bash"),
            ("dotnet", ".NET"),
            ("rust", "Rust"),
        ],
    },
    {
        "title": "02 // FRONTEND & 3D WEB",
        "color": SAGE,
        "dir": -1,
        "dur": 30,
        "tools": [
            ("react", "React"),
            ("nextdotjs", "Next.js"),
            ("threedotjs", "Three.js"),
            ("tailwindcss", "Tailwind"),
            ("bootstrap", "Bootstrap"),
            ("astro", "Astro"),
            ("redux", "Redux"),
            ("vite", "Vite"),
            ("webpack", "Webpack"),
            ("figma", "Figma"),
            ("flutter", "Flutter"),
            ("go", "Go"),
        ],
    },
    {
        "title": "03 // BACKEND, DATA & CLOUD",
        "color": BUTTER,
        "dir": 1,
        "dur": 34,
        "tools": [
            ("nodedotjs", "Node.js"),
            ("express", "Express"),
            ("django", "Django"),
            ("fastapi", "FastAPI"),
            ("postgresql", "PostgreSQL"),
            ("mysql", "MySQL"),
            ("mongodb", "MongoDB"),
            ("firebase", "Firebase"),
            ("googlecloud", "GCP"),
            ("cloudflare", "Cloudflare"),
            ("vercel", "Vercel"),
            ("docker", "Docker"),
        ],
    },
]

# ---------------------------------------------------------------------------
# Font Loading, hmtx Measurement & Subsetting
# ---------------------------------------------------------------------------
FONT_FILES = {
    ("Bricolage Grotesque", 500): FONTS_DIR / "bricolage-grotesque-latin-500-normal.woff",
    ("Bricolage Grotesque", 700): FONTS_DIR / "bricolage-grotesque-latin-700-normal.woff",
    ("Bricolage Grotesque", 800): FONTS_DIR / "bricolage-grotesque-latin-800-normal.woff",
    ("Fragment Mono", 400): FONTS_DIR / "fragment-mono-latin-400-normal.woff",
}

_FONT_CACHE: dict[tuple[str, int], dict[str, Any]] = {}


def _load_font(family: str, weight: int) -> dict[str, Any]:
    key = (family, weight)
    if key not in _FONT_CACHE:
        path = FONT_FILES[key]
        tt = TTFont(str(path))
        _FONT_CACHE[key] = {
            "path": path,
            "tt": tt,
            "upem": tt["head"].unitsPerEm,
            "cmap": tt.getBestCmap() or {},
            "hmtx": tt["hmtx"].metrics,
        }
    return _FONT_CACHE[key]


def measure_text(text: str, family: str = "Bricolage Grotesque", weight: int = 500, size: float = 16.0) -> float:
    """Measure exact text width in px using the font's hmtx advance widths."""
    info = _load_font(family, weight)
    cmap = info["cmap"]
    hmtx = info["hmtx"]
    upem = info["upem"]
    total = 0
    for ch in text:
        cp = ord(ch)
        gname = cmap.get(cp) or cmap.get(32) or ".notdef"
        adv = hmtx.get(gname, (upem * 0.5, 0))[0]
        total += adv
    return (total / upem) * size


def subset_font_data_uri(family: str, weight: int, chars: str) -> str:
    """Subset a WOFF font to exactly the characters used and return a base64 data URI."""
    info = _load_font(family, weight)
    tt = TTFont(str(info["path"]))
    unique_chars = "".join(sorted(set(chars) | {" "}))
    options = subset.Options()
    options.flavor = "woff"
    options.desubroutinize = True
    sub = subset.Subsetter(options)
    sub.populate(text=unique_chars)
    sub.subset(tt)
    buf = io.BytesIO()
    tt.save(buf)
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:font/woff;base64,{b64}"


def build_font_css(used_by_font: dict[tuple[str, int], set[str]]) -> str:
    """Generate @font-face CSS rules for only the fonts/characters used in a card."""
    rules = []
    for (family, weight), chars in sorted(used_by_font.items()):
        if not chars:
            continue
        uri = subset_font_data_uri(family, weight, "".join(chars))
        rules.append(
            f"@font-face{{font-family:'{family}';font-style:normal;font-weight:{weight};"
            f"src:url('{uri}') format('woff');}}"
        )
    return "\n".join(rules)


# ---------------------------------------------------------------------------
# XML / Color / Icon Helpers
# ---------------------------------------------------------------------------
def esc(s: Any) -> str:
    """Escape XML entities including & -> &amp;."""
    return html.escape(str(s), quote=True)


def load_icons() -> dict[str, dict[str, str]]:
    with open(ICONS_PATH, "r", encoding="utf-8") as fp:
        return json.load(fp)


ICONS = load_icons()


def darken_light_hex(hex_str: str, max_lum: float = 0.56) -> str:
    """Darken very light brand colors so they remain crisp on glossy cream 3D balls."""
    h = hex_str.lstrip("#")
    if len(h) != 6:
        return "#2A2C30"
    r, g, b = (int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4))
    lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
    if lum <= max_lum:
        return "#" + h.upper()
    hue, lit, sat = colorsys.rgb_to_hls(r, g, b)
    lit = min(lit, 0.36)
    nr, ng, nb = colorsys.hls_to_rgb(hue, lit, sat)
    return "#{:02X}{:02X}{:02X}".format(int(nr * 255), int(ng * 255), int(nb * 255))


def icon_svg(slug: str, x: float, y: float, size: float, color: str | None = None, opacity: float = 1.0) -> str:
    ic = ICONS.get(slug)
    if not ic:
        return ""
    fill = color or ("#" + ic["hex"])
    scale = size / 24.0
    op_attr = f' fill-opacity="{opacity:.2f}"' if opacity < 1.0 else ""
    return (
        f'<g transform="translate({x:.2f},{y:.2f}) scale({scale:.4f})">'
        f'<path d="{esc(ic["path"])}" fill="{esc(fill)}"{op_attr}/>'
        f"</g>"
    )


# ---------------------------------------------------------------------------
# GitHub Data Fetching (GraphQL -> Public REST/HTML -> Sample Fallback)
# ---------------------------------------------------------------------------
def _http_get(url: str, headers: dict[str, str] | None = None, timeout: int = 15) -> bytes:
    hdrs = {"User-Agent": "samir-60-profile-renderer/1.0"}
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(url, headers=hdrs)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def _graphql(query: str, variables: dict[str, Any]) -> dict[str, Any]:
    body = json.dumps({"query": query, "variables": variables}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=body,
        headers={
            "Authorization": f"Bearer {GITHUB_TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": "samir-60-profile-renderer/1.0",
        },
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if "errors" in data:
        raise RuntimeError(str(data["errors"]))
    return data["data"]


def _scrape_achievements(username: str) -> list[dict[str, Any]]:
    try:
        raw = _http_get(f"https://github.com/{username}?tab=achievements").decode("utf-8", errors="replace")
    except Exception:
        try:
            raw = _http_get(f"https://github.com/{username}").decode("utf-8", errors="replace")
        except Exception:
            return []
    found: list[dict[str, Any]] = []
    seen = set()
    for m in re.finditer(r'alt="Achievement:\s*([^"]+)"', raw):
        name = m.group(1).strip()
        if name in seen:
            continue
        seen.add(name)
        snippet = raw[m.start() : m.start() + 450]
        tier_m = re.search(r'achievement-tier-label[^>]*>\s*x(\d+)', snippet)
        tier = int(tier_m.group(1)) if tier_m else 1
        found.append({"name": name, "tier": tier, "unlocked": True})
    return found


def _compute_streaks(days: list[dict[str, Any]]) -> tuple[int, str, str, int, str, str]:
    """Return (current_streak, cur_start, cur_end, longest_streak, long_start, long_end)."""
    if not days:
        return (0, "", "", 0, "", "")
    # Longest streak
    best_len = 0
    best_s = best_e = ""
    run_len = 0
    run_s = ""
    for d in days:
        if d["count"] > 0:
            if run_len == 0:
                run_s = d["date"]
            run_len += 1
            if run_len >= best_len:
                best_len = run_len
                best_s = run_s
                best_e = d["date"]
        else:
            run_len = 0

    # Current streak (allow today to be 0 if yesterday > 0)
    cur_len = 0
    cur_s = cur_e = ""
    idx = len(days) - 1
    if idx >= 0 and days[idx]["count"] == 0 and idx - 1 >= 0 and days[idx - 1]["count"] > 0:
        idx -= 1
    while idx >= 0 and days[idx]["count"] > 0:
        if cur_len == 0:
            cur_e = days[idx]["date"]
        cur_s = days[idx]["date"]
        cur_len += 1
        idx -= 1
    return (cur_len, cur_s, cur_e, best_len, best_s, best_e)


def _sample_fallback(username: str) -> dict[str, Any]:
    today = dt.date.today()
    days = []
    rng = random.Random(60)
    for i in range(365):
        d = today - dt.timedelta(days=364 - i)
        cnt = rng.choice([0, 0, 0, 1, 2, 4, 7]) if i > 200 else 0
        lvl = 0 if cnt == 0 else (1 if cnt <= 2 else (2 if cnt <= 4 else 3))
        days.append({"date": d.isoformat(), "count": cnt, "level": lvl})
    return {
        "source": "sample",
        "username": username,
        "name": PROFILE["name"],
        "avatar_url": f"https://avatars.githubusercontent.com/{username}",
        "followers": 1,
        "repos": 12,
        "contributed_to": 2,
        "stars": 2,
        "commits": 90,
        "prs": 0,
        "issues": 0,
        "total_contributions": sum(d["count"] for d in days),
        "years": 1.2,
        "created_at": "2025-09-10",
        "languages": [
            ("TypeScript", 1010634, "#3178C6"),
            ("Java", 424057, "#B07219"),
            ("JavaScript", 400563, "#F1E05A"),
            ("PHP", 314601, "#4F5D95"),
            ("HTML", 300285, "#E34C26"),
            ("CSS", 190418, "#563D7C"),
            ("Python", 101895, "#3572A5"),
        ],
        "days": days,
        "achievements": [],
    }


def _fetch_all_time_html_days(username: str, start_year: int, end_year: int) -> list[dict[str, Any]]:
    """Fetch contribution days across all years from start_year to end_year via public HTML."""
    by_date: dict[str, dict[str, Any]] = {}
    for yr in range(start_year, end_year + 1):
        url = f"https://github.com/users/{username}/contributions?from={yr}-01-01&to={yr}-12-31"
        contrib_html = _http_get(url).decode("utf-8", errors="replace")
        tips = dict(re.findall(r'for="(contribution-day-component-[^"]+)"[^>]*>([^<]+)<', contrib_html))
        cells = re.findall(
            r'data-date="(\d{4}-\d{2}-\d{2})"[^>]*id="(contribution-day-component-[^"]+)"[^>]*data-level="(\d+)"',
            contrib_html,
        )
        for dt_str, cid, lvl in cells:
            tip = tips.get(cid, "")
            m = re.match(r"(\d+)\s+contribution", tip)
            cnt = int(m.group(1)) if m else 0
            by_date[dt_str] = {"date": dt_str, "count": cnt, "level": int(lvl)}
    return sorted(by_date.values(), key=lambda x: x["date"])


def fetch_github_data(username: str) -> dict[str, Any]:
    """Fetch all-time real GitHub data via GraphQL (if GITHUB_TOKEN) or public REST/HTML."""
    if GITHUB_TOKEN:
        meta_q = """
        query($login: String!) {
          user(login: $login) {
            name
            avatarUrl(size: 256)
            createdAt
            followers { totalCount }
            repositories(first: 100, ownerAffiliations: OWNER, orderBy: {field: PUSHED_AT, direction: DESC}) {
              totalCount
              nodes {
                name
                description
                url
                isPrivate
                isFork
                stargazerCount
                primaryLanguage { name }
                languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
                  edges {
                    size
                    node { name color }
                  }
                }
              }
            }
            pinnedItems(first: 4, types: REPOSITORY) {
              nodes {
                ... on Repository {
                  name
                  description
                  url
                  isPrivate
                  primaryLanguage { name }
                }
              }
            }
            repositoriesContributedTo(first: 1, contributionTypes: [COMMIT, PULL_REQUEST, ISSUE]) {
              totalCount
            }
          }
        }
        """
        cal_q = """
        query($login: String!, $from: DateTime!, $to: DateTime!) {
          user(login: $login) {
            contributionsCollection(from: $from, to: $to) {
              totalCommitContributions
              totalPullRequestContributions
              totalIssueContributions
              contributionCalendar {
                totalContributions
                weeks {
                  contributionDays {
                    date
                    contributionCount
                    contributionLevel
                  }
                }
              }
            }
          }
        }
        """
        try:
            res = _graphql(meta_q, {"login": username})["user"]
            created = dt.date.fromisoformat(res["createdAt"][:10])
            today = dt.date.today()
            lvl_map = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}

            all_days: dict[str, dict[str, Any]] = {}
            total_commits = 0
            total_prs = 0
            total_issues = 0
            total_contribs = 0

            cur_start = created
            while cur_start <= today:
                cur_end = min(today, cur_start + dt.timedelta(days=364))
                f_iso = f"{cur_start.isoformat()}T00:00:00Z"
                t_iso = f"{cur_end.isoformat()}T23:59:59Z"
                cc = _graphql(cal_q, {"login": username, "from": f_iso, "to": t_iso})["user"]["contributionsCollection"]
                total_commits += cc["totalCommitContributions"]
                total_prs += cc["totalPullRequestContributions"]
                total_issues += cc["totalIssueContributions"]
                total_contribs += cc["contributionCalendar"]["totalContributions"]
                for wk in cc["contributionCalendar"]["weeks"]:
                    for d in wk["contributionDays"]:
                        all_days[d["date"]] = {
                            "date": d["date"],
                            "count": d["contributionCount"],
                            "level": lvl_map.get(d["contributionLevel"], 0),
                        }
                cur_start = cur_end + dt.timedelta(days=1)

            days = sorted(all_days.values(), key=lambda x: x["date"])
            last_365 = [d for d in days if d["date"] >= (today - dt.timedelta(days=365)).isoformat()]

            lang_totals: dict[str, list[Any]] = {}
            stars = 0
            for repo in res["repositories"]["nodes"]:
                stars += repo["stargazerCount"]
                if not repo.get("isFork"):
                    for edge in repo["languages"]["edges"]:
                        nm = edge["node"]["name"]
                        clr = edge["node"]["color"] or TANGERINE
                        if nm not in lang_totals:
                            lang_totals[nm] = [0, clr]
                        lang_totals[nm][0] += edge["size"]
            langs = sorted([(k, v[0], v[1]) for k, v in lang_totals.items()], key=lambda x: -x[1])

            # Real pinned or top public repos for Card 11
            pinned = [p for p in res.get("pinnedItems", {}).get("nodes", []) if p]
            if len(pinned) < 4:
                pub_repos = [r for r in res["repositories"]["nodes"] if not r.get("isPrivate") and not r.get("isFork") and r["name"].lower() != username.lower()]
                pub_repos.sort(key=lambda r: (-r["stargazerCount"], 0))
                seen_n = {p["name"] for p in pinned}
                for r in pub_repos:
                    if r["name"] not in seen_n:
                        pinned.append(r)
                        seen_n.add(r["name"])
                    if len(pinned) == 4:
                        break
            real_projects = []
            proj_colors = [TANGERINE, BLUSH, SAGE, BUTTER]
            lang_to_tech = {
                "TypeScript": ["typescript", "react", "tailwindcss", "vercel"],
                "JavaScript": ["javascript", "nodedotjs", "react", "git"],
                "Python": ["python", "linux", "gnubash", "git"],
                "Java": ["openjdk", "mysql", "git", "github"],
                "PHP": ["php", "typescript", "mysql", "cloudflare"],
                "HTML": ["html5", "css", "javascript", "git"],
            }
            for i, p in enumerate(pinned[:4]):
                plang = (p.get("primaryLanguage") or {}).get("name") or "Code"
                real_projects.append({
                    "name": p["name"],
                    "desc": p.get("description") or f"GitHub repository {p['name']} built with {plang}.",
                    "lang": plang,
                    "tech": lang_to_tech.get(plang, ["git", "github"]),
                    "url": p.get("url") or f"https://github.com/{username}/{p['name']}",
                    "color": proj_colors[i % 4],
                    "visibility": "Private" if p.get("isPrivate") else "Public",
                })
            years = round((today - created).days / 365.25, 1)
            return {
                "source": "graphql_all_time",
                "username": username,
                "name": res["name"] or PROFILE["name"],
                "avatar_url": res["avatarUrl"],
                "followers": res["followers"]["totalCount"],
                "repos": res["repositories"]["totalCount"],
                "contributed_to": res["repositoriesContributedTo"]["totalCount"],
                "stars": stars,
                "commits": total_commits,
                "prs": total_prs,
                "issues": total_issues,
                "total_contributions": total_contribs,
                "yearly_contributions": sum(d["count"] for d in last_365),
                "years": years,
                "created_at": created.isoformat(),
                "languages": langs,
                "days": days,
                "projects": real_projects or PROFILE["projects"],
                "achievements": _scrape_achievements(username),
            }
        except Exception as e:
            print(f"[warn] GraphQL failed ({e}), trying public REST/HTML...")

    # Public REST + all-time HTML fallback (works locally without GITHUB_TOKEN)
    try:
        user = json.loads(_http_get(f"https://api.github.com/users/{username}").decode("utf-8"))
        repos = json.loads(_http_get(f"https://api.github.com/users/{username}/repos?per_page=100").decode("utf-8"))
        stars = sum(r.get("stargazers_count", 0) for r in repos)
        lang_bytes: dict[str, int] = {}
        for r in repos:
            if not r.get("fork") and r.get("languages_url"):
                try:
                    lmap = json.loads(_http_get(r["languages_url"]).decode("utf-8"))
                    for k, v in lmap.items():
                        lang_bytes[k] = lang_bytes.get(k, 0) + v
                except Exception:
                    pass
        lang_colors = {
            "TypeScript": "#3178C6",
            "Java": "#B07219",
            "JavaScript": "#F1E05A",
            "PHP": "#4F5D95",
            "HTML": "#E34C26",
            "CSS": "#563D7C",
            "Python": "#3572A5",
            "Blade": "#F7523F",
            "PowerShell": "#012456",
        }
        langs = sorted([(k, v, lang_colors.get(k, TANGERINE)) for k, v in lang_bytes.items()], key=lambda x: -x[1])

        created = dt.date.fromisoformat(user["created_at"][:10])
        today = dt.date.today()
        days = _fetch_all_time_html_days(username, created.year, today.year)
        days = [d for d in days if d["date"] >= created.isoformat() and d["date"] <= today.isoformat()]
        last_365 = [d for d in days if d["date"] >= (today - dt.timedelta(days=365)).isoformat()]
        total_c = sum(d["count"] for d in days)
        years = round((today - created).days / 365.25, 1)

        return {
            "source": "public_rest_all_time",
            "username": username,
            "name": user.get("name") or PROFILE["name"],
            "avatar_url": user.get("avatar_url") or f"https://avatars.githubusercontent.com/{username}",
            "followers": user.get("followers", 0),
            "repos": user.get("public_repos", len(repos)),
            "contributed_to": 0,
            "stars": stars,
            "commits": total_c,
            "prs": 0,
            "issues": 0,
            "total_contributions": total_c,
            "yearly_contributions": sum(d["count"] for d in last_365),
            "years": years,
            "created_at": created.isoformat(),
            "languages": langs,
            "days": days,
            "achievements": _scrape_achievements(username),
        }
    except Exception as e:
        print(f"[warn] Public GitHub REST failed ({e}), trying HTML scrape...")
        try:
            today = dt.date.today()
            days = _fetch_all_time_html_days(username, 2025, today.year)
            days = [d for d in days if d["date"] <= today.isoformat()]
            if not days:
                raise RuntimeError("No contribution days parsed")
            last_365 = [d for d in days if d["date"] >= (today - dt.timedelta(days=365)).isoformat()]
            total_c = sum(d["count"] for d in days)
            base = _sample_fallback(username)
            base["source"] = "html_all_time"
            base["days"] = days
            base["total_contributions"] = total_c
            base["yearly_contributions"] = sum(d["count"] for d in last_365)
            base["commits"] = total_c
            return base
        except Exception as e2:
            print(f"[warn] HTML scrape failed ({e2}), using clearly labelled sample data.")
            return _sample_fallback(username)


def fetch_avatar_image(url: str) -> tuple[str, list[tuple[float, float, str]]]:
    """Download avatar, return (base64 JPEG data URI, ~450 sampled (nx, ny, hex) tiles)."""
    try:
        raw = _http_get(url)
        img = Image.open(io.BytesIO(raw)).convert("RGB")
    except Exception:
        img = Image.new("RGB", (240, 240), (35, 38, 44))
    # Embed 200x200 JPEG for crispness & reasonable SVG size
    img_lg = img.resize((200, 200), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    img_lg.save(buf, format="JPEG", quality=86)
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    data_uri = f"data:image/jpeg;base64,{b64}"

    # Sample ~450 circular tiles (24x24 grid inside circle -> ~452 tiles)
    grid = 24
    small = img.resize((grid, grid), Image.Resampling.BILINEAR)
    tiles: list[tuple[float, float, str]] = []
    half = (grid - 1) / 2.0
    for gy in range(grid):
        for gx in range(grid):
            nx = (gx - half) / (grid / 2.0)
            ny = (gy - half) / (grid / 2.0)
            if nx * nx + ny * ny <= 0.96:
                r, g, b = small.getpixel((gx, gy))
                tiles.append((nx, ny, f"#{r:02X}{g:02X}{b:02X}"))
    return data_uri, tiles


# ---------------------------------------------------------------------------
# SVG Wrapper Helper
# ---------------------------------------------------------------------------
def wrap_svg(
    width: int,
    height: int,
    defs: str,
    styles: str,
    body: str,
    used_fonts: dict[tuple[str, int], set[str]],
    title: str,
    card_border: bool = True,
) -> str:
    font_css = build_font_css(used_fonts)
    reduced = (
        "@media (prefers-reduced-motion: reduce){"
        "*{animation-duration:0.001ms !important;animation-iteration-count:1 !important;"
        "animation-delay:0ms !important;transition:none !important;}"
        "}"
    )
    bg_rect = (
        f'<rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" '
        f'rx="18" fill="{BG_CARD}" stroke="{BORDER}"/>'
        if card_border
        else ""
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-label="{esc(title)}">\n'
        f"<title>{esc(title)}</title>\n"
        f"<defs>\n{defs}\n</defs>\n"
        f"<style>\n{font_css}\n{styles}\n{reduced}\n</style>\n"
        f"{bg_rect}\n"
        f"{body}\n"
        f"</svg>\n"
    )


def track_chars(used: dict[tuple[str, int], set[str]], family: str, weight: int, text: str) -> None:
    used.setdefault((family, weight), set()).update(text)


# ---------------------------------------------------------------------------
# Card 01: Header
# ---------------------------------------------------------------------------
def render_header(data: dict[str, Any], avatar_uri: str, tiles: list[tuple[float, float, str]]) -> str:
    W, H = 1280, 440
    used: dict[tuple[str, int], set[str]] = {}
    cx, cy = 220.0, 220.0
    av_r = 86.0

    # 52 weekly radial bars
    days = data["days"]
    weeks_bars = []
    for w in range(52):
        chunk = days[w * 7 : (w + 1) * 7] if len(days) >= (w + 1) * 7 else []
        w_sum = sum(d["count"] for d in chunk)
        angle = (w / 52.0) * 2 * math.pi - math.pi / 2
        bar_len = 6.0 + min(26.0, w_sum * 1.15)
        r0 = av_r + 16.0
        r1 = r0 + bar_len
        x0 = cx + r0 * math.cos(angle)
        y0 = cy + r0 * math.sin(angle)
        x1 = cx + r1 * math.cos(angle)
        y1 = cy + r1 * math.sin(angle)
        if w_sum == 0:
            col = HEAT[0]
        elif w_sum <= 2:
            col = HEAT[1]
        elif w_sum <= 6:
            col = HEAT[2]
        elif w_sum <= 12:
            col = HEAT[3]
        elif w_sum <= 22:
            col = HEAT[4]
        else:
            col = HEAT[5]
        weeks_bars.append(
            f'<line x1="{x0:.1f}" y1="{y0:.1f}" x2="{x1:.1f}" y2="{y1:.1f}" '
            f'stroke="{col}" stroke-width="4" stroke-linecap="round"/>'
        )

    # ~450 colour tiles assembling into avatar
    rng = random.Random(42)
    tile_size = (av_r * 2.0) / 24.0 + 0.6
    tile_els = []
    for idx, (nx, ny, hx) in enumerate(tiles):
        tx = cx + nx * av_r - tile_size / 2
        ty = cy + ny * av_r - tile_size / 2
        dx = rng.uniform(-110, 110)
        dy = rng.uniform(-110, 110)
        rot = rng.uniform(-180, 180)
        delay = (idx % 30) * 0.03
        if STATIC:
            continue
        tile_els.append(
            f'<rect class="tile" x="{tx:.1f}" y="{ty:.1f}" width="{tile_size:.1f}" height="{tile_size:.1f}" '
            f'rx="1.5" fill="{hx}" style="--dx:{dx:.1f}px;--dy:{dy:.1f}px;--r:{rot:.0f}deg;'
            f'animation-delay:{delay:.2f}s"/>'
        )

    # 8 orbiting tech logos on dashed circle (r=148)
    orbit_slugs = ["typescript", "python", "react", "nodedotjs", "threedotjs", "openjdk", "docker", "postgresql"]
    orbit_r = 148.0
    orbit_els = []
    for i, slug in enumerate(orbit_slugs):
        ang = (i / len(orbit_slugs)) * 2 * math.pi
        ox = cx + orbit_r * math.cos(ang)
        oy = cy + orbit_r * math.sin(ang)
        ic = ICONS.get(slug, {})
        col = darken_light_hex(ic.get("hex", "FF8A3D"), 0.85) if ic.get("hex", "").lower() in ("ffffff", "000000") else "#" + ic.get("hex", "FF8A3D")
        if ic.get("hex", "").lower() in ("000000", "181717", "24292e"):
            col = TEXT
        orbit_els.append(
            f'<g transform="translate({ox:.1f},{oy:.1f})">'
            f'<g class="orb-upright">'
            f'<circle r="16" fill="{SURFACE}" stroke="{BORDER}" stroke-width="1.2"/>'
            f'{icon_svg(slug, -9, -9, 18, col)}'
            f'</g></g>'
        )

    # Right-side content
    rx = 440.0
    whoami = "~/github $ whoami"
    name = data["name"]
    track_chars(used, "Fragment Mono", 400, whoami)
    track_chars(used, "Bricolage Grotesque", 800, name)

    roles = PROFILE["roles"]
    for r in roles:
        track_chars(used, "Fragment Mono", 400, r)

    # Info lines
    loc_txt = PROFILE["location"]
    col_txt = PROFILE["college"]
    lrn_txt = f"Learning: {PROFILE['learning']}"
    for t in (loc_txt, col_txt, lrn_txt, PROFILE["status"]):
        track_chars(used, "Bricolage Grotesque", 500, t)

    # Stats pills
    stats = [
        ("Followers", str(data["followers"]), TANGERINE),
        ("Stars", str(data["stars"]), BUTTER),
        ("Repos", str(data["repos"]), SAGE),
        ("All-Time Contribs", str(data["total_contributions"]), BLUSH),
    ]
    pill_svg = []
    px = rx
    py = 336.0
    for lbl, val, col in stats:
        track_chars(used, "Bricolage Grotesque", 700, val)
        track_chars(used, "Fragment Mono", 400, lbl)
        vw = measure_text(val, "Bricolage Grotesque", 700, 20)
        lw = measure_text(lbl, "Fragment Mono", 400, 12)
        pw = max(112.0, max(vw, lw) + 34.0)
        pill_svg.append(
            f'<rect x="{px:.1f}" y="{py:.1f}" width="{pw:.1f}" height="58" rx="12" '
            f'fill="{SURFACE}" stroke="{BORDER}"/>'
            f'<circle cx="{px + 14:.1f}" cy="{py + 20:.1f}" r="4" fill="{col}"/>'
            f'<text x="{px + 25:.1f}" y="{py + 25:.1f}" font-family="\'Bricolage Grotesque\'" '
            f'font-weight="700" font-size="20" fill="{TEXT}">{esc(val)}</text>'
            f'<text x="{px + 14:.1f}" y="{py + 44:.1f}" font-family="\'Fragment Mono\'" '
            f'font-size="12" fill="{MUTED}">{esc(lbl)}</text>'
        )
        px += pw + 14.0

    # Status bubble width
    st_w = measure_text(PROFILE["status"], "Bricolage Grotesque", 500, 12) + 34.0
    status_bubble = (
        f'<g transform="translate({cx - st_w / 2:.1f},{cy + av_r + 10:.1f})">'
        f'<rect width="{st_w:.1f}" height="26" rx="13" fill="{SURFACE}" stroke="{BORDER}"/>'
        f'<circle cx="13" cy="13" r="4" fill="{SAGE}"/>'
        f'<text x="23" y="17" font-family="\'Bricolage Grotesque\'" font-weight="500" font-size="12" fill="{TEXT}">'
        f'{esc(PROFILE["status"])}</text></g>'
    )

    # Role typewriter (single clean line with clipPath reveal — zero overlap)
    role_text = "> " + PROFILE["roles"][0]
    track_chars(used, "Fragment Mono", 400, role_text)
    role_w = measure_text(role_text, "Fragment Mono", 400, 18)

    defs = f"""
    <clipPath id="avClip"><circle cx="{cx:.1f}" cy="{cy:.1f}" r="{av_r:.1f}"/></clipPath>
    <clipPath id="roleClip"><rect class="role-mask" x="{rx:.1f}" y="172" width="{role_w + 10:.1f}" height="32"/></clipPath>
    <linearGradient id="ringGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{TANGERINE}"/>
      <stop offset="50%" stop-color="{BUTTER}"/>
      <stop offset="100%" stop-color="{SAGE}"/>
    </linearGradient>
    <linearGradient id="scanGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0"/>
      <stop offset="50%" stop-color="#FFFFFF" stop-opacity="0.45"/>
      <stop offset="100%" stop-color="#FFFFFF" stop-opacity="0"/>
    </linearGradient>
    """

    anim_css = "" if STATIC else f"""
    .ring-spin{{transform-origin:{cx}px {cy}px;animation:spin 12s linear infinite;}}
    .orb-spin{{transform-origin:{cx}px {cy}px;animation:spin 36s linear infinite;}}
    .orb-upright{{animation:spinRev 36s linear infinite;}}
    .tile{{transform-box:fill-box;transform-origin:center;animation:tileAssemble 14s ease-in-out infinite;}}
    .av-photo{{animation:photoFade 14s ease-in-out infinite;}}
    .scan-bar{{animation:scanSweep 14s ease-in-out infinite;}}
    .role-mask{{animation:roleType 7s steps(48,end) infinite;}}
    .cursor{{animation:blink 0.9s steps(2,start) infinite;}}
    @keyframes spin{{to{{transform:rotate(360deg);}}}}
    @keyframes spinRev{{to{{transform:rotate(-360deg);}}}}
    @keyframes blink{{0%,49%{{opacity:1;}}50%,100%{{opacity:0;}}}}
    @keyframes roleType{{0%{{width:0;}}45%,90%{{width:{role_w + 10:.1f}px;}}100%{{width:0;}}}}
    @keyframes tileAssemble{{
      0%{{opacity:0;transform:translate(var(--dx),var(--dy)) rotate(var(--r)) scale(0.3);}}
      18%,52%{{opacity:1;transform:translate(0px,0px) rotate(0deg) scale(1);}}
      64%,86%{{opacity:0;transform:translate(0px,0px) rotate(0deg) scale(1);}}
      96%,100%{{opacity:0;transform:translate(var(--dx),var(--dy)) rotate(var(--r)) scale(0.3);}}
    }}
    @keyframes photoFade{{
      0%,16%{{opacity:0;}}
      26%,84%{{opacity:1;}}
      95%,100%{{opacity:0;}}
    }}
    @keyframes scanSweep{{
      0%,26%{{transform:translateX(-200px);opacity:0;}}
      30%{{opacity:1;}}
      42%{{transform:translateX(200px);opacity:0;}}
      100%{{transform:translateX(200px);opacity:0;}}
    }}
    """
    static_role = f'<text x="{rx:.1f}" y="196" font-family="\'Fragment Mono\'" font-size="18" fill="{TANGERINE}">{esc(role_text)}</text>'
    anim_role = f'<g clip-path="url(#roleClip)">{static_role}</g>'

    body = f"""
    <g opacity="0.95">{''.join(weeks_bars)}</g>
    <circle cx="{cx:.1f}" cy="{cy:.1f}" r="{orbit_r:.1f}" fill="none" stroke="{BORDER}" stroke-width="1.4" stroke-dasharray="5 7"/>
    <g class="orb-spin">{''.join(orbit_els)}</g>
    <circle class="ring-spin" cx="{cx:.1f}" cy="{cy:.1f}" r="{av_r + 8:.1f}" fill="none" stroke="url(#ringGrad)" stroke-width="3.5" stroke-dasharray="140 28 60 20"/>
    <g clip-path="url(#avClip)">
      <rect x="{cx - av_r:.1f}" y="{cy - av_r:.1f}" width="{av_r * 2:.1f}" height="{av_r * 2:.1f}" fill="{SURFACE}"/>
      {''.join(tile_els)}
      <image class="av-photo" href="{avatar_uri}" x="{cx - av_r:.1f}" y="{cy - av_r:.1f}" width="{av_r * 2:.1f}" height="{av_r * 2:.1f}" preserveAspectRatio="xMidYMid slice"/>
      <rect class="scan-bar" x="{cx - 35:.1f}" y="{cy - av_r:.1f}" width="70" height="{av_r * 2:.1f}" fill="url(#scanGrad)" opacity="0"/>
    </g>
    {status_bubble}

    <text x="{rx:.1f}" y="76" font-family="'Fragment Mono'" font-size="15" fill="{MUTED}">{esc(whoami)}</text>
    <text x="{rx:.1f}" y="150" font-family="'Bricolage Grotesque'" font-weight="800" font-size="70" fill="{TEXT}" letter-spacing="-1.5">{esc(name)}</text>
    {static_role if STATIC else anim_role}
    <rect class="cursor" x="{rx + role_w + 8:.1f}" y="180" width="10" height="20" rx="2" fill="{TANGERINE}"/>

    <!-- Location / College / Learning with drawn icons -->
    <g transform="translate({rx:.1f},222)">
      <path d="M8 1C4.9 1 2.5 3.4 2.5 6.5c0 4.2 5.5 9.5 5.5 9.5s5.5-5.3 5.5-9.5C13.5 3.4 11.1 1 8 1zm0 7.5a2 2 0 1 1 0-4 2 2 0 0 1 0 4z" fill="{TANGERINE}"/>
      <text x="24" y="13" font-family="'Bricolage Grotesque'" font-weight="500" font-size="15" fill="{TEXT}">{esc(loc_txt)}</text>
    </g>
    <g transform="translate({rx:.1f},254)">
      <path d="M8 2L1 5.5 8 9l7-3.5L8 2zm-4.5 5.2v4.3c0 1.4 2 2.5 4.5 2.5s4.5-1.1 4.5-2.5V7.2L8 9.5 3.5 7.2z" fill="{BUTTER}"/>
      <text x="24" y="13" font-family="'Bricolage Grotesque'" font-weight="500" font-size="15" fill="{TEXT}">{esc(col_txt)}</text>
    </g>
    <g transform="translate({rx:.1f},286)">
      <path d="M8 1.5l1.8 4.2 4.5.4-3.4 3 1 4.4L8 11.2l-3.9 2.3 1-4.4-3.4-3 4.5-.4z" fill="{SAGE}"/>
      <text x="24" y="13" font-family="'Bricolage Grotesque'" font-weight="500" font-size="15" fill="{MUTED}">{esc(lrn_txt)}</text>
    </g>

    {''.join(pill_svg)}
    """
    return wrap_svg(W, H, defs, anim_css, body, used, f"{name} - GitHub Header")


# ---------------------------------------------------------------------------
# Card 02: About as a Chat App
# ---------------------------------------------------------------------------
def render_about(avatar_uri: str) -> str:
    W, H = 1280, 580
    used: dict[tuple[str, int], set[str]] = {}
    hdr_name = PROFILE["name"]
    hdr_sub = "online - usually replies in a commit"
    track_chars(used, "Bricolage Grotesque", 700, hdr_name)
    track_chars(used, "Fragment Mono", 400, hdr_sub)

    messages = [
        ("L", "Hey Samir! What are you building right now?"),
        ("R", "Scaling Softyx Limited & shipping full-stack TypeScript web platforms."),
        ("L", "Where are you studying?"),
        ("R", "B.Sc. in CSE at Metropolitan University, Sylhet (2025 - 2029)."),
        ("L", "What kind of problems do you love solving?"),
        ("R", "E-commerce fraud detection, 3D web experiences & RF security tools."),
        ("L", "What is next on your learning roadmap?"),
        ("R", "Diving deep into AI, Data Science & resilient distributed systems."),
    ]

    bubbles_svg = []
    css_parts = []
    y = 92.0
    for idx, (side, msg) in enumerate(messages):
        track_chars(used, "Bricolage Grotesque", 500, msg)
        tw = measure_text(msg, "Bricolage Grotesque", 500, 15.5)
        bw = min(760.0, tw + 36.0)
        bh = 44.0
        bx = 40.0 if side == "L" else (W - 40.0 - bw)
        fill = "#1B1D22" if side == "L" else TANGERINE
        tcol = TEXT if side == "L" else "#0F1012"
        stroke = f' stroke="{BORDER}"' if side == "L" else ""

        # Typing indicator + bubble timing on 22s loop
        t_start = idx * 2.3
        t_pop = t_start + 0.75
        p_s = (t_start / 22.0) * 100
        p_p = (t_pop / 22.0) * 100
        if not STATIC:
            if idx == 0:
                css_parts.append(
                    f".b0{{opacity:1;animation:pop0 22s ease-out infinite;}}"
                    f"@keyframes pop0{{0%,92%{{opacity:1;transform:translateY(0);}}97%,100%{{opacity:0;}}}}"
                )
            else:
                css_parts.append(
                    f".b{idx}{{opacity:0;animation:pop{idx} 22s ease-out infinite;}}"
                    f"@keyframes pop{idx}{{0%,{max(0,p_p-0.5):.1f}%{{opacity:0;transform:translateY(8px);}}"
                    f"{p_p+1.5:.1f}%,92%{{opacity:1;transform:translateY(0);}}97%,100%{{opacity:0;}}}}"
                    f".t{idx}{{opacity:0;animation:typ{idx} 22s ease-in-out infinite;}}"
                    f"@keyframes typ{idx}{{0%,{p_s:.1f}%{{opacity:0;}}{p_s+0.5:.1f}%,{p_p-0.5:.1f}%{{opacity:1;}}{p_p:.1f}%,100%{{opacity:0;}}}}"
                )
                tx = bx if side == "L" else (W - 40.0 - 62.0)
                bubbles_svg.append(
                    f'<g class="t{idx}">'
                    f'<rect x="{tx:.1f}" y="{y + 6:.1f}" width="62" height="32" rx="16" fill="{SURFACE}" stroke="{BORDER}"/>'
                    f'<circle class="dot d1" cx="{tx + 19:.1f}" cy="{y + 22:.1f}" r="3.5" fill="{MUTED}"/>'
                    f'<circle class="dot d2" cx="{tx + 31:.1f}" cy="{y + 22:.1f}" r="3.5" fill="{MUTED}"/>'
                    f'<circle class="dot d3" cx="{tx + 43:.1f}" cy="{y + 22:.1f}" r="3.5" fill="{MUTED}"/>'
                    f"</g>"
                )

        bubbles_svg.append(
            f'<g class="b{idx}">'
            f'<rect x="{bx:.1f}" y="{y:.1f}" width="{bw:.1f}" height="{bh:.1f}" rx="16" fill="{fill}"{stroke}/>'
            f'<text x="{bx + 18:.1f}" y="{y + 27:.1f}" font-family="\'Bricolage Grotesque\'" '
            f'font-weight="500" font-size="15.5" fill="{tcol}">{esc(msg)}</text>'
            f"</g>"
        )
        y += 58.0

    if not STATIC:
        css_parts.append(
            ".dot{animation:bounce 1s infinite ease-in-out;}"
            ".d2{animation-delay:0.15s;}.d3{animation-delay:0.3s;}"
            "@keyframes bounce{0%,80%,100%{transform:translateY(0);}40%{transform:translateY(-4px);}}"
        )

    defs = '<clipPath id="miniAv"><circle cx="48" cy="40" r="20"/></clipPath>'
    body = f"""
    <rect x="1" y="1" width="{W - 2}" height="74" rx="18" fill="{SURFACE}"/>
    <rect x="1" y="56" width="{W - 2}" height="20" fill="{SURFACE}"/>
    <line x1="0" y1="76" x2="{W}" y2="76" stroke="{BORDER}"/>
    <image href="{avatar_uri}" x="28" y="20" width="40" height="40" clip-path="url(#miniAv)" preserveAspectRatio="xMidYMid slice"/>
    <circle cx="62" cy="54" r="5.5" fill="{SAGE}" stroke="{SURFACE}" stroke-width="2"/>
    <text x="82" y="37" font-family="'Bricolage Grotesque'" font-weight="700" font-size="17" fill="{TEXT}">{esc(hdr_name)}</text>
    <text x="82" y="55" font-family="'Fragment Mono'" font-size="12.5" fill="{SAGE}">{esc(hdr_sub)}</text>
    {''.join(bubbles_svg)}
    """
    return wrap_svg(W, H, defs, "\n".join(css_parts), body, used, "About Samir Qureshi - Chat")


# ---------------------------------------------------------------------------
# Card 03: Tech Stack (36 tools on 3 tilted 3D rings)
# ---------------------------------------------------------------------------
def render_tech_stack() -> str:
    W, H = 1280, 500
    used: dict[tuple[str, int], set[str]] = {}
    title = "TECH STACK // 36 TOOLS IN 3D ORBIT"
    track_chars(used, "Fragment Mono", 400, title)

    defs_parts = [
        """
        <radialGradient id="creamBall" cx="34%" cy="28%" r="68%">
          <stop offset="0%" stop-color="#FFFFFF"/>
          <stop offset="55%" stop-color="#EDE6DA"/>
          <stop offset="100%" stop-color="#B7AD9E"/>
        </radialGradient>
        <filter id="ballShadow" x="-30%" y="-30%" width="160%" height="160%">
          <feDropShadow dx="0" dy="5" stdDeviation="4" flood-color="#000000" flood-opacity="0.45"/>
        </filter>
        """
    ]

    ring_cx = [235.0, 640.0, 1045.0]
    ring_cy = 278.0
    rx, ry = 172.0, 74.0
    rings_svg = []

    for r_idx, ring in enumerate(TECH_RINGS):
        cx = ring_cx[r_idx]
        cy = ring_cy
        track_chars(used, "Fragment Mono", 400, ring["title"])
        tw = measure_text(ring["title"], "Fragment Mono", 400, 12.5)
        rings_svg.append(
            f'<text x="{cx - tw / 2:.1f}" y="94" font-family="\'Fragment Mono\'" font-size="12.5" '
            f'fill="{ring["color"]}">{esc(ring["title"])}</text>'
        )
        rings_svg.append(
            f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" '
            f'fill="none" stroke="{BORDER}" stroke-width="1.5" stroke-dasharray="4 6"/>'
        )
        # Back/front clip paths at cy
        defs_parts.append(
            f'<clipPath id="back{r_idx}"><rect x="{cx - 230}" y="{cy - 140}" width="460" height="140"/></clipPath>'
            f'<clipPath id="front{r_idx}"><rect x="{cx - 230}" y="{cy}" width="460" height="150"/></clipPath>'
        )

        # Build 12 items
        steps = 24
        dur = f'{ring["dur"]}s'
        n_tools = len(ring["tools"])
        items_markup = []
        for t_idx, (slug, label) in enumerate(ring["tools"]):
            ic = ICONS.get(slug, {"hex": "FF8A3D"})
            brand_col = darken_light_hex(ic["hex"])
            if ic["hex"].lower() in ("ffffff", "eeeeee", "f5f5f5"):
                brand_col = "#2A2C30"
            phase = (t_idx / n_tools) * 2 * math.pi
            # Static position
            sx = cx + rx * math.cos(phase)
            sy = cy + ry * math.sin(phase)
            s_depth = (math.sin(phase) + 1.0) / 2.0  # 0 back .. 1 front
            s_scale = 0.68 + 0.42 * s_depth
            s_op = 0.42 + 0.58 * s_depth

            if STATIC:
                anim_tags = ""
                tr_attr = f'transform="translate({sx:.1f},{sy:.1f}) scale({s_scale:.3f})"'
                op_attr = f'opacity="{s_op:.2f}"'
            else:
                vals_tr = []
                vals_sc = []
                vals_op = []
                for s in range(steps + 1):
                    ang = phase + ring["dir"] * (s / steps) * 2 * math.pi
                    px = cx + rx * math.cos(ang)
                    py = cy + ry * math.sin(ang)
                    dp = (math.sin(ang) + 1.0) / 2.0
                    sc = 0.66 + 0.44 * dp
                    op = 0.38 + 0.62 * dp
                    vals_tr.append(f"{px:.1f} {py:.1f}")
                    vals_sc.append(f"{sc:.3f}")
                    vals_op.append(f"{op:.2f}")
                tr_attr = ""
                op_attr = ""
                anim_tags = (
                    f'<animateTransform attributeName="transform" type="translate" '
                    f'values="{";".join(vals_tr)}" dur="{dur}" repeatCount="indefinite"/>'
                    f'<animateTransform attributeName="transform" type="scale" additive="sum" '
                    f'values="{";".join(vals_sc)}" dur="{dur}" repeatCount="indefinite"/>'
                    f'<animate attributeName="opacity" values="{";".join(vals_op)}" dur="{dur}" repeatCount="indefinite"/>'
                )

            ball = (
                f'<g {tr_attr} {op_attr}>'
                f'{anim_tags}'
                f'<circle r="22" fill="url(#creamBall)" filter="url(#ballShadow)"/>'
                f'<circle r="21.2" fill="none" stroke="#FFFFFF" stroke-opacity="0.55" stroke-width="1"/>'
                f'<ellipse cx="-7" cy="-9" rx="6" ry="3.2" transform="rotate(-28 -7 -9)" fill="#FFFFFF" fill-opacity="0.72"/>'
                f'{icon_svg(slug, -11, -11, 22, brand_col)}'
                f'</g>'
            )
            items_markup.append(ball)

        joined = "\n".join(items_markup)
        rings_svg.append(f'<g clip-path="url(#back{r_idx})">{joined}</g>')
        rings_svg.append(
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="28" fill="{SURFACE}" stroke="{ring["color"]}" stroke-width="1.5"/>'
            f'<text x="{cx:.1f}" y="{cy + 4:.1f}" text-anchor="middle" font-family="\'Fragment Mono\'" '
            f'font-size="11" fill="{ring["color"]}">12x</text>'
        )
        rings_svg.append(f'<g clip-path="url(#front{r_idx})">{joined}</g>')

    track_chars(used, "Fragment Mono", 400, "12x")
    body = (
        f'<text x="36" y="44" font-family="\'Fragment Mono\'" font-size="14" fill="{MUTED}">{esc(title)}</text>'
        + "\n".join(rings_svg)
    )
    return wrap_svg(W, H, "\n".join(defs_parts), "", body, used, "Tech Stack - 3D Orbit")


# ---------------------------------------------------------------------------
# Card 04a: GitHub Stats (630px half card)
# ---------------------------------------------------------------------------
def _compute_rank(data: dict[str, Any]) -> str:
    score = (
        data["commits"] * 0.4
        + data["prs"] * 4.0
        + data["issues"] * 2.0
        + data["stars"] * 5.0
        + data["repos"] * 2.5
        + data["followers"] * 3.0
    )
    if score >= 800:
        return "S"
    if score >= 450:
        return "A+"
    if score >= 220:
        return "A"
    if score >= 110:
        return "A-"
    if score >= 50:
        return "B+"
    return "B"


def render_stats_card(data: dict[str, Any]) -> str:
    W, H = 630, 360
    used: dict[tuple[str, int], set[str]] = {}
    title = "GITHUB STATS // 3D METRICS"
    track_chars(used, "Fragment Mono", 400, title)

    metrics = [
        ("Commits", data["commits"], TANGERINE),
        ("PRs", data["prs"], BUTTER),
        ("Issues", data["issues"], SAGE),
        ("Stars", data["stars"], BLUSH),
        ("Repos", data["repos"], TANGERINE),
        ("Contrib", data["contributed_to"], BUTTER),
    ]

    bars_svg = []
    base_y = 286.0
    start_x = 54.0
    step_x = 62.0
    bw = 26.0
    dx, dy = 10.0, -7.0

    for idx, (lbl, val, col) in enumerate(metrics):
        track_chars(used, "Fragment Mono", 400, lbl)
        track_chars(used, "Bricolage Grotesque", 700, str(val))
        # Log-scaled height
        h = 18.0 + (math.log10(val + 1) / 3.0) * 145.0
        h = min(168.0, max(18.0, h))
        x = start_x + idx * step_x
        top_y = base_y - h
        delay = idx * 0.14

        front = f"{x},{base_y} {x+bw},{base_y} {x+bw},{top_y} {x},{top_y}"
        side = f"{x+bw},{base_y} {x+bw+dx},{base_y+dy} {x+bw+dx},{top_y+dy} {x+bw},{top_y}"
        roof = f"{x},{top_y} {x+bw},{top_y} {x+bw+dx},{top_y+dy} {x+dx},{top_y+dy}"

        if STATIC:
            g_cls = ""
        else:
            g_cls = f' class="bar bar{idx}"'

        bars_svg.append(
            f'<g{g_cls}>'
            f'<polygon points="{front}" fill="{col}"/>'
            f'<polygon points="{side}" fill="{col}" fill-opacity="0.65"/>'
            f'<polygon points="{roof}" fill="#FFFFFF" fill-opacity="0.35"/>'
            f'<polygon points="{roof}" fill="{col}" fill-opacity="0.7"/>'
            f'<text x="{x + bw / 2 + 4:.1f}" y="{top_y - 14:.1f}" text-anchor="middle" '
            f'font-family="\'Bricolage Grotesque\'" font-weight="700" font-size="14" fill="{TEXT}">{val}</text>'
            f'</g>'
            f'<text x="{x + bw / 2:.1f}" y="{base_y + 24:.1f}" text-anchor="middle" '
            f'font-family="\'Fragment Mono\'" font-size="11.5" fill="{MUTED}">{esc(lbl)}</text>'
        )

    rank = _compute_rank(data)
    track_chars(used, "Bricolage Grotesque", 800, rank)
    track_chars(used, "Fragment Mono", 400, "RANK")

    cx_c, cy_c = 516.0, 182.0
    defs = f"""
    <linearGradient id="goldCoin" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#FFF2B2"/>
      <stop offset="45%" stop-color="{BUTTER}"/>
      <stop offset="100%" stop-color="#C88719"/>
    </linearGradient>
    """
    css = "" if STATIC else f"""
    .bar{{transform-origin:0 {base_y}px;animation:barGrow 0.9s cubic-bezier(.22,1,.36,1) both;}}
    {''.join(f'.bar{i}{{animation-delay:{i*0.1:.2f}s;}}' for i in range(6))}
    .coin{{transform-origin:{cx_c}px {cy_c}px;animation:coinFlip 6s ease-in-out infinite;}}
    @keyframes barGrow{{from{{transform:scaleY(0.05);opacity:0;}}to{{transform:scaleY(1);opacity:1;}}}}
    @keyframes coinFlip{{0%,72%{{transform:scaleX(1);}}84%{{transform:scaleX(0.08);}}96%,100%{{transform:scaleX(1);}}}}
    """

    body = f"""
    <text x="30" y="42" font-family="'Fragment Mono'" font-size="13.5" fill="{MUTED}">{esc(title)}</text>
    <line x1="36" y1="{base_y:.1f}" x2="426" y2="{base_y:.1f}" stroke="{BORDER}" stroke-width="1.5"/>
    {''.join(bars_svg)}
    <g class="coin">
      <circle cx="{cx_c:.1f}" cy="{cy_c + 5:.1f}" r="58" fill="#8E5B08"/>
      <circle cx="{cx_c:.1f}" cy="{cy_c:.1f}" r="58" fill="url(#goldCoin)" stroke="#FFF2B2" stroke-width="2"/>
      <circle cx="{cx_c:.1f}" cy="{cy_c:.1f}" r="47" fill="none" stroke="#8E5B08" stroke-opacity="0.45" stroke-width="1.5" stroke-dasharray="4 4"/>
      <text x="{cx_c:.1f}" y="{cy_c + 14:.1f}" text-anchor="middle" font-family="'Bricolage Grotesque'" font-weight="800" font-size="44" fill="#1A1407">{esc(rank)}</text>
      <text x="{cx_c:.1f}" y="{cy_c + 34:.1f}" text-anchor="middle" font-family="'Fragment Mono'" font-size="10.5" fill="#4A3205">RANK</text>
    </g>
    """
    return wrap_svg(W, H, defs, css, body, used, "GitHub Stats")


# ---------------------------------------------------------------------------
# Card 04b: Most Used Languages (630px half card)
# ---------------------------------------------------------------------------
def render_languages_card(data: dict[str, Any]) -> str:
    W, H = 630, 360
    used: dict[tuple[str, int], set[str]] = {}
    title = "MOST USED LANGUAGES // 3D DONUT"
    track_chars(used, "Fragment Mono", 400, title)

    raw_langs = data["languages"][:5]
    total = sum(x[1] for x in raw_langs) or 1
    palette = [TANGERINE, BUTTER, SAGE, BLUSH, "#A29C94"]

    cx, cy = 188.0, 185.0
    rx, ry = 122.0, 74.0
    irx, iry = 62.0, 38.0
    depth = 24.0

    slices_svg = []
    legend_svg = []
    ang0 = -math.pi / 2
    for idx, (name, sz, _orig_col) in enumerate(raw_langs):
        pct = (sz / total) * 100.0
        col = palette[idx % len(palette)]
        sweep = (sz / total) * 2 * math.pi
        ang1 = ang0 + sweep

        # Outer & inner arc points
        x0, y0 = cx + rx * math.cos(ang0), cy + ry * math.sin(ang0)
        x1, y1 = cx + rx * math.cos(ang1), cy + ry * math.sin(ang1)
        ix0, iy0 = cx + irx * math.cos(ang0), cy + iry * math.sin(ang0)
        ix1, iy1 = cx + irx * math.cos(ang1), cy + iry * math.sin(ang1)
        large = 1 if sweep > math.pi else 0

        top_path = (
            f"M {x0:.2f} {y0:.2f} A {rx} {ry} 0 {large} 1 {x1:.2f} {y1:.2f} "
            f"L {ix1:.2f} {iy1:.2f} A {irx} {iry} 0 {large} 0 {ix0:.2f} {iy0:.2f} Z"
        )
        wall_path = (
            f"M {x0:.2f} {y0:.2f} A {rx} {ry} 0 {large} 1 {x1:.2f} {y1:.2f} "
            f"L {x1:.2f} {y1 + depth:.2f} A {rx} {ry} 0 {large} 0 {x0:.2f} {y0 + depth:.2f} Z"
        )

        cls = "top-slice" if idx == 0 else f"sl{idx}"
        slices_svg.append(
            f'<g class="{cls}">'
            f'<path d="{wall_path}" fill="{col}" fill-opacity="0.58"/>'
            f'<path d="{top_path}" fill="{col}" stroke="{BG_CARD}" stroke-width="1.5"/>'
            f"</g>"
        )

        # Legend row
        ly = 104.0 + idx * 44.0
        pct_str = f"{pct:.1f}%"
        track_chars(used, "Bricolage Grotesque", 700, name)
        track_chars(used, "Fragment Mono", 400, pct_str)
        legend_svg.append(
            f'<rect x="355" y="{ly:.1f}" width="242" height="34" rx="9" fill="{SURFACE}" stroke="{BORDER}"/>'
            f'<circle cx="372" cy="{ly + 17:.1f}" r="5" fill="{col}"/>'
            f'<text x="386" y="{ly + 22:.1f}" font-family="\'Bricolage Grotesque\'" font-weight="700" font-size="14" fill="{TEXT}">{esc(name)}</text>'
            f'<text x="582" y="{ly + 21:.1f}" text-anchor="end" font-family="\'Fragment Mono\'" font-size="12.5" fill="{col}">{pct_str}</text>'
        )
        ang0 = ang1

    css = "" if STATIC else """
    .top-slice{animation:liftTop 5s ease-in-out infinite;}
    @keyframes liftTop{0%,100%{transform:translateY(0);}50%{transform:translateY(-10px);}}
    """
    body = f"""
    <text x="30" y="42" font-family="'Fragment Mono'" font-size="13.5" fill="{MUTED}">{esc(title)}</text>
    {''.join(slices_svg)}
    {''.join(legend_svg)}
    """
    return wrap_svg(W, H, "", css, body, used, "Most Used Languages")


# ---------------------------------------------------------------------------
# Card 05: Streak Card
# ---------------------------------------------------------------------------
def render_streak_card(data: dict[str, Any]) -> str:
    W, H = 1280, 240
    used: dict[tuple[str, int], set[str]] = {}
    days = data["days"]
    cur_s, cs, ce, long_s, ls, le = _compute_streaks(days)
    first_d = data["created_at"]
    last_d = days[-1]["date"] if days else dt.date.today().isoformat()

    total_str = str(data["total_contributions"])
    cur_str = str(cur_s)
    long_str = str(long_s)
    r1 = f"{first_d} - {last_d}"
    r2 = f"{cs} - {ce}" if cur_s > 0 else "No active streak today"
    r3 = f"{ls} - {le}" if long_s > 0 else "No streak recorded"

    for t in ("TOTAL CONTRIBUTIONS", "CURRENT STREAK", "LONGEST STREAK", r1, r2, r3):
        track_chars(used, "Fragment Mono", 400, t)
    for t in (total_str, cur_str, long_str):
        track_chars(used, "Bricolage Grotesque", 800, t)

    # Progress ring for current streak vs longest
    ring_r = 56.0
    circ = 2 * math.pi * ring_r
    ratio = min(1.0, cur_s / max(1, long_s))
    dash = circ * ratio

    css = "" if STATIC else """
    .flame{transform-origin:640px 76px;animation:flameFlicker 1.6s ease-in-out infinite;}
    @keyframes flameFlicker{0%,100%{transform:scale(1) rotate(-2deg);}50%{transform:scale(1.12) rotate(3deg);}}
    """
    body = f"""
    <line x1="426" y1="34" x2="426" y2="206" stroke="{BORDER}" stroke-width="1.5"/>
    <line x1="854" y1="34" x2="854" y2="206" stroke="{BORDER}" stroke-width="1.5"/>

    <!-- Total -->
    <text x="213" y="64" text-anchor="middle" font-family="'Fragment Mono'" font-size="13" fill="{MUTED}">TOTAL CONTRIBUTIONS</text>
    <text x="213" y="138" text-anchor="middle" font-family="'Bricolage Grotesque'" font-weight="800" font-size="62" fill="{TEXT}">{total_str}</text>
    <text x="213" y="182" text-anchor="middle" font-family="'Fragment Mono'" font-size="12.5" fill="{SAGE}">{esc(r1)}</text>

    <!-- Current Streak + Ring + Flame -->
    <circle cx="640" cy="122" r="{ring_r:.1f}" fill="none" stroke="{SURFACE}" stroke-width="8"/>
    <circle cx="640" cy="122" r="{ring_r:.1f}" fill="none" stroke="{TANGERINE}" stroke-width="8" stroke-linecap="round"
            stroke-dasharray="{dash:.1f} {circ:.1f}" transform="rotate(-90 640 122)"/>
    <path class="flame" d="M640 50c3 7 11 11 11 20 0 6-5 11-11 11s-11-5-11-11c0-5 3-9 5-12 0 4 2 6 4 6-1-5 0-10 2-14z" fill="{BUTTER}"/>
    <text x="640" y="140" text-anchor="middle" font-family="'Bricolage Grotesque'" font-weight="800" font-size="44" fill="{TEXT}">{cur_str}</text>
    <text x="640" y="202" text-anchor="middle" font-family="'Fragment Mono'" font-size="13" fill="{TANGERINE}">CURRENT STREAK</text>
    <text x="640" y="220" text-anchor="middle" font-family="'Fragment Mono'" font-size="11.5" fill="{MUTED}">{esc(r2)}</text>

    <!-- Longest Streak -->
    <text x="1067" y="64" text-anchor="middle" font-family="'Fragment Mono'" font-size="13" fill="{MUTED}">LONGEST STREAK</text>
    <text x="1067" y="138" text-anchor="middle" font-family="'Bricolage Grotesque'" font-weight="800" font-size="62" fill="{BUTTER}">{long_str}</text>
    <text x="1067" y="182" text-anchor="middle" font-family="'Fragment Mono'" font-size="12.5" fill="{MUTED}">{esc(r3)}</text>
    """
    return wrap_svg(W, H, "", css, body, used, "Contribution Streak")


# ---------------------------------------------------------------------------
# Card 06: Contribution Tetris (53x7 grid + gantry crane + sweep + tooltip)
# ---------------------------------------------------------------------------
def render_tetris_card(data: dict[str, Any]) -> str:
    W, H = 1280, 340
    used: dict[tuple[str, int], set[str]] = {}
    title = "CONTRIBUTION TETRIS // 53x7 YEARLY BUILD"
    track_chars(used, "Fragment Mono", 400, title)

    days = data["days"]
    # Pad/trim to 371 days (53x7)
    grid_days = days[-371:]
    cell = 17.0
    gap = 4.0
    pitch = cell + gap
    gx0, gy0 = 96.0, 112.0

    # Find busiest day
    busiest = max(grid_days, key=lambda d: d["count"]) if grid_days else {"date": "", "count": 0}
    busiest_tip = f"Peak: {busiest['count']} on {busiest['date']}"
    track_chars(used, "Fragment Mono", 400, busiest_tip)

    cells_svg = []
    mask_rects = []
    busiest_pos = (gx0, gy0)
    today_pos = (gx0, gy0)

    for idx, d in enumerate(grid_days):
        col = idx // 7
        row = idx % 7
        x = gx0 + col * pitch
        y = gy0 + row * pitch
        lvl = min(5, max(0, d["level"] + (1 if d["count"] > 10 else 0)))
        fill = HEAT[lvl]
        if d["date"] == busiest["date"]:
            busiest_pos = (x, y)
        if idx == len(grid_days) - 1:
            today_pos = (x, y)

        if STATIC:
            cls = ""
            st = ""
        else:
            delay = col * 0.14 + (6 - row) * 0.03
            cls = ' class="tcell"'
            st = f' style="animation-delay:{delay:.2f}s"'

        cells_svg.append(
            f'<rect{cls} x="{x:.1f}" y="{y:.1f}" width="{cell:.1f}" height="{cell:.1f}" rx="4" fill="{fill}"{st}/>'
        )
        mask_rects.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{cell:.1f}" height="{cell:.1f}" rx="4" fill="#FFF"/>')

    # Weekday labels
    wday_svg = []
    for row, lbl in [(1, "Mon"), (3, "Wed"), (5, "Fri")]:
        track_chars(used, "Fragment Mono", 400, lbl)
        wday_svg.append(
            f'<text x="{gx0 - 14:.1f}" y="{gy0 + row * pitch + 13:.1f}" text-anchor="end" '
            f'font-family="\'Fragment Mono\'" font-size="11.5" fill="{MUTED}">{lbl}</text>'
        )

    # Month labels (enforce min 44px spacing so adjacent months never overlap)
    month_svg = []
    seen_m = set()
    last_mx = -999.0
    for idx, d in enumerate(grid_days):
        ym = d["date"][:7]
        if ym not in seen_m and idx % 7 == 0:
            mx = gx0 + (idx // 7) * pitch
            seen_m.add(ym)
            if mx - last_mx >= 44.0:
                mname = dt.date.fromisoformat(d["date"]).strftime("%b")
                track_chars(used, "Fragment Mono", 400, mname)
                month_svg.append(
                    f'<text x="{mx:.1f}" y="{gy0 - 12:.1f}" '
                    f'font-family="\'Fragment Mono\'" font-size="11.5" fill="{MUTED}">{mname}</text>'
                )
                last_mx = mx

    # Legend Less .. More
    track_chars(used, "Fragment Mono", 400, "Less")
    track_chars(used, "Fragment Mono", 400, "More")
    leg_x = W - 260.0
    leg_y = H - 36.0
    leg_svg = [f'<text x="{leg_x - 38:.1f}" y="{leg_y + 13:.1f}" font-family="\'Fragment Mono\'" font-size="11.5" fill="{MUTED}">Less</text>']
    for i, c in enumerate(HEAT):
        leg_svg.append(f'<rect x="{leg_x + i * 22:.1f}" y="{leg_y:.1f}" width="16" height="16" rx="3.5" fill="{c}"/>')
    leg_svg.append(f'<text x="{leg_x + 138:.1f}" y="{leg_y + 13:.1f}" font-family="\'Fragment Mono\'" font-size="11.5" fill="{MUTED}">More</text>')

    # Gantry crane
    rail_y = 66.0
    crane_end_x = gx0 + 52 * pitch
    crane_svg = ""
    if not STATIC:
        crane_svg = f"""
        <g class="crane">
          <rect x="-18" y="{rail_y - 12:.1f}" width="36" height="14" rx="4" fill="{BUTTER}"/>
          <line x1="0" y1="{rail_y + 2:.1f}" x2="0" y2="{rail_y + 18:.1f}" stroke="{MUTED}" stroke-width="2"/>
          <path d="M-8 {rail_y + 18:.1f} L0 {rail_y + 14:.1f} L8 {rail_y + 18:.1f}" fill="none" stroke="{BUTTER}" stroke-width="2"/>
          <rect x="-6" y="{rail_y + 18:.1f}" width="12" height="12" rx="3" fill="{TANGERINE}"/>
        </g>
        """

    # Busiest tooltip (placed cleanly above month labels)
    tip_w = measure_text(busiest_tip, "Fragment Mono", 400, 11.5) + 20.0
    bx, _by = busiest_pos
    tip_x = min(W - tip_w - 20.0, max(20.0, bx - tip_w / 2 + cell / 2))
    tip_y = 54.0

    defs = f"""
    <mask id="gridMask"><rect width="{W}" height="{H}" fill="#000"/>{''.join(mask_rects)}</mask>
    <linearGradient id="sweepG" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#FFF" stop-opacity="0"/>
      <stop offset="50%" stop-color="#FFF" stop-opacity="0.32"/>
      <stop offset="100%" stop-color="#FFF" stop-opacity="0"/>
    </linearGradient>
    """
    css = "" if STATIC else f"""
    .tcell{{transform-box:fill-box;transform-origin:center;animation:tetrisLoop 16s cubic-bezier(.22,1,.36,1) infinite;}}
    .crane{{animation:craneRide 16s linear infinite;}}
    .sweep{{animation:gridSweep 16s ease-in-out infinite;}}
    .today-pulse{{transform-origin:{today_pos[0]+cell/2:.1f}px {today_pos[1]+cell/2:.1f}px;animation:pulseToday 2s ease-in-out infinite;}}
    @keyframes tetrisLoop{{
      0%{{opacity:0;transform:translateY(-130px);}}
      12%,76%{{opacity:1;transform:translateY(0);}}
      86%{{opacity:1;transform:scale(1.18);}}
      94%,100%{{opacity:0;transform:scale(0.1);}}
    }}
    @keyframes craneRide{{
      0%{{transform:translateX({gx0:.1f}px);opacity:1;}}
      48%{{transform:translateX({crane_end_x:.1f}px);opacity:1;}}
      52%,92%{{transform:translateX({crane_end_x:.1f}px);opacity:0.2;}}
      100%{{transform:translateX({gx0:.1f}px);opacity:1;}}
    }}
    @keyframes gridSweep{{
      0%,52%{{transform:translateX(-250px);}}
      68%,100%{{transform:translateX(1350px);}}
    }}
    @keyframes pulseToday{{0%,100%{{transform:scale(1);}}50%{{transform:scale(1.22);}}}}
    """

    body = f"""
    <text x="36" y="40" font-family="'Fragment Mono'" font-size="13.5" fill="{MUTED}">{esc(title)}</text>
    <line x1="{gx0:.1f}" y1="{rail_y:.1f}" x2="{crane_end_x + 20:.1f}" y2="{rail_y:.1f}" stroke="{BORDER}" stroke-width="2.5"/>
    {''.join(month_svg)}
    {''.join(wday_svg)}
    {''.join(cells_svg)}
    <rect class="today-pulse" x="{today_pos[0]:.1f}" y="{today_pos[1]:.1f}" width="{cell:.1f}" height="{cell:.1f}" rx="4" fill="none" stroke="{TEXT}" stroke-width="1.8"/>
    <g mask="url(#gridMask)">
      <rect class="sweep" x="0" y="{gy0:.1f}" width="180" height="{7 * pitch:.1f}" fill="url(#sweepG)"/>
    </g>
    {crane_svg}
    <rect x="{tip_x:.1f}" y="{tip_y:.1f}" width="{tip_w:.1f}" height="24" rx="6" fill="{SURFACE}" stroke="{BUTTER}" stroke-width="1.2"/>
    <text x="{tip_x + 10:.1f}" y="{tip_y + 16:.1f}" font-family="'Fragment Mono'" font-size="11.5" fill="{BUTTER}">{esc(busiest_tip)}</text>
    {''.join(leg_svg)}
    """
    return wrap_svg(W, H, defs, css, body, used, "Contribution Tetris")


# ---------------------------------------------------------------------------
# Card 07: Contribution Activity (Last 60 Days 3D Extruded Ribbon)
# ---------------------------------------------------------------------------
def render_activity_card(data: dict[str, Any]) -> str:
    W, H = 1280, 320
    used: dict[tuple[str, int], set[str]] = {}
    title = "CONTRIBUTION ACTIVITY // LAST 60 DAYS 3D RIBBON"
    track_chars(used, "Fragment Mono", 400, title)

    last60 = data["days"][-60:] if len(data["days"]) >= 60 else data["days"]
    n = max(2, len(last60))
    max_c = max((d["count"] for d in last60), default=1) or 1

    x0, x1 = 76.0, 1204.0
    base_y = 252.0
    max_h = 155.0
    dx, dy = 26.0, -24.0

    # Floor grid
    floor_lines = []
    for i in range(0, 61, 10):
        fx = x0 + (i / 60.0) * (x1 - x0 - dx)
        floor_lines.append(f'<line x1="{fx:.1f}" y1="{base_y:.1f}" x2="{fx + dx:.1f}" y2="{base_y + dy:.1f}" stroke="{BORDER}" stroke-width="1"/>')

    pts = []
    peak_idx = 0
    for i, d in enumerate(last60):
        px = x0 + (i / (n - 1)) * (x1 - x0 - dx)
        h = (d["count"] / max_c) * max_h
        py = base_y - h
        pts.append((px, py, d["count"], d["date"]))
        if d["count"] >= last60[peak_idx]["count"]:
            peak_idx = i

    # Roof quads & front face
    roof_quads = []
    front_pts = [f"{x0:.1f},{base_y:.1f}"]
    ridge_path_parts = []
    for i, (px, py, cnt, _) in enumerate(pts):
        front_pts.append(f"{px:.1f},{py:.1f}")
        ridge_path_parts.append(("M" if i == 0 else "L") + f" {px + dx * 0.5:.1f} {py + dy * 0.5:.1f}")
        if i < len(pts) - 1:
            nx, ny, ncnt, _ = pts[i + 1]
            avg_ratio = ((cnt + ncnt) / 2.0) / max_c
            col = TANGERINE if avg_ratio >= 0.45 else BUTTER
            q = f"{px:.1f},{py:.1f} {nx:.1f},{ny:.1f} {nx+dx:.1f},{ny+dy:.1f} {px+dx:.1f},{py+dy:.1f}"
            roof_quads.append(f'<polygon points="{q}" fill="{col}" fill-opacity="{0.75 + 0.25*avg_ratio:.2f}" stroke="{BG_CARD}" stroke-width="0.6"/>')
    front_pts.append(f"{pts[-1][0]:.1f},{base_y:.1f}")
    ridge_d = " ".join(ridge_path_parts)

    pk_x, pk_y, pk_c, pk_dt = pts[peak_idx]
    peak_lbl = f"Peak: {pk_c} ({pk_dt})"
    track_chars(used, "Fragment Mono", 400, peak_lbl)
    pw = measure_text(peak_lbl, "Fragment Mono", 400, 12) + 18.0

    rider = (
        f'<circle r="5.5" fill="{TEXT}" stroke="{TANGERINE}" stroke-width="2.5">'
        f'<animateMotion dur="7s" repeatCount="indefinite" path="{ridge_d}"/>'
        f"</circle>"
        if not STATIC
        else f'<circle cx="{pk_x + dx*0.5:.1f}" cy="{pk_y + dy*0.5:.1f}" r="5.5" fill="{TEXT}" stroke="{TANGERINE}" stroke-width="2.5"/>'
    )

    defs = f"""
    <linearGradient id="ribbonFront" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="{TANGERINE}" stop-opacity="0.85"/>
      <stop offset="100%" stop-color="{BG_CARD}" stop-opacity="0.95"/>
    </linearGradient>
    """
    css = "" if STATIC else f"""
    .ribbon{{transform-origin:0 {base_y}px;animation:riseRibbon 1.2s cubic-bezier(.22,1,.36,1) both;}}
    @keyframes riseRibbon{{from{{transform:scaleY(0.05);opacity:0;}}to{{transform:scaleY(1);opacity:1;}}}}
    """

    body = f"""
    <text x="36" y="40" font-family="'Fragment Mono'" font-size="13.5" fill="{MUTED}">{esc(title)}</text>
    {''.join(floor_lines)}
    <line x1="{x0:.1f}" y1="{base_y:.1f}" x2="{x1 - dx:.1f}" y2="{base_y:.1f}" stroke="{BORDER}" stroke-width="1.5"/>
    <g class="ribbon">
      <polygon points="{' '.join(front_pts)}" fill="url(#ribbonFront)"/>
      {''.join(roof_quads)}
      {rider}
    </g>
    <rect x="{min(W - pw - 30, max(30, pk_x - pw/2)):.1f}" y="{max(48, pk_y + dy - 34):.1f}" width="{pw:.1f}" height="24" rx="6" fill="{SURFACE}" stroke="{TANGERINE}"/>
    <text x="{min(W - pw - 30, max(30, pk_x - pw/2)) + 9:.1f}" y="{max(48, pk_y + dy - 34) + 16:.1f}" font-family="'Fragment Mono'" font-size="12" fill="{TEXT}">{esc(peak_lbl)}</text>
    """
    return wrap_svg(W, H, defs, css, body, used, "Contribution Activity 60 Days")


# ---------------------------------------------------------------------------
# Card 08: Trophy Cabinet (7 auto-ranked 3D metal trophies)
# ---------------------------------------------------------------------------
def render_trophies_card(data: dict[str, Any]) -> str:
    W, H = 1280, 310
    used: dict[tuple[str, int], set[str]] = {}
    title = "TROPHY CABINET // AUTO-RANKED MILESTONES"
    track_chars(used, "Fragment Mono", 400, title)

    specs = [
        ("Commits", data["commits"], [50, 200, 500]),
        ("Stars", data["stars"], [1, 10, 50]),
        ("PRs", data["prs"], [1, 10, 30]),
        ("Repos", data["repos"], [5, 12, 25]),
        ("Followers", data["followers"], [1, 10, 50]),
        ("Issues", data["issues"], [1, 10, 30]),
        ("Years", data["years"], [1, 2, 4]),
    ]

    defs = f"""
    <linearGradient id="goldCyl" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#9A6B12"/><stop offset="35%" stop-color="{BUTTER}"/>
      <stop offset="55%" stop-color="#FFF4C2"/><stop offset="100%" stop-color="#9A6B12"/>
    </linearGradient>
    <linearGradient id="silverCyl" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#6B7078"/><stop offset="35%" stop-color="#D7DCE2"/>
      <stop offset="55%" stop-color="#FFFFFF"/><stop offset="100%" stop-color="#6B7078"/>
    </linearGradient>
    <linearGradient id="bronzeCyl" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#6E3B1E"/><stop offset="35%" stop-color="#D98A54"/>
      <stop offset="55%" stop-color="#FFD0AD"/><stop offset="100%" stop-color="#6E3B1E"/>
    </linearGradient>
    <linearGradient id="spot" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#FFF" stop-opacity="0.12"/>
      <stop offset="100%" stop-color="#FFF" stop-opacity="0"/>
    </linearGradient>
    """

    items_svg = []
    for idx, (lbl, val, (t_b, t_s, t_g)) in enumerate(specs):
        if val >= t_g:
            metal, rank, next_t = "goldCyl", "S", t_g
        elif val >= t_s:
            metal, rank, next_t = "silverCyl", "A", t_g
        elif val >= t_b:
            metal, rank, next_t = "bronzeCyl", "B", t_s
        else:
            metal, rank, next_t = "bronzeCyl", "C", t_b

        cx = 122.0 + idx * 172.0
        cy = 152.0
        pct = min(1.0, val / max(1, next_t))
        val_txt = f"{val}"
        track_chars(used, "Bricolage Grotesque", 800, rank)
        track_chars(used, "Bricolage Grotesque", 700, lbl)
        track_chars(used, "Fragment Mono", 400, val_txt)

        float_cls = "" if STATIC else f' class="tr-float" style="animation-delay:{idx*0.25:.2f}s"'
        items_svg.append(
            f'<polygon points="{cx-28:.1f},54 {cx+28:.1f},54 {cx+54:.1f},230 {cx-54:.1f},230" fill="url(#spot)"/>'
            f'<g{float_cls}>'
            f'<path d="M{cx-26:.1f} {cy-36:.1f} L{cx+26:.1f} {cy-36:.1f} L{cx+18:.1f} {cy+4:.1f} '
            f'Q{cx:.1f} {cy+16:.1f} {cx-18:.1f} {cy+4:.1f} Z" fill="url(#{metal})"/>'
            f'<rect x="{cx-6:.1f}" y="{cy+10:.1f}" width="12" height="16" fill="url(#{metal})"/>'
            f'<rect x="{cx-20:.1f}" y="{cy+26:.1f}" width="40" height="8" rx="3" fill="url(#{metal})"/>'
            f'<text x="{cx:.1f}" y="{cy-8:.1f}" text-anchor="middle" font-family="\'Bricolage Grotesque\'" '
            f'font-weight="800" font-size="22" fill="#181510">{rank}</text>'
            f'</g>'
            # 3D pedestal
            f'<ellipse cx="{cx:.1f}" cy="224" rx="44" ry="11" fill="{SURFACE}" stroke="{BORDER}"/>'
            f'<text x="{cx:.1f}" y="252" text-anchor="middle" font-family="\'Bricolage Grotesque\'" font-weight="700" font-size="14" fill="{TEXT}">{esc(lbl)}</text>'
            f'<text x="{cx:.1f}" y="270" text-anchor="middle" font-family="\'Fragment Mono\'" font-size="11.5" fill="{MUTED}">{val_txt}</text>'
            f'<rect x="{cx-42:.1f}" y="280" width="84" height="5" rx="2.5" fill="{SURFACE}"/>'
            f'<rect x="{cx-42:.1f}" y="280" width="{84*pct:.1f}" height="5" rx="2.5" fill="{TANGERINE}"/>'
        )

    css = "" if STATIC else """
    .tr-float{animation:trFloat 3.4s ease-in-out infinite;}
    @keyframes trFloat{0%,100%{transform:translateY(0);}50%{transform:translateY(-7px);}}
    """
    body = f'<text x="36" y="40" font-family="\'Fragment Mono\'" font-size="13.5" fill="{MUTED}">{esc(title)}</text>' + "".join(items_svg)
    return wrap_svg(W, H, defs, css, body, used, "Trophy Cabinet")


# ---------------------------------------------------------------------------
# Card 09: GitHub Achievements (Hexagon Badges)
# ---------------------------------------------------------------------------
def render_achievements_card(data: dict[str, Any]) -> str:
    W, H = 1280, 260
    used: dict[tuple[str, int], set[str]] = {}
    title = "GITHUB ACHIEVEMENTS // HEX BADGES"
    track_chars(used, "Fragment Mono", 400, title)

    unlocked = {a["name"].lower(): a for a in data.get("achievements", [])}
    catalog = [
        ("Pull Shark", "M0 -14 L12 8 L-12 8 Z", TANGERINE),
        ("Quickdraw", "M-4 -14 L8 -2 L0 -2 L6 14 L-10 0 L-2 0 Z", BUTTER),
        ("Starstruck", "M0 -14 L4 -4 L14 -4 L6 3 L9 13 L0 7 L-9 13 L-6 3 L-14 -4 L-4 -4 Z", SAGE),
        ("YOLO", "M-10 -8 Q0 -18 10 -8 Q16 4 0 14 Q-16 4 -10 -8 Z", BLUSH),
        ("Galaxy Brain", "M-9 -10 A10 10 0 1 1 9 10 A10 10 0 1 1 -9 -10 Z", BUTTER),
        ("Pair Extraordinaire", "M-12 6 A6 6 0 1 1 -2 -4 M2 4 A6 6 0 1 1 12 -6", TANGERINE),
    ]

    badges_svg = []
    for idx, (name, glyph, col) in enumerate(catalog):
        info = unlocked.get(name.lower())
        is_on = info is not None
        tier = info["tier"] if info else 0
        cx = 136.0 + idx * 202.0
        cy = 134.0
        r = 52.0
        pts = " ".join(
            f"{cx + r * math.cos(math.radians(60 * k - 30)):.1f},{cy + r * math.sin(math.radians(60 * k - 30)):.1f}"
            for k in range(6)
        )
        op = "1.0" if is_on else "0.65"
        status_txt = f"x{tier}" if tier > 1 else ("Unlocked" if is_on else "Locked")
        track_chars(used, "Bricolage Grotesque", 700, name)
        track_chars(used, "Fragment Mono", 400, status_txt)

        cls = "" if STATIC else f' class="hex-b" style="animation-delay:{idx*0.4:.1f}s"'
        badges_svg.append(
            f'<g opacity="{op}">'
            f'<g{cls}>'
            f'<polygon points="{pts}" fill="{SURFACE}" stroke="{col if is_on else BORDER}" stroke-width="2.5"/>'
            f'<g transform="translate({cx:.1f},{cy:.1f}) scale(1.4)"><path d="{glyph}" fill="{col}"/></g>'
            f'</g>'
            f'<rect x="{cx - 32:.1f}" y="{cy + 38:.1f}" width="64" height="20" rx="10" fill="{col if is_on else SURFACE}" stroke="{BORDER}"/>'
            f'<text x="{cx:.1f}" y="{cy + 52:.1f}" text-anchor="middle" font-family="\'Fragment Mono\'" font-size="11" '
            f'fill="{BG_CARD if is_on else MUTED}">{esc(status_txt)}</text>'
            f'<text x="{cx:.1f}" y="{cy + 82:.1f}" text-anchor="middle" font-family="\'Bricolage Grotesque\'" font-weight="700" font-size="13.5" fill="{TEXT}">{esc(name)}</text>'
            f"</g>"
        )

    css = "" if STATIC else """
    .hex-b{transform-box:fill-box;transform-origin:center;animation:hexFlip 8s ease-in-out infinite;}
    @keyframes hexFlip{0%,82%{transform:scaleX(1);}90%{transform:scaleX(0.1);}98%,100%{transform:scaleX(1);}}
    """
    body = f'<text x="36" y="40" font-family="\'Fragment Mono\'" font-size="13.5" fill="{MUTED}">{esc(title)}</text>' + "".join(badges_svg)
    return wrap_svg(W, H, "", css, body, used, "GitHub Achievements")


# ---------------------------------------------------------------------------
# Card 10: Competitive Programming (4 solid-colour cards)
# ---------------------------------------------------------------------------
def render_cp_card() -> str:
    W, H = 1280, 220
    used: dict[tuple[str, int], set[str]] = {}
    cards_svg = []
    cw = 302.0
    gap = 24.0

    for idx, cp in enumerate(PROFILE["cp"]):
        x = idx * (cw + gap)
        col = cp["color"]
        cnt_str = str(cp["count"]) if cp["count"] > 0 else "—"
        sub = f"{cp['label']} · @{cp['handle']}"
        track_chars(used, "Bricolage Grotesque", 800, cp["name"])
        track_chars(used, "Bricolage Grotesque", 800, cnt_str)
        track_chars(used, "Fragment Mono", 400, sub)

        pct = min(1.0, cp["count"] / max(1, cp["target"]))
        cls = "" if STATIC else f' class="cp-card" style="animation-delay:{idx*0.25:.2f}s"'
        cards_svg.append(
            f'<g{cls}>'
            f'<rect x="{x:.1f}" y="12" width="{cw:.1f}" height="196" rx="18" fill="{col}"/>'
            f'{icon_svg(cp["slug"], x + cw - 102, 22, 88, "#0F1012", 0.13)}'
            f'<text x="{x + 24:.1f}" y="48" font-family="\'Bricolage Grotesque\'" font-weight="800" font-size="22" fill="#0F1012">{esc(cp["name"])}</text>'
            f'<text x="{x + 24:.1f}" y="114" font-family="\'Bricolage Grotesque\'" font-weight="800" font-size="52" fill="#0F1012">{esc(cnt_str)}</text>'
            f'<text x="{x + 24:.1f}" y="148" font-family="\'Fragment Mono\'" font-size="12" fill="#2A2620">{esc(sub)}</text>'
            f'<rect x="{x + 24:.1f}" y="168" width="{cw - 48:.1f}" height="8" rx="4" fill="#0F1012" fill-opacity="0.18"/>'
            f'<rect x="{x + 24:.1f}" y="168" width="{(cw - 48) * max(0.06, pct):.1f}" height="8" rx="4" fill="#0F1012"/>'
            f"</g>"
        )

    css = "" if STATIC else """
    .cp-card{animation:cpFloat 4s ease-in-out infinite;}
    @keyframes cpFloat{0%,100%{transform:translateY(0);}50%{transform:translateY(-6px);}}
    """
    return wrap_svg(W, H, "", css, "".join(cards_svg), used, "Competitive Programming", card_border=False)


# ---------------------------------------------------------------------------
# Card 11: 4 Pinned-Repo Style Project Cards
# ---------------------------------------------------------------------------
def _wrap_two_lines(text: str, max_w: float, family: str, weight: int, size: float) -> list[str]:
    words = text.split()
    lines: list[str] = []
    cur = ""
    for w in words:
        cand = f"{cur} {w}".strip()
        if measure_text(cand, family, weight, size) <= max_w:
            cur = cand
        else:
            if cur:
                lines.append(cur)
            cur = w
            if len(lines) == 2:
                break
    if cur and len(lines) < 2:
        lines.append(cur)
    return lines[:2]


def render_projects_card(data: dict[str, Any]) -> str:
    W, H = 1280, 390
    used: dict[tuple[str, int], set[str]] = {}
    cards_svg = []
    cw, ch = 626.0, 182.0
    gap_x, gap_y = 28.0, 26.0

    projects = data.get("projects") or PROFILE["projects"]
    for idx, proj in enumerate(projects[:4]):
        col_i = idx % 2
        row_i = idx // 2
        x = col_i * (cw + gap_x)
        y = row_i * (ch + gap_y)
        bg = proj["color"]

        track_chars(used, "Bricolage Grotesque", 800, proj["name"])
        track_chars(used, "Fragment Mono", 400, "Public")
        track_chars(used, "Fragment Mono", 400, proj["lang"])
        lines = _wrap_two_lines(proj["desc"], cw - 48, "Bricolage Grotesque", 500, 14.5)
        for ln in lines:
            track_chars(used, "Bricolage Grotesque", 500, ln)

        nw = measure_text(proj["name"], "Bricolage Grotesque", 800, 20)
        chip_x = min(x + cw - 86, x + 24 + nw + 12)

        tech_chips = []
        tx = x + 24 + measure_text(proj["lang"], "Fragment Mono", 400, 12) + 34
        for slug in proj["tech"][:4]:
            tech_chips.append(
                f'<circle cx="{tx + 13:.1f}" cy="{y + 144:.1f}" r="13" fill="#0F1012" fill-opacity="0.14"/>'
                f'{icon_svg(slug, tx + 5, y + 136, 16, "#0F1012")}'
            )
            tx += 32

        cards_svg.append(
            f'<a href="{esc(proj["url"])}" target="_blank">'
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{cw:.1f}" height="{ch:.1f}" rx="18" fill="{bg}"/>'
            f'<text x="{x + 24:.1f}" y="{y + 42:.1f}" font-family="\'Bricolage Grotesque\'" font-weight="800" font-size="20" fill="#0F1012">{esc(proj["name"])}</text>'
            f'<rect x="{chip_x:.1f}" y="{y + 23:.1f}" width="58" height="22" rx="11" fill="#0F1012" fill-opacity="0.14"/>'
            f'<text x="{chip_x + 29:.1f}" y="{y + 38:.1f}" text-anchor="middle" font-family="\'Fragment Mono\'" font-size="11" fill="#0F1012">Public</text>'
            f'<text x="{x + 24:.1f}" y="{y + 76:.1f}" font-family="\'Bricolage Grotesque\'" font-weight="500" font-size="14.5" fill="#1E1B18">{esc(lines[0] if lines else "")}</text>'
            f'<text x="{x + 24:.1f}" y="{y + 98:.1f}" font-family="\'Bricolage Grotesque\'" font-weight="500" font-size="14.5" fill="#1E1B18">{esc(lines[1] if len(lines) > 1 else "")}</text>'
            f'<rect x="{x + 24:.1f}" y="{y + 130:.1f}" width="{measure_text(proj["lang"], "Fragment Mono", 400, 12) + 22:.1f}" height="28" rx="14" fill="#0F1012"/>'
            f'<text x="{x + 35:.1f}" y="{y + 148:.1f}" font-family="\'Fragment Mono\'" font-size="12" fill="{bg}">{esc(proj["lang"])}</text>'
            f'{"".join(tech_chips)}'
            f"</a>"
        )

    return wrap_svg(W, H, "", "", "".join(cards_svg), used, "Featured Projects", card_border=False)


# ---------------------------------------------------------------------------
# Card 12: 7 Link Buttons + Monospace Footer
# ---------------------------------------------------------------------------
def render_link_button(label: str, slug: str, accent: str) -> str:
    W, H = 172, 54
    used: dict[tuple[str, int], set[str]] = {}
    track_chars(used, "Bricolage Grotesque", 700, label)
    css = "" if STATIC else f"""
    .glow-line{{animation:glowPulse 2.8s ease-in-out infinite;}}
    @keyframes glowPulse{{0%,100%{{opacity:0.45;}}50%{{opacity:1;}}}}
    """
    body = f"""
    {icon_svg(slug, 16, 17, 20, accent)}
    <text x="46" y="32" font-family="'Bricolage Grotesque'" font-weight="700" font-size="14" fill="{TEXT}">{esc(label)}</text>
    <rect class="glow-line" x="16" y="45" width="140" height="3" rx="1.5" fill="{accent}"/>
    """
    return wrap_svg(W, H, "", css, body, used, label)


def render_footer() -> str:
    W, H = 1280, 84
    used: dict[tuple[str, int], set[str]] = {}
    msg = "Thanks for stopping by — let's build something that scales."
    track_chars(used, "Fragment Mono", 400, msg)
    tw = measure_text(msg, "Fragment Mono", 400, 17)
    x0 = (W - tw) / 2.0
    defs = f'<clipPath id="typeClip"><rect class="type-mask" x="{x0:.1f}" y="20" width="{tw + 14:.1f}" height="44"/></clipPath>'
    css = "" if STATIC else f"""
    .type-mask{{animation:typeOut 7s steps(56,end) infinite;}}
    .f-cur{{animation:blink 0.9s steps(2,start) infinite;}}
    @keyframes typeOut{{0%{{width:0;}}65%,92%{{width:{tw + 14:.1f}px;}}100%{{width:0;}}}}
    @keyframes blink{{0%,49%{{opacity:1;}}50%,100%{{opacity:0;}}}}
    """
    body = f"""
    <g clip-path="url(#typeClip)">
      <text x="{x0:.1f}" y="48" font-family="'Fragment Mono'" font-size="17" fill="{TEXT}">{esc(msg)}</text>
    </g>
    <rect class="f-cur" x="{x0 + tw + 6:.1f}" y="32" width="10" height="20" rx="2" fill="{TANGERINE}"/>
    """
    return wrap_svg(W, H, defs, css, body, used, "Footer")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main() -> None:
    CARDS_DIR.mkdir(parents=True, exist_ok=True)
    username = PROFILE["username"]
    data = fetch_github_data(username)
    print(f"[info] Data source: {data['source']} | User: {data['username']} | Contribs: {data['total_contributions']}")
    avatar_uri, tiles = fetch_avatar_image(data["avatar_url"])

    outputs: dict[str, str] = {
        "01-header.svg": render_header(data, avatar_uri, tiles),
        "02-about.svg": render_about(avatar_uri),
        "03-tech-stack.svg": render_tech_stack(),
        "04a-stats.svg": render_stats_card(data),
        "04b-languages.svg": render_languages_card(data),
        "05-streak.svg": render_streak_card(data),
        "06-tetris.svg": render_tetris_card(data),
        "07-activity.svg": render_activity_card(data),
        "08-trophies.svg": render_trophies_card(data),
        "09-achievements.svg": render_achievements_card(data),
        "10-cp.svg": render_cp_card(),
        "11-projects.svg": render_projects_card(data),
        "12-link-github.svg": render_link_button("GitHub", "github", TEXT),
        "12-link-linkedin.svg": render_link_button("LinkedIn", "linkedin", TANGERINE),
        "12-link-email.svg": render_link_button("Email", "gmail", BLUSH),
        "12-link-leetcode.svg": render_link_button("LeetCode", "leetcode", BUTTER),
        "12-link-codechef.svg": render_link_button("CodeChef", "codechef", TANGERINE),
        "12-link-gfg.svg": render_link_button("GFG", "geeksforgeeks", SAGE),
        "12-link-hackerrank.svg": render_link_button("HackerRank", "hackerrank", SAGE),
        "13-footer.svg": render_footer(),
    }

    for fname, content in outputs.items():
        (CARDS_DIR / fname).write_text(content, encoding="utf-8")
    print(f"[done] Wrote {len(outputs)} SVG cards to {CARDS_DIR}")


if __name__ == "__main__":
    main()
