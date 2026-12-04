#!/usr/bin/env python3
"""
Animated GitHub Profile README SVG Card Generator.
Generates all animated SVG cards into profile/cards/ with zero JavaScript,
subsetted embedded WOFF fonts via fontTools, hmtx-measured layouts,
prefers-reduced-motion support, and STATIC=1 mode.
"""

from __future__ import annotations

import base64
import datetime as dt
import html
import io
import json
import math
import os
import random
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from fontTools import subset as ft_subset
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw

# ---------------------------------------------------------------------------
# Paths & Environment
# ---------------------------------------------------------------------------
ROOT_DIR = Path(__file__).resolve().parent.parent
PROFILE_DIR = Path(__file__).resolve().parent
CARDS_DIR = PROFILE_DIR / "cards"
ICONS_PATH = PROFILE_DIR / "icons.json"
CACHE_DIR = PROFILE_DIR / ".cache"

STATIC_MODE = os.environ.get("STATIC", "0") == "1"
GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN", "").strip()

# ---------------------------------------------------------------------------
# User Profile Configuration (Clearly Labelled Sample Data Fallback)
# Replace these values with your own details or set GITHUB_USERNAME env var.
# ---------------------------------------------------------------------------
PROFILE: dict[str, Any] = {
    "username": os.environ.get("GITHUB_USERNAME") or os.environ.get("GITHUB_REPOSITORY_OWNER") or "sample-dev",
    "name": "Your Name",
    "roles": [
        "Full-Stack Engineer",
        "Distributed Systems",
        "Open Source Builder",
        "UI/UX & Graphics",
    ],
    "location": "Your City, Country",
    "college": "Your University (2022–2026)",
    "learning": "Rust, WebGPU & Distributed Consensus",
    "status": "shipping",
    "about_chat": [
        ("Hey! Who are you and what do you build?", "I'm a software engineer focused on fast web apps, backend systems & developer tools."),
        ("What's your current stack?", "TypeScript, Python, Go, React, PostgreSQL & Docker — always picking the right tool."),
        ("What are you studying / working on?", "B.S. in Computer Science (2022–2026), exploring systems programming & compilers."),
        ("Favorite way to spend a weekend?", "Shipping open-source tools, solving algorithmic puzzles, and refining UI micro-interactions."),
    ],
    "tech_rings": {
        "Languages & Core": [
            "python", "typescript", "javascript", "go", "rust", "cplusplus",
            "java", "postgresql", "html5", "css3", "gnubash", "graphql",
        ],
        "Frameworks & Web": [
            "react", "nextdotjs", "nodedotjs", "fastapi", "django", "tailwindcss",
            "express", "springboot", "svelte", "vuedotjs", "redux", "prisma",
        ],
        "Cloud, DevOps & Tools": [
            "docker", "kubernetes", "amazonaws", "git", "github", "githubactions",
            "linux", "redis", "mongodb", "terraform", "nginx", "visualstudiocode",
        ],
    },
    "competitive": [
        {"key": "leetcode", "name": "LeetCode", "count": 420, "target": 600, "unit": "solved", "sub": "Top 8% · Knight", "url": "https://leetcode.com/"},
        {"key": "codechef", "name": "CodeChef", "count": 1840, "target": 2200, "unit": "rating", "sub": "4★ Division 2", "url": "https://www.codechef.com/"},
        {"key": "geeksforgeeks", "name": "GeeksforGeeks", "count": 310, "target": 500, "unit": "problems", "sub": "Institute Top 15", "url": "https://www.geeksforgeeks.org/"},
        {"key": "hackerrank", "name": "HackerRank", "count": 6, "target": 6, "unit": "gold badges", "sub": "5★ Problem Solving", "url": "https://www.hackerrank.com/"},
    ],
    "projects": [
        {
            "name": "pulse-query",
            "description": "Zero-dependency distributed SQL query planner with adaptive cost-based join reordering.",
            "language": "Rust",
            "lang_color": "#FF8A3D",
            "tech": ["rust", "postgresql", "docker"],
            "stars": 128,
            "url": "https://github.com/sample-dev/pulse-query",
            "bg": "#FF8A3D",
        },
        {
            "name": "sketch-flow",
            "description": "Real-time collaborative canvas & diagramming engine powered by CRDTs and WebSockets.",
            "language": "TypeScript",
            "lang_color": "#3178C6",
            "tech": ["typescript", "react", "nodedotjs"],
            "stars": 94,
            "url": "https://github.com/sample-dev/sketch-flow",
            "bg": "#FF9EB1",
        },
        {
            "name": "kube-lens",
            "description": "Terminal and web observability dashboard for Kubernetes pods, logs, and resource spikes.",
            "language": "Go",
            "lang_color": "#00ADD8",
            "tech": ["go", "kubernetes", "tailwindcss"],
            "stars": 76,
            "url": "https://github.com/sample-dev/kube-lens",
            "bg": "#8FD694",
        },
        {
            "name": "neural-cache",
            "description": "Semantic embedding cache proxy for LLM APIs cutting latency and token spend by 45%.",
            "language": "Python",
            "lang_color": "#3776AB",
            "tech": ["python", "fastapi", "redis"],
            "stars": 112,
            "url": "https://github.com/sample-dev/neural-cache",
            "bg": "#FFD45C",
        },
    ],
    "links": [
        {"key": "github", "label": "GitHub", "url": "https://github.com/sample-dev", "accent": "#FF8A3D"},
        {"key": "linkedin", "label": "LinkedIn", "url": "https://linkedin.com/in/sample-dev", "accent": "#FFD45C"},
        {"key": "gmail", "label": "Email", "url": "mailto:hello@example.com", "accent": "#FF9EB1"},
        {"key": "leetcode", "label": "LeetCode", "url": "https://leetcode.com/", "accent": "#FF8A3D"},
        {"key": "codechef", "label": "CodeChef", "url": "https://www.codechef.com/", "accent": "#8FD694"},
        {"key": "geeksforgeeks", "label": "GFG", "url": "https://www.geeksforgeeks.org/", "accent": "#8FD694"},
        {"key": "hackerrank", "label": "HackerRank", "url": "https://www.hackerrank.com/", "accent": "#FFD45C"},
    ],
}

# ---------------------------------------------------------------------------
# Design Tokens
# ---------------------------------------------------------------------------
BG = "#0F1012"
SURFACE = "#17191D"
BORDER = "#26292E"
TEXT = "#F3EEE6"
MUTED = "#A29C94"
TANGERINE = "#FF8A3D"
BUTTER = "#FFD45C"
SAGE = "#8FD694"
BLUSH = "#FF9EB1"
HEAT = ["#1C1E22", "#2E4429", "#4C7A38", "#8FD694", "#FFD45C", "#FF8A3D"]

# ---------------------------------------------------------------------------
# XML / Colour Utilities
# ---------------------------------------------------------------------------
def esc(s: Any) -> str:
    return html.escape(str(s), quote=True)


def hex_to_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def rgb_to_hex(r: int, g: int, b: int) -> str:
    return f"#{max(0, min(255, r)):02X}{max(0, min(255, g)):02X}{max(0, min(255, b)):02X}"


def darken_if_light(hex_color: str, threshold: float = 0.68) -> str:
    """Darken very light brand colors so they stay crisp on cream 3D balls."""
    r, g, b = hex_to_rgb(hex_color)
    lum = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0
    if lum > threshold:
        factor = 0.58
        return rgb_to_hex(int(r * factor), int(g * factor), int(b * factor))
    return f"#{hex_color.lstrip('#')}"


def mix_color(c1: str, c2: str, t: float) -> str:
    r1, g1, b1 = hex_to_rgb(c1)
    r2, g2, b2 = hex_to_rgb(c2)
    return rgb_to_hex(
        int(r1 + (r2 - r1) * t),
        int(g1 + (g2 - g1) * t),
        int(b1 + (b2 - b1) * t),
    )


def fmt_num(n: int) -> str:
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M"
    if n >= 10_000:
        return f"{n / 1_000:.1f}k"
    return f"{n:,}"


# ---------------------------------------------------------------------------
# Font Loading, Subsetting (fontTools) & hmtx Text Width Measurement
# ---------------------------------------------------------------------------
class FontManager:
    FONT_URLS = {
        ("Bricolage Grotesque", 500): "https://cdn.jsdelivr.net/npm/@fontsource/bricolage-grotesque@5.1.0/files/bricolage-grotesque-latin-500-normal.woff2",
        ("Bricolage Grotesque", 700): "https://cdn.jsdelivr.net/npm/@fontsource/bricolage-grotesque@5.1.0/files/bricolage-grotesque-latin-700-normal.woff2",
        ("Bricolage Grotesque", 800): "https://cdn.jsdelivr.net/npm/@fontsource/bricolage-grotesque@5.1.0/files/bricolage-grotesque-latin-800-normal.woff2",
        ("Fragment Mono", 400): "https://cdn.jsdelivr.net/npm/@fontsource/fragment-mono@5.1.0/files/fragment-mono-latin-400-normal.woff2",
    }

    LOCAL_NODE_PATHS = {
        ("Bricolage Grotesque", 500): ROOT_DIR / "node_modules/@fontsource/bricolage-grotesque/files/bricolage-grotesque-latin-500-normal.woff",
        ("Bricolage Grotesque", 700): ROOT_DIR / "node_modules/@fontsource/bricolage-grotesque/files/bricolage-grotesque-latin-700-normal.woff",
        ("Bricolage Grotesque", 800): ROOT_DIR / "node_modules/@fontsource/bricolage-grotesque/files/bricolage-grotesque-latin-800-normal.woff",
        ("Fragment Mono", 400): ROOT_DIR / "node_modules/@fontsource/fragment-mono/files/fragment-mono-latin-400-normal.woff",
    }

    SYSTEM_FALLBACKS = {
        ("Bricolage Grotesque", 500): "/usr/share/fonts/opentype/inter/Inter-Medium.otf",
        ("Bricolage Grotesque", 700): "/usr/share/fonts/opentype/inter/Inter-Bold.otf",
        ("Bricolage Grotesque", 800): "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf",
        ("Fragment Mono", 400): "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    }

    def __init__(self) -> None:
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        self.fonts: dict[tuple[str, int], Path] = {}
        self.ttfonts: dict[tuple[str, int], TTFont] = {}
        for key in self.FONT_URLS:
            self.fonts[key] = self._resolve_font(key)
            self.ttfonts[key] = TTFont(str(self.fonts[key]))

    def _resolve_font(self, key: tuple[str, int]) -> Path:
        local = self.LOCAL_NODE_PATHS[key]
        if local.exists():
            return local
        woff2 = local.with_suffix(".woff2")
        if woff2.exists():
            return woff2
        family, weight = key
        slug = f"{family.lower().replace(' ', '-')}-{weight}.woff2"
        cached = CACHE_DIR / slug
        if cached.exists() and cached.stat().st_size > 1000:
            return cached
        # Try downloading from jsDelivr if online
        try:
            req = urllib.request.Request(self.FONT_URLS[key], headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=8) as resp:
                data = resp.read()
                cached.write_bytes(data)
                return cached
        except Exception:
            pass
        fallback = Path(self.SYSTEM_FALLBACKS[key])
        if fallback.exists():
            return fallback
        raise FileNotFoundError(f"No font found for {key}")

    def measure_width(self, text: str, family: str, weight: int, size_px: float) -> float:
        tt = self.ttfonts[(family, weight)]
        cmap = tt.getBestCmap() or {}
        hmtx = tt["hmtx"]
        upm = tt["head"].unitsPerEm
        total_units = 0
        default_adv = int(upm * 0.55)
        for ch in text:
            gid = cmap.get(ord(ch))
            if gid and gid in hmtx.metrics:
                total_units += hmtx.metrics[gid][0]
            else:
                total_units += default_adv
        return (total_units / upm) * size_px

    def subset_woff_b64(self, family: str, weight: int, chars: str) -> str:
        font_path = self.fonts[(family, weight)]
        uniq = "".join(sorted(set(chars + " ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789.,:-/")))
        options = ft_subset.Options()
        options.flavor = "woff"
        options.desubroutinize = True
        options.layout_features = ["kern", "liga"]
        font = ft_subset.load_font(str(font_path), options)
        subsetter = ft_subset.Subsetter(options)
        subsetter.populate(text=uniq)
        subsetter.subset(font)
        buf = io.BytesIO()
        font.save(buf)
        return base64.b64encode(buf.getvalue()).decode("ascii")

    def font_face_css(self, used_texts: dict[tuple[str, int], list[str]]) -> str:
        rules = []
        for (family, weight), texts in used_texts.items():
            chars = "".join(texts)
            if not chars:
                continue
            b64 = self.subset_woff_b64(family, weight, chars)
            rules.append(
                f"@font-face {{\n"
                f"  font-family: '{family}';\n"
                f"  font-style: normal;\n"
                f"  font-weight: {weight};\n"
                f"  src: url('data:font/woff;base64,{b64}') format('woff');\n"
                f"}}"
            )
        return "\n".join(rules)


# ---------------------------------------------------------------------------
# GitHub GraphQL, Achievements Scraper & Avatar Sampler
# ---------------------------------------------------------------------------
def build_sample_data(username: str) -> dict[str, Any]:
    today = dt.date.today()
    start = today - dt.timedelta(days=364)
    # Align to Sunday
    start -= dt.timedelta(days=(start.weekday() + 1) % 7)
    rng = random.Random(42)
    weeks: list[list[dict[str, Any]]] = []
    cur = start
    total_contribs = 0
    for w in range(53):
        days = []
        for d in range(7):
            if cur > today:
                break
            # Realistic wave + bursts
            base = 0.35 + 0.35 * math.sin(w * 0.25) + (0.2 if 1 <= d <= 5 else -0.15)
            count = 0
            if rng.random() < max(0.18, min(0.92, base)):
                count = rng.choices([1, 2, 3, 5, 8, 12, 17], weights=[25, 22, 18, 14, 10, 7, 4])[0]
            if w == 38 and d == 3:
                count = 23  # Busiest day
            total_contribs += count
            days.append({"date": cur.isoformat(), "count": count})
            cur += dt.timedelta(days=1)
        if days:
            weeks.append(days)

    return {
        "is_sample": True,
        "username": username,
        "followers": 142,
        "stars": 410,
        "repos": 38,
        "commits": 1248,
        "prs": 164,
        "issues": 87,
        "contributed_to": 14,
        "account_years": 4,
        "total_contributions": total_contribs,
        "weeks": weeks,
        "languages": [
            {"name": "TypeScript", "color": "#FF8A3D", "pct": 34.2, "bytes": 480000},
            {"name": "Python", "color": "#FFD45C", "pct": 26.8, "bytes": 376000},
            {"name": "Go", "color": "#8FD694", "pct": 18.5, "bytes": 260000},
            {"name": "Rust", "color": "#FF9EB1", "pct": 12.1, "bytes": 170000},
            {"name": "Other", "color": "#A29C94", "pct": 8.4, "bytes": 118000},
        ],
        "achievements": [
            {"slug": "pull-shark", "name": "Pull Shark", "tier": "x3"},
            {"slug": "galaxy-brain", "name": "Galaxy Brain", "tier": "x2"},
            {"slug": "starstruck", "name": "Starstruck", "tier": "x2"},
            {"slug": "quickdraw", "name": "Quickdraw", "tier": ""},
            {"slug": "yolo", "name": "YOLO", "tier": ""},
            {"slug": "pair-extraordinaire", "name": "Pair Extraordinaire", "tier": "x2"},
        ],
    }


def fetch_github_data(username: str) -> dict[str, Any]:
    data = build_sample_data(username)
    if not GITHUB_TOKEN or username == "sample-dev":
        return data

    query = """
    query($login: String!) {
      user(login: $login) {
        createdAt
        followers { totalCount }
        repositories(first: 100, ownerAffiliations: OWNER, isFork: false) {
          totalCount
          nodes {
            stargazerCount
            languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
              edges { size node { name color } }
            }
          }
        }
        repositoriesContributedTo(contributionTypes: [COMMIT, PULL_REQUEST, ISSUE]) { totalCount }
        contributionsCollection {
          totalCommitContributions
          totalPullRequestContributions
          totalIssueContributions
          restrictedContributionsCount
          contributionCalendar {
            totalContributions
            weeks {
              contributionDays { date contributionCount }
            }
          }
        }
      }
    }
    """
    try:
        payload = json.dumps({"query": query, "variables": {"login": username}}).encode("utf-8")
        req = urllib.request.Request(
            "https://api.github.com/graphql",
            data=payload,
            headers={
                "Authorization": f"Bearer {GITHUB_TOKEN}",
                "Content-Type": "application/json",
                "User-Agent": "profile-cards-renderer",
            },
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            res = json.loads(resp.read().decode("utf-8"))
        user = (res.get("data") or {}).get("user")
        if not user:
            return data

        created = dt.date.fromisoformat(user["createdAt"][:10])
        years = max(1, (dt.date.today() - created).days // 365)
        repos_nodes = user["repositories"]["nodes"]
        stars = sum(r["stargazerCount"] for r in repos_nodes)
        lang_bytes: dict[str, int] = {}
        for r in repos_nodes:
            for edge in r["languages"]["edges"]:
                lname = edge["node"]["name"]
                lang_bytes[lname] = lang_bytes.get(lname, 0) + edge["size"]
        total_bytes = sum(lang_bytes.values()) or 1
        top_langs = sorted(lang_bytes.items(), key=lambda x: x[1], reverse=True)
        palette = [TANGERINE, BUTTER, SAGE, BLUSH, MUTED]
        langs_out = []
        other_bytes = 0
        for idx, (lname, b) in enumerate(top_langs):
            if idx < 4:
                langs_out.append({
                    "name": lname,
                    "color": palette[idx],
                    "pct": round((b / total_bytes) * 100, 1),
                    "bytes": b,
                })
            else:
                other_bytes += b
        if other_bytes > 0:
            langs_out.append({
                "name": "Other",
                "color": palette[4],
                "pct": round((other_bytes / total_bytes) * 100, 1),
                "bytes": other_bytes,
            })

        cc = user["contributionsCollection"]
        cal = cc["contributionCalendar"]
        weeks_out = [
            [{"date": d["date"], "count": d["contributionCount"]} for d in w["contributionDays"]]
            for w in cal["weeks"]
        ]

        data.update({
            "is_sample": False,
            "followers": user["followers"]["totalCount"],
            "stars": stars,
            "repos": user["repositories"]["totalCount"],
            "commits": cc["totalCommitContributions"] + cc["restrictedContributionsCount"],
            "prs": cc["totalPullRequestContributions"],
            "issues": cc["totalIssueContributions"],
            "contributed_to": user["repositoriesContributedTo"]["totalCount"],
            "account_years": years,
            "total_contributions": cal["totalContributions"],
            "weeks": weeks_out,
            "languages": langs_out or data["languages"],
        })
    except Exception:
        return data

    # Scrape achievements from github.com/USERNAME?tab=achievements
    try:
        req = urllib.request.Request(
            f"https://github.com/{username}?tab=achievements",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            page = resp.read().decode("utf-8", errors="ignore")
        matches = re.findall(r'alt="Achievement:\s*([^"]+)"', page)
        if matches:
            counts: dict[str, int] = {}
            for m in matches:
                name = m.strip()
                counts[name] = counts.get(name, 0) + 1
            tiers = re.findall(r'achievement-tier-label[^>]*>\s*(x\d+)\s*<', page)
            scraped = []
            for idx, (name, _) in enumerate(counts.items()):
                slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
                tier = tiers[idx] if idx < len(tiers) else ""
                scraped.append({"slug": slug, "name": name, "tier": tier})
            data["achievements"] = scraped[:6]
    except Exception:
        pass

    return data


def load_avatar_and_tiles(username: str, grid_n: int = 24) -> tuple[str, list[dict[str, Any]]]:
    """Fetch avatar from avatars.githubusercontent.com or synthesize a crisp geometric sample avatar."""
    img: Image.Image | None = None
    if username != "sample-dev":
        try:
            url = f"https://avatars.githubusercontent.com/{username}?s=256"
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=8) as resp:
                img = Image.open(io.BytesIO(resp.read())).convert("RGB")
        except Exception:
            img = None

    if img is None:
        # Crisp sample geometric portrait-monogram avatar
        img = Image.new("RGB", (256, 256), (22, 24, 29))
        draw = ImageDraw.Draw(img)
        draw.ellipse([16, 16, 240, 240], fill=(32, 35, 42))
        draw.pieslice([36, 36, 220, 220], 200, 340, fill=(255, 138, 61))
        draw.pieslice([48, 48, 208, 208], 20, 160, fill=(143, 214, 148))
        draw.ellipse([88, 70, 168, 150], fill=(255, 212, 92))
        draw.pieslice([62, 142, 194, 248], 195, 345, fill=(243, 238, 230))

    img_256 = img.resize((256, 256), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    img_256.save(buf, format="PNG")
    avatar_b64 = base64.b64encode(buf.getvalue()).decode("ascii")

    small = img.resize((grid_n, grid_n), Image.Resampling.BILINEAR)
    px = small.load()
    tiles: list[dict[str, Any]] = []
    rng = random.Random(101)
    half = grid_n / 2.0
    for gy in range(grid_n):
        for gx in range(grid_n):
            dist = math.hypot(gx + 0.5 - half, gy + 0.5 - half)
            if dist <= half - 0.15:
                r, g, b = px[gx, gy]
                tiles.append({
                    "gx": gx,
                    "gy": gy,
                    "color": rgb_to_hex(r, g, b),
                    "dx": round(rng.uniform(-130, 130), 1),
                    "dy": round(rng.uniform(-130, 130), 1),
                    "rot": round(rng.uniform(-180, 180), 1),
                })
    return avatar_b64, tiles


def compute_streaks(weeks: list[list[dict[str, Any]]]) -> dict[str, Any]:
    days = [d for w in weeks for d in w]
    if not days:
        return {"total": 0, "current": 0, "longest": 0, "cur_range": "", "long_range": "", "total_range": ""}

    total = sum(d["count"] for d in days)
    total_range = f"{days[0]['date']} → {days[-1]['date']}"

    longest = 0
    long_start = long_end = days[0]["date"]
    cur = 0
    c_start = days[0]["date"]
    for d in days:
        if d["count"] > 0:
            if cur == 0:
                c_start = d["date"]
            cur += 1
            if cur > longest:
                longest = cur
                long_start = c_start
                long_end = d["date"]
        else:
            cur = 0

    # Current streak (allow today to be 0 if yesterday > 0)
    cur_streak = 0
    cur_end = days[-1]["date"]
    cur_start = days[-1]["date"]
    idx = len(days) - 1
    if days[idx]["count"] == 0 and idx > 0 and days[idx - 1]["count"] > 0:
        idx -= 1
        cur_end = days[idx]["date"]
    while idx >= 0 and days[idx]["count"] > 0:
        cur_streak += 1
        cur_start = days[idx]["date"]
        idx -= 1

    return {
        "total": total,
        "current": cur_streak,
        "longest": longest,
        "total_range": total_range,
        "cur_range": f"{cur_start} → {cur_end}" if cur_streak else "No active streak",
        "long_range": f"{long_start} → {long_end}" if longest else "—",
    }


def heat_color(count: int, max_count: int) -> str:
    if count <= 0:
        return HEAT[0]
    ratio = count / max(1, max_count)
    if ratio < 0.2:
        return HEAT[1]
    if ratio < 0.4:
        return HEAT[2]
    if ratio < 0.65:
        return HEAT[3]
    if ratio < 0.85:
        return HEAT[4]
    return HEAT[5]


# ---------------------------------------------------------------------------
# SVG Wrapper Builder
# ---------------------------------------------------------------------------
def build_svg(
    width: int,
    height: int,
    css: str,
    defs: str,
    body: str,
    fonts: FontManager,
    used_texts: dict[tuple[str, int], list[str]],
    title: str = "Profile Card",
) -> str:
    font_css = fonts.font_face_css(used_texts)
    reduced_motion = (
        "@media (prefers-reduced-motion: reduce) {\n"
        "  *, *::before, *::after {\n"
        "    animation-duration: 0.001ms !important;\n"
        "    animation-iteration-count: 1 !important;\n"
        "    transition-duration: 0.001ms !important;\n"
        "  }\n"
        "}\n"
    )
    static_css = ""
    if STATIC_MODE:
        static_css = (
            "*, *::before, *::after {\n"
            "  animation: none !important;\n"
            "  transition: none !important;\n"
            "}\n"
        )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
        f'width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="{esc(title)}">\n'
        f'<title>{esc(title)}</title>\n'
        f'<defs>\n{defs}\n</defs>\n'
        f'<style>\n{font_css}\n{reduced_motion}\n{static_css}\n{css}\n</style>\n'
        f'{body}\n'
        f'</svg>\n'
    )


def card_frame(width: int, height: int, radius: int = 18) -> str:
    return (
        f'<rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" '
        f'rx="{radius}" ry="{radius}" fill="{BG}" stroke="{BORDER}" stroke-width="1"/>'
    )


# ---------------------------------------------------------------------------
# Card 1: Header (1280 x 420)
# ---------------------------------------------------------------------------
def render_header(
    fonts: FontManager,
    icons: dict[str, Any],
    data: dict[str, Any],
    avatar_b64: str,
    tiles: list[dict[str, Any]],
) -> str:
    W, H = 1280, 420
    used: dict[tuple[str, int], list[str]] = {
        ("Bricolage Grotesque", 500): [],
        ("Bricolage Grotesque", 700): [],
        ("Bricolage Grotesque", 800): [],
        ("Fragment Mono", 400): [],
    }

    cx, cy = 230, 210
    # 52 weekly radial bars
    weeks = data["weeks"][-52:]
    week_totals = [sum(d["count"] for d in w) for w in weeks]
    max_wk = max(week_totals) if week_totals else 1
    bars_svg = []
    for i, wt in enumerate(week_totals):
        ang = (i / max(1, len(week_totals))) * 2 * math.pi - math.pi / 2
        r_in = 124
        r_out = 128 + (wt / max(1, max_wk)) * 34
        x1 = cx + r_in * math.cos(ang)
        y1 = cy + r_in * math.sin(ang)
        x2 = cx + r_out * math.cos(ang)
        y2 = cy + r_out * math.sin(ang)
        col = heat_color(wt, max_wk)
        bars_svg.append(
            f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
            f'stroke="{col}" stroke-width="4.2" stroke-linecap="round" opacity="0.9"/>'
        )

    # 8 orbiting tech logos on dashed circle
    orbit_keys = ["python", "typescript", "react", "go", "rust", "docker", "kubernetes", "postgresql"]
    orbit_items = []
    for idx, k in enumerate(orbit_keys):
        ic = icons.get(k, icons["github"])
        ang = (idx / len(orbit_keys)) * 2 * math.pi
        ox = cx + 174 * math.cos(ang)
        oy = cy + 174 * math.sin(ang)
        col = f"#{ic['hex']}"
        if col.upper() in ("#000000", "#181717", "#092E20", "#2D3748"):
            col = TEXT
        orbit_items.append(
            f'<g transform="translate({ox:.1f},{oy:.1f})">'
            f'<circle r="15" fill="{SURFACE}" stroke="{BORDER}" stroke-width="1.2"/>'
            f'<g transform="translate(-8,-8) scale(0.667)"><path d="{ic["path"]}" fill="{col}"/></g>'
            f'</g>'
        )

    # Avatar 450 tiles (24x24 grid mapped to 192x192 box at cx-96, cy-96)
    tile_size = 192.0 / 24.0
    x0, y0 = cx - 96.0, cy - 96.0
    tiles_svg = []
    for idx, t in enumerate(tiles):
        tx = x0 + t["gx"] * tile_size
        ty = y0 + t["gy"] * tile_size
        delay = round((idx % 19) * 0.035, 3)
        tiles_svg.append(
            f'<rect class="av-tile" x="{tx:.1f}" y="{ty:.1f}" width="{tile_size + 0.4:.1f}" height="{tile_size + 0.4:.1f}" '
            f'fill="{t["color"]}" style="--dx:{t["dx"]}px;--dy:{t["dy"]}px;--r:{t["rot"]}deg;animation-delay:{delay}s"/>'
        )

    # Status bubble
    status_txt = PROFILE["status"]
    used[("Fragment Mono", 400)].append(status_txt)
    st_w = fonts.measure_width(status_txt, "Fragment Mono", 400, 12) + 34

    # Right column texts
    prompt_line = "~/github $ whoami"
    name = PROFILE["name"]
    roles = PROFILE["roles"]
    loc_line = PROFILE["location"]
    col_line = PROFILE["college"]
    lrn_line = f"Learning: {PROFILE['learning']}"
    used[("Fragment Mono", 400)].extend([prompt_line, loc_line, col_line, lrn_line] + roles)
    used[("Bricolage Grotesque", 800)].append(name)

    stats = [
        ("Followers", fmt_num(data["followers"]), TANGERINE),
        ("Stars", fmt_num(data["stars"]), BUTTER),
        ("Repos", fmt_num(data["repos"]), SAGE),
        ("Yearly Contribs", fmt_num(data["total_contributions"]), BLUSH),
    ]
    for lbl, val, _ in stats:
        used[("Fragment Mono", 400)].append(lbl)
        used[("Bricolage Grotesque", 700)].append(val)

    sample_badge = ""
    if data["is_sample"]:
        sb_txt = "SAMPLE DATA"
        used[("Fragment Mono", 400)].append(sb_txt)
        sample_badge = (
            f'<rect x="1156" y="20" width="102" height="24" rx="12" fill="{SURFACE}" stroke="{TANGERINE}" stroke-width="1"/>'
            f'<text x="1207" y="36" text-anchor="middle" font-family="\'Fragment Mono\', monospace" font-size="10.5" fill="{TANGERINE}">{sb_txt}</text>'
        )

    # Typewriter role layers (4 roles cycling over 12s)
    role_svg = []
    for i, r in enumerate(roles[:4]):
        rw = fonts.measure_width(r, "Fragment Mono", 400, 20)
        role_svg.append(
            f'<g class="role-item role-{i}">'
            f'<text x="470" y="182" font-family="\'Fragment Mono\', monospace" font-size="20" fill="{TANGERINE}">{esc(r)}</text>'
            f'<rect class="cursor-blink" x="{474 + rw:.1f}" y="164" width="11" height="22" rx="2" fill="{TANGERINE}"/>'
            f'</g>'
        )

    # Stat pills
    stat_pills = []
    sx = 470
    for lbl, val, col in stats:
        pw = max(145, fonts.measure_width(lbl, "Fragment Mono", 400, 11.5) + 32)
        stat_pills.append(
            f'<g transform="translate({sx},318)">'
            f'<rect width="{pw:.0f}" height="64" rx="12" fill="{SURFACE}" stroke="{BORDER}" stroke-width="1"/>'
            f'<circle cx="16" cy="20" r="4" fill="{col}"/>'
            f'<text x="28" y="24" font-family="\'Fragment Mono\', monospace" font-size="11.5" fill="{MUTED}">{esc(lbl)}</text>'
            f'<text x="16" y="50" font-family="\'Bricolage Grotesque\', sans-serif" font-weight="700" font-size="22" fill="{TEXT}">{esc(val)}</text>'
            f'</g>'
        )
        sx += int(pw) + 14

    defs = f"""
  <linearGradient id="ringGrad" x1="0%" y1="0%" x2="100%" y2="100%">
    <stop offset="0%" stop-color="{TANGERINE}"/>
    <stop offset="50%" stop-color="{BUTTER}"/>
    <stop offset="100%" stop-color="{SAGE}"/>
  </linearGradient>
  <linearGradient id="scanGrad" x1="0%" y1="0%" x2="100%" y2="0%">
    <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0"/>
    <stop offset="50%" stop-color="#FFFFFF" stop-opacity="0.35"/>
    <stop offset="100%" stop-color="#FFFFFF" stop-opacity="0"/>
  </linearGradient>
  <clipPath id="avClip"><circle cx="{cx}" cy="{cy}" r="96"/></clipPath>
"""

    css = """
  .ring-spin { transform-origin: 230px 210px; animation: spin 10s linear infinite; }
  .orbit-spin { transform-origin: 230px 210px; animation: spin 28s linear infinite reverse; }
  @keyframes spin { to { transform: rotate(360deg); } }

  .av-tile {
    transform-box: fill-box;
    transform-origin: center;
    animation: tileAssemble 14s cubic-bezier(0.22, 1, 0.36, 1) infinite;
  }
  @keyframes tileAssemble {
    0%, 8%   { transform: translate(var(--dx), var(--dy)) rotate(var(--r)) scale(0.2); opacity: 0; }
    22%, 78% { transform: translate(0, 0) rotate(0deg) scale(1); opacity: 1; }
    90%, 100%{ transform: translate(var(--dx), var(--dy)) rotate(var(--r)) scale(0.2); opacity: 0; }
  }
  .av-photo { animation: photoFade 14s ease-in-out infinite; }
  @keyframes photoFade {
    0%, 24% { opacity: 0; }
    32%, 74%{ opacity: 1; }
    82%, 100%{ opacity: 0; }
  }
  .scan-sweep { animation: scanMove 14s ease-in-out infinite; }
  @keyframes scanMove {
    0%, 34% { transform: translateX(-220px); opacity: 0; }
    36%     { opacity: 1; }
    48%     { transform: translateX(220px); opacity: 0; }
    100%    { transform: translateX(220px); opacity: 0; }
  }

  .role-item { opacity: 0; animation: roleCycle 12s steps(1, end) infinite; }
  .role-0 { animation-delay: 0s; }
  .role-1 { animation-delay: 3s; }
  .role-2 { animation-delay: 6s; }
  .role-3 { animation-delay: 9s; }
  @keyframes roleCycle {
    0%, 24.9% { opacity: 1; }
    25%, 100% { opacity: 0; }
  }
  .cursor-blink { animation: blink 0.8s steps(1, end) infinite; }
  @keyframes blink { 0%, 49% { opacity: 1; } 50%, 100% { opacity: 0; } }
"""
    if STATIC_MODE:
        css += "\n  .av-photo { opacity: 1 !important; }\n  .av-tile { opacity: 0 !important; }\n  .role-0 { opacity: 1 !important; }\n"

    body = f"""
  {card_frame(W, H)}
  {sample_badge}
  <!-- Left Avatar Assembly &amp; Radial Halo -->
  <g>
    <circle cx="{cx}" cy="{cy}" r="174" fill="none" stroke="{BORDER}" stroke-width="1.2" stroke-dasharray="5 6"/>
    <g class="orbit-spin">{"".join(orbit_items)}</g>
    {"".join(bars_svg)}
    <circle class="ring-spin" cx="{cx}" cy="{cy}" r="108" fill="none" stroke="url(#ringGrad)" stroke-width="4" stroke-dasharray="180 35 90 35"/>
    <circle cx="{cx}" cy="{cy}" r="98" fill="{SURFACE}"/>
    <g clip-path="url(#avClip)">
      {"".join(tiles_svg)}
      <image class="av-photo" href="data:image/png;base64,{avatar_b64}" x="{cx - 96}" y="{cy - 96}" width="192" height="192"/>
      <rect class="scan-sweep" x="{cx - 30}" y="{cy - 96}" width="60" height="192" fill="url(#scanGrad)"/>
    </g>
    <g transform="translate({cx + 38},{cy + 78})">
      <rect width="{st_w:.0f}" height="28" rx="14" fill="{SURFACE}" stroke="{BORDER}" stroke-width="1.2"/>
      <circle cx="14" cy="14" r="4.5" fill="{SAGE}"/>
      <text x="25" y="18" font-family="'Fragment Mono', monospace" font-size="12" fill="{TEXT}">{esc(status_txt)}</text>
    </g>
  </g>

  <!-- Right Identity &amp; Metrics -->
  <g>
    <text x="470" y="64" font-family="'Fragment Mono', monospace" font-size="14" fill="{SAGE}">{esc(prompt_line)}</text>
    <text x="470" y="138" font-family="'Bricolage Grotesque', sans-serif" font-weight="800" font-size="70" fill="{TEXT}" letter-spacing="-1.5">{esc(name)}</text>
    {"".join(role_svg)}

    <!-- Location icon + line -->
    <g transform="translate(470, 208)">
      <path d="M8 1C4.96 1 2.5 3.46 2.5 6.5C2.5 10.63 8 15.5 8 15.5C8 15.5 13.5 10.63 13.5 6.5C13.5 3.46 11.04 1 8 1ZM8 8.5C6.9 8.5 6 7.6 6 6.5C6 5.4 6.9 4.5 8 4.5C9.1 4.5 10 5.4 10 6.5C10 7.6 9.1 8.5 8 8.5Z" fill="{BLUSH}"/>
      <text x="24" y="13" font-family="'Fragment Mono', monospace" font-size="13.5" fill="{MUTED}">{esc(loc_line)}</text>
    </g>
    <!-- College icon + line -->
    <g transform="translate(470, 238)">
      <path d="M8 2L1 5.5L8 9L15 5.5L8 2ZM3 8V12.2C3 13.5 5.2 14.5 8 14.5C10.8 14.5 13 13.5 13 12.2V8L8 10.5L3 8Z" fill="{BUTTER}"/>
      <text x="24" y="13" font-family="'Fragment Mono', monospace" font-size="13.5" fill="{MUTED}">{esc(col_line)}</text>
    </g>
    <!-- Learning icon + line -->
    <g transform="translate(470, 268)">
      <path d="M8.5 1.5L3.5 9H8L7.5 14.5L12.5 7H8L8.5 1.5Z" fill="{SAGE}"/>
      <text x="24" y="13" font-family="'Fragment Mono', monospace" font-size="13.5" fill="{MUTED}">{esc(lrn_line)}</text>
    </g>

    {"".join(stat_pills)}
  </g>
"""
    return build_svg(W, H, css, defs, body, fonts, used, f"{name} — GitHub Profile Header")


# ---------------------------------------------------------------------------
# Card 2: About as a Chat App (1280 x 560)
# ---------------------------------------------------------------------------
def render_about_chat(fonts: FontManager, avatar_b64: str) -> str:
    W, H = 1280, 560
    used: dict[tuple[str, int], list[str]] = {
        ("Bricolage Grotesque", 500): [],
        ("Bricolage Grotesque", 700): [],
        ("Fragment Mono", 400): [],
    }
    name = PROFILE["name"]
    sub = "online · usually replies in a commit"
    used[("Bricolage Grotesque", 700)].append(name)
    used[("Fragment Mono", 400)].append(sub)

    bubbles_svg = []
    css_delays = []
    y = 92
    idx = 0
    for q_txt, a_txt in PROFILE["about_chat"][:4]:
        for side, msg in [("left", q_txt), ("right", a_txt)]:
            used[("Bricolage Grotesque", 500)].append(msg)
            tw = fonts.measure_width(msg, "Bricolage Grotesque", 500, 14.5)
            bw = min(780, max(160, tw + 36))
            bh = 44
            bx = 36 if side == "left" else W - 36 - bw
            bg = "#1C1E22" if side == "left" else TANGERINE
            fg = TEXT if side == "left" else "#0F1012"
            ty_x = 48 if side == "left" else W - 96

            t_start = idx * 2.2
            t_msg = t_start + 0.9
            p_typ_in = (t_start / 22.0) * 100
            p_typ_out = (t_msg / 22.0) * 100
            p_msg_in = (t_msg / 22.0) * 100

            css_delays.append(
                f"@keyframes typ_{idx} {{ 0%, {p_typ_in:.1f}% {{ opacity: 0; }} {p_typ_in + 0.8:.1f}%, {p_typ_out - 0.3:.1f}% {{ opacity: 1; }} {p_typ_out:.1f}%, 100% {{ opacity: 0; }} }}\n"
                f"@keyframes msg_{idx} {{ 0%, {p_msg_in:.1f}% {{ opacity: 0; transform: translateY(8px); }} {p_msg_in + 2.2:.1f}%, 92% {{ opacity: 1; transform: translateY(0); }} 96%, 100% {{ opacity: 0; }} }}\n"
                f".typ-{idx} {{ animation: typ_{idx} 22s linear infinite; opacity: 0; }}\n"
                f".msg-{idx} {{ animation: msg_{idx} 22s ease-out infinite; opacity: 0; }}"
            )

            bubbles_svg.append(
                f'<g class="typ-{idx}" transform="translate({ty_x},{y + 8})">'
                f'<rect width="58" height="28" rx="14" fill="#1C1E22" stroke="{BORDER}"/>'
                f'<circle class="dot1" cx="17" cy="14" r="3.2" fill="{MUTED}"/>'
                f'<circle class="dot2" cx="29" cy="14" r="3.2" fill="{MUTED}"/>'
                f'<circle class="dot3" cx="41" cy="14" r="3.2" fill="{MUTED}"/>'
                f'</g>'
                f'<g class="msg-{idx}" transform="translate({bx:.1f},{y})">'
                f'<rect width="{bw:.1f}" height="{bh}" rx="16" fill="{bg}"/>'
                f'<text x="18" y="27" font-family="\'Bricolage Grotesque\', sans-serif" font-weight="500" font-size="14.5" fill="{fg}">{esc(msg)}</text>'
                f'</g>'
            )
            y += 55
            idx += 1

    defs = '<clipPath id="miniAv"><circle cx="44" cy="36" r="18"/></clipPath>'
    css = (
        ".dot1 { animation: bounce 1.1s infinite 0s; }\n"
        ".dot2 { animation: bounce 1.1s infinite 0.18s; }\n"
        ".dot3 { animation: bounce 1.1s infinite 0.36s; }\n"
        "@keyframes bounce { 0%, 80%, 100% { transform: translateY(0); } 40% { transform: translateY(-4px); } }\n"
        + "\n".join(css_delays)
    )
    if STATIC_MODE:
        css += "\n" + "\n".join(f".msg-{i} {{ opacity: 1 !important; }} .typ-{i} {{ opacity: 0 !important; }}" for i in range(8))

    body = f"""
  {card_frame(W, H)}
  <rect x="1" y="1" width="{W - 2}" height="70" rx="17" fill="{SURFACE}"/>
  <line x1="0" y1="71" x2="{W}" y2="71" stroke="{BORDER}" stroke-width="1"/>
  <g clip-path="url(#miniAv)">
    <image href="data:image/png;base64,{avatar_b64}" x="26" y="18" width="36" height="36"/>
  </g>
  <circle cx="57" cy="49" r="5.5" fill="{SAGE}" stroke="{SURFACE}" stroke-width="2"/>
  <text x="74" y="34" font-family="'Bricolage Grotesque', sans-serif" font-weight="700" font-size="16" fill="{TEXT}">{esc(name)}</text>
  <text x="74" y="53" font-family="'Fragment Mono', monospace" font-size="12" fill="{SAGE}">{esc(sub)}</text>
  {"".join(bubbles_svg)}
"""
    return build_svg(W, H, css, defs, body, fonts, used, "About Me — Chat")


# ---------------------------------------------------------------------------
# Card 3: Tech Stack — 36 Tools on 3 Tilted 3D Rings (1280 x 500)
# ---------------------------------------------------------------------------
def render_tech_stack(fonts: FontManager, icons: dict[str, Any]) -> str:
    W, H = 1280, 500
    used: dict[tuple[str, int], list[str]] = {
        ("Bricolage Grotesque", 700): ["TECH STACK"],
        ("Fragment Mono", 400): ["36 TOOLS · 3D ORBIT"],
    }

    ring_specs = [
        ("LANGUAGES & CORE", PROFILE["tech_rings"]["Languages & Core"], 220, 290, TANGERINE, 1),
        ("FRAMEWORKS & WEB", PROFILE["tech_rings"]["Frameworks & Web"], 640, 290, BUTTER, -1),
        ("CLOUD, DEVOPS & TOOLS", PROFILE["tech_rings"]["Cloud, DevOps & Tools"], 1060, 290, SAGE, 1),
    ]

    rx, ry = 162, 54
    back_layers = []
    front_layers = []
    guides = []

    for r_idx, (r_title, keys, rcx, rcy, accent, direction) in enumerate(ring_specs):
        used[("Fragment Mono", 400)].append(r_title)
        guides.append(
            f'<text x="{rcx}" y="110" text-anchor="middle" font-family="\'Fragment Mono\', monospace" font-size="12.5" fill="{accent}" letter-spacing="1.2">{esc(r_title)}</text>'
            f'<ellipse cx="{rcx}" cy="{rcy}" rx="{rx}" ry="{ry}" fill="none" stroke="{BORDER}" stroke-width="1.4" stroke-dasharray="4 5"/>'
        )
        n = len(keys)
        dur = 18.0
        for i, key in enumerate(keys):
            ic = icons.get(key, icons["github"])
            brand_col = darken_if_light(ic["hex"])
            steps = 24
            tx_vals, ty_vals, sc_vals, op_vals = [], [], [], []
            for s in range(steps + 1):
                frac = s / steps
                ang = (i / n) * 2 * math.pi + direction * frac * 2 * math.pi
                px = rcx + rx * math.cos(ang)
                py = rcy + ry * math.sin(ang)
                depth = (math.sin(ang) + 1.0) / 2.0  # 0 = back, 1 = front
                sc = 0.66 + 0.44 * depth
                op = 0.35 + 0.65 * depth
                tx_vals.append(f"{px:.1f},{py:.1f}")
                ty_vals.append(f"{sc:.2f}")
                op_vals.append(f"{op:.2f}")

            init_ang = (i / n) * 2 * math.pi
            ix = rcx + rx * math.cos(init_ang)
            iy = rcy + ry * math.sin(init_ang)
            idepth = (math.sin(init_ang) + 1.0) / 2.0
            isc = 0.66 + 0.44 * idepth
            iop = 0.35 + 0.65 * idepth

            anim_xml = ""
            if not STATIC_MODE:
                anim_xml = (
                    f'<animateTransform attributeName="transform" type="translate" values="{";".join(tx_vals)}" dur="{dur}s" repeatCount="indefinite" additive="replace"/>'
                    f'<animateTransform attributeName="transform" type="scale" values="{";".join(ty_vals)}" dur="{dur}s" repeatCount="indefinite" additive="sum"/>'
                    f'<animate attributeName="opacity" values="{";".join(op_vals)}" dur="{dur}s" repeatCount="indefinite"/>'
                )

            ball = (
                f'<g transform="translate({ix:.1f},{iy:.1f}) scale({isc:.2f})" opacity="{iop:.2f}">'
                f'{anim_xml}'
                f'<ellipse cx="0" cy="22" rx="14" ry="4" fill="#000000" opacity="0.4"/>'
                f'<circle r="19" fill="url(#creamBall)" stroke="#D9D0C3" stroke-width="0.8"/>'
                f'<ellipse cx="-6" cy="-7" rx="6" ry="3.5" fill="#FFFFFF" opacity="0.65" transform="rotate(-30 -6 -7)"/>'
                f'<g transform="translate(-10,-10) scale(0.833)"><path d="{ic["path"]}" fill="{brand_col}"/></g>'
                f'</g>'
            )
            # Split static initial or clip back/front halves for 3D occlusion
            back_layers.append(f'<g clip-path="url(#backClip_{r_idx})">{ball}</g>')
            front_layers.append(f'<g clip-path="url(#frontClip_{r_idx})">{ball}</g>')

    clips = []
    for r_idx, (_, _, rcx, rcy, _, _) in enumerate(ring_specs):
        clips.append(
            f'<clipPath id="backClip_{r_idx}"><rect x="{rcx - 210}" y="120" width="420" height="{rcy - 120}"/></clipPath>'
            f'<clipPath id="frontClip_{r_idx}"><rect x="{rcx - 210}" y="{rcy}" width="420" height="220"/></clipPath>'
        )

    defs = f"""
  <radialGradient id="creamBall" cx="35%" cy="30%" r="70%">
    <stop offset="0%" stop-color="#FFFFFF"/>
    <stop offset="55%" stop-color="#EDE6DA"/>
    <stop offset="100%" stop-color="#B7AD9E"/>
  </radialGradient>
  {"".join(clips)}
"""
    body = f"""
  {card_frame(W, H)}
  <text x="36" y="46" font-family="'Bricolage Grotesque', sans-serif" font-weight="700" font-size="22" fill="{TEXT}">TECH STACK</text>
  <text x="1244" y="46" text-anchor="end" font-family="'Fragment Mono', monospace" font-size="12" fill="{MUTED}">36 TOOLS · 3D ORBIT</text>
  {"".join(back_layers)}
  {"".join(guides)}
  {"".join(front_layers)}
"""
    return build_svg(W, H, "", defs, body, fonts, used, "Tech Stack — 3D Orbiting Rings")


# ---------------------------------------------------------------------------
# Card 4a: GitHub Stats Isometric 3D Bars + Gold Rank Coin (630 x 380)
# ---------------------------------------------------------------------------
def render_github_stats(fonts: FontManager, data: dict[str, Any]) -> str:
    W, H = 630, 380
    used: dict[tuple[str, int], list[str]] = {
        ("Bricolage Grotesque", 700): ["GITHUB STATS"],
        ("Bricolage Grotesque", 800): [],
        ("Fragment Mono", 400): ["RANK", "SCORE"],
    }

    metrics = [
        ("Commits", data["commits"], TANGERINE),
        ("Stars", data["stars"], BUTTER),
        ("PRs", data["prs"], SAGE),
        ("Issues", data["issues"], BLUSH),
        ("Repos", data["repos"], "#E5C185"),
    ]
    score = min(100, int(
        math.log1p(data["commits"]) * 6.5
        + math.log1p(data["stars"]) * 5.5
        + math.log1p(data["prs"]) * 5.0
        + math.log1p(data["followers"]) * 3.0
    ))
    if score >= 90:
        rank = "S"
    elif score >= 80:
        rank = "A+"
    elif score >= 70:
        rank = "A"
    elif score >= 58:
        rank = "A-"
    elif score >= 45:
        rank = "B+"
    else:
        rank = "B"
    used[("Bricolage Grotesque", 800)].append(rank)
    score_txt = f"{score}/100"
    used[("Fragment Mono", 400)].append(score_txt)

    bars_svg = []
    max_log = max(math.log1p(m[1]) for m in metrics) or 1
    base_y = 310
    bw = 38
    for idx, (lbl, val, col) in enumerate(metrics):
        used[("Fragment Mono", 400)].extend([lbl, fmt_num(val)])
        bx = 44 + idx * 72
        bh = max(24, int((math.log1p(val) / max_log) * 185))
        top_col = mix_color(col, "#FFFFFF", 0.25)
        side_col = mix_color(col, "#000000", 0.35)
        delay = idx * 0.14
        bars_svg.append(
            f'<g>'
            f'<g class="iso-bar" style="transform-origin:{bx + bw/2}px {base_y}px;animation-delay:{delay}s">'
            f'<rect x="{bx}" y="{base_y - bh}" width="{bw}" height="{bh}" fill="{col}" rx="2"/>'
            f'<polygon points="{bx},{base_y - bh} {bx + 12},{base_y - bh - 10} {bx + bw + 12},{base_y - bh - 10} {bx + bw},{base_y - bh}" fill="{top_col}"/>'
            f'<polygon points="{bx + bw},{base_y - bh} {bx + bw + 12},{base_y - bh - 10} {bx + bw + 12},{base_y - 10} {bx + bw},{base_y}" fill="{side_col}"/>'
            f'<text class="bar-val" x="{bx + bw/2 + 4:.1f}" y="{base_y - bh - 16}" text-anchor="middle" font-family="\'Fragment Mono\', monospace" font-size="12" fill="{TEXT}">{esc(fmt_num(val))}</text>'
            f'</g>'
            f'<text x="{bx + bw/2:.1f}" y="{base_y + 24}" text-anchor="middle" font-family="\'Fragment Mono\', monospace" font-size="11.5" fill="{MUTED}">{esc(lbl)}</text>'
            f'</g>'
        )

    defs = f"""
  <linearGradient id="goldCoin" x1="0%" y1="0%" x2="100%" y2="100%">
    <stop offset="0%" stop-color="#FFF2B2"/>
    <stop offset="45%" stop-color="{BUTTER}"/>
    <stop offset="100%" stop-color="#C98A1C"/>
  </linearGradient>
"""
    css = """
  .iso-bar { animation: growBar 0.9s cubic-bezier(0.22, 1, 0.36, 1) both; }
  @keyframes growBar { from { transform: scaleY(0.05); opacity: 0.2; } to { transform: scaleY(1); opacity: 1; } }
  .coin-flip { transform-origin: 515px 190px; animation: flipCoin 6s ease-in-out infinite; }
  @keyframes flipCoin {
    0%, 72% { transform: scaleX(1); }
    82%     { transform: scaleX(0.08); }
    92%, 100%{ transform: scaleX(1); }
  }
"""
    body = f"""
  {card_frame(W, H)}
  <text x="32" y="44" font-family="'Bricolage Grotesque', sans-serif" font-weight="700" font-size="20" fill="{TEXT}">GITHUB STATS</text>
  <line x1="32" y1="310" x2="398" y2="310" stroke="{BORDER}" stroke-width="1.5"/>
  {"".join(bars_svg)}

  <!-- Gold 3D Rank Coin -->
  <g class="coin-flip">
    <circle cx="515" cy="190" r="70" fill="url(#goldCoin)" stroke="#FFF2B2" stroke-width="2"/>
    <circle cx="515" cy="190" r="58" fill="none" stroke="#8C5A08" stroke-width="1.5" stroke-dasharray="4 3"/>
    <text x="515" y="160" text-anchor="middle" font-family="'Fragment Mono', monospace" font-size="11" fill="#5C3A04">RANK</text>
    <text x="515" y="212" text-anchor="middle" font-family="'Bricolage Grotesque', sans-serif" font-weight="800" font-size="52" fill="#3B2402">{esc(rank)}</text>
  </g>
  <text x="515" y="294" text-anchor="middle" font-family="'Fragment Mono', monospace" font-size="12" fill="{MUTED}">SCORE {esc(score_txt)}</text>
"""
    return build_svg(W, H, css, defs, body, fonts, used, "GitHub Stats")


# ---------------------------------------------------------------------------
# Card 4b: Most Used Languages — 3D Extruded Donut (630 x 380)
# ---------------------------------------------------------------------------
def render_languages(fonts: FontManager, data: dict[str, Any]) -> str:
    W, H = 630, 380
    used: dict[tuple[str, int], list[str]] = {
        ("Bricolage Grotesque", 700): ["MOST USED LANGUAGES"],
        ("Fragment Mono", 400): [],
    }

    langs = data["languages"][:5]
    cx, cy = 185, 200
    rx, ry = 112, 68
    irx, iry = 54, 32
    depth = 26

    # Build donut slices
    start_ang = -math.pi / 2
    slices_wall = []
    slices_top = []
    legend_svg = []

    for idx, lg in enumerate(langs):
        pct = lg["pct"]
        sweep = (pct / 100.0) * 2 * math.pi
        end_ang = start_ang + sweep
        col = lg["color"]
        wall_col = mix_color(col, "#000000", 0.35)

        x1o, y1o = cx + rx * math.cos(start_ang), cy + ry * math.sin(start_ang)
        x2o, y2o = cx + rx * math.cos(end_ang), cy + ry * math.sin(end_ang)
        x1i, y1i = cx + irx * math.cos(end_ang), cy + iry * math.sin(end_ang)
        x2i, y2i = cx + irx * math.cos(start_ang), cy + iry * math.sin(start_ang)
        large = 1 if sweep > math.pi else 0

        top_d = (
            f"M {x1o:.2f} {y1o:.2f} A {rx} {ry} 0 {large} 1 {x2o:.2f} {y2o:.2f} "
            f"L {x1i:.2f} {y1i:.2f} A {irx} {iry} 0 {large} 0 {x2i:.2f} {y2i:.2f} Z"
        )
        wall_d = (
            f"M {x1o:.2f} {y1o:.2f} A {rx} {ry} 0 {large} 1 {x2o:.2f} {y2o:.2f} "
            f"L {x2o:.2f} {y2o + depth:.2f} A {rx} {ry} 0 {large} 0 {x1o:.2f} {y1o + depth:.2f} Z"
        )

        cls = "top-slice" if idx == 0 else "slice-drop"
        delay = f"{idx * 0.12:.2f}s"
        slices_wall.append(f'<path class="{cls}" style="animation-delay:{delay}" d="{wall_d}" fill="{wall_col}"/>')
        slices_top.append(f'<path class="{cls}" style="animation-delay:{delay}" d="{top_d}" fill="{col}" stroke="{BG}" stroke-width="1.5"/>')

        ly = 112 + idx * 46
        pct_str = f"{pct:.1f}%"
        used[("Fragment Mono", 400)].extend([lg["name"], pct_str])
        legend_svg.append(
            f'<g transform="translate(345,{ly})">'
            f'<rect width="250" height="34" rx="8" fill="{SURFACE}" stroke="{BORDER}"/>'
            f'<circle cx="16" cy="17" r="5.5" fill="{col}"/>'
            f'<text x="30" y="21" font-family="\'Fragment Mono\', monospace" font-size="13" fill="{TEXT}">{esc(lg["name"])}</text>'
            f'<text x="236" y="21" text-anchor="end" font-family="\'Fragment Mono\', monospace" font-size="13" fill="{col}">{pct_str}</text>'
            f'</g>'
        )
        start_ang = end_ang

    css = """
  .slice-drop { animation: dropIn 0.8s cubic-bezier(0.22, 1, 0.36, 1) both; }
  @keyframes dropIn { from { transform: translateY(-28px); opacity: 0; } to { transform: translateY(0); opacity: 1; } }
  .top-slice { animation: topLift 5s ease-in-out infinite; }
  @keyframes topLift {
    0%, 20%, 80%, 100% { transform: translateY(0); }
    45%, 60% { transform: translateY(-10px); }
  }
"""
    body = f"""
  {card_frame(W, H)}
  <text x="32" y="44" font-family="'Bricolage Grotesque', sans-serif" font-weight="700" font-size="20" fill="{TEXT}">MOST USED LANGUAGES</text>
  {"".join(slices_wall)}
  {"".join(slices_top)}
  {"".join(legend_svg)}
"""
    return build_svg(W, H, css, "", body, fonts, used, "Most Used Languages")


# ---------------------------------------------------------------------------
# Card 5: Streak Card (1280 x 230)
# ---------------------------------------------------------------------------
def render_streak(fonts: FontManager, data: dict[str, Any]) -> str:
    W, H = 1280, 230
    st = compute_streaks(data["weeks"])
    used: dict[tuple[str, int], list[str]] = {
        ("Bricolage Grotesque", 800): [fmt_num(st["total"]), str(st["current"]), str(st["longest"])],
        ("Fragment Mono", 400): [
            "TOTAL CONTRIBUTIONS", "CURRENT STREAK", "LONGEST STREAK",
            st["total_range"], st["cur_range"], st["long_range"], "DAYS",
        ],
    }

    pct = min(1.0, st["current"] / max(1, st["longest"]))
    circ = 2 * math.pi * 54
    dash_offset = circ * (1.0 - pct)

    css = """
  .flame { transform-origin: 640px 58px; animation: flicker 1.6s ease-in-out infinite alternate; }
  @keyframes flicker { from { transform: scale(0.95) rotate(-3deg); } to { transform: scale(1.06) rotate(3deg); } }
"""
    body = f"""
  {card_frame(W, H)}
  <line x1="426" y1="34" x2="426" y2="196" stroke="{BORDER}" stroke-width="1"/>
  <line x1="854" y1="34" x2="854" y2="196" stroke="{BORDER}" stroke-width="1"/>

  <!-- Total Contributions -->
  <text x="213" y="64" text-anchor="middle" font-family="'Fragment Mono', monospace" font-size="12.5" fill="{MUTED}" letter-spacing="1">TOTAL CONTRIBUTIONS</text>
  <text x="213" y="132" text-anchor="middle" font-family="'Bricolage Grotesque', sans-serif" font-weight="800" font-size="54" fill="{SAGE}">{esc(fmt_num(st["total"]))}</text>
  <text x="213" y="176" text-anchor="middle" font-family="'Fragment Mono', monospace" font-size="12" fill="{MUTED}">{esc(st["total_range"])}</text>

  <!-- Current Streak -->
  <circle cx="640" cy="112" r="54" fill="none" stroke="{SURFACE}" stroke-width="8"/>
  <circle cx="640" cy="112" r="54" fill="none" stroke="{TANGERINE}" stroke-width="8" stroke-linecap="round"
    stroke-dasharray="{circ:.1f}" stroke-dashoffset="{dash_offset:.1f}" transform="rotate(-90 640 112)"/>
  <path class="flame" d="M640 42 C645 50 651 54 648 63 C646 68 643 70 640 70 C636 70 632 66 633 59 C634 53 639 48 640 42 Z" fill="{BUTTER}"/>
  <text x="640" y="124" text-anchor="middle" font-family="'Bricolage Grotesque', sans-serif" font-weight="800" font-size="40" fill="{TEXT}">{st["current"]}</text>
  <text x="640" y="144" text-anchor="middle" font-family="'Fragment Mono', monospace" font-size="10.5" fill="{TANGERINE}">DAYS</text>
  <text x="640" y="192" text-anchor="middle" font-family="'Fragment Mono', monospace" font-size="12.5" fill="{TEXT}">CURRENT STREAK</text>
  <text x="640" y="212" text-anchor="middle" font-family="'Fragment Mono', monospace" font-size="11.5" fill="{MUTED}">{esc(st["cur_range"])}</text>

  <!-- Longest Streak -->
  <text x="1067" y="64" text-anchor="middle" font-family="'Fragment Mono', monospace" font-size="12.5" fill="{MUTED}" letter-spacing="1">LONGEST STREAK</text>
  <text x="1067" y="132" text-anchor="middle" font-family="'Bricolage Grotesque', sans-serif" font-weight="800" font-size="54" fill="{BUTTER}">{st["longest"]}</text>
  <text x="1067" y="176" text-anchor="middle" font-family="'Fragment Mono', monospace" font-size="12" fill="{MUTED}">{esc(st["long_range"])}</text>
"""
    return build_svg(W, H, css, "", body, fonts, used, "Contribution Streaks")


# ---------------------------------------------------------------------------
# Card 6: Contribution Tetris (1280 x 320)
# ---------------------------------------------------------------------------
def render_tetris(fonts: FontManager, data: dict[str, Any]) -> str:
    W, H = 1280, 320
    used: dict[tuple[str, int], list[str]] = {
        ("Bricolage Grotesque", 700): ["CONTRIBUTION TETRIS"],
        ("Fragment Mono", 400): ["Less", "More", "Mon", "Wed", "Fri"],
    }

    weeks = data["weeks"][-53:]
    all_days = [d for w in weeks for d in w]
    max_c = max((d["count"] for d in all_days), default=1)
    busiest = max(all_days, key=lambda d: d["count"], default={"date": "", "count": 0})
    today_date = all_days[-1]["date"] if all_days else ""

    gx0, gy0 = 92, 108
    cell = 17
    gap = 4
    step = cell + gap

    cells_svg = []
    month_labels = []
    last_month = ""
    busiest_pos = (gx0, gy0)

    for wi, w in enumerate(weeks):
        col_delay = (wi / max(1, len(weeks))) * 6.0
        if w:
            m = dt.date.fromisoformat(w[0]["date"]).strftime("%b")
            if m != last_month:
                last_month = m
                used[("Fragment Mono", 400)].append(m)
                month_labels.append(
                    f'<text x="{gx0 + wi * step}" y="{gy0 - 12}" font-family="'
                    f'\'Fragment Mono\', monospace" font-size="11" fill="{MUTED}">{m}</text>'
                )
        for di, d in enumerate(w):
            x = gx0 + wi * step
            y = gy0 + di * step
            col = heat_color(d["count"], max_c)
            is_today = d["date"] == today_date
            if d["date"] == busiest["date"]:
                busiest_pos = (x + cell / 2, y)
            extra_cls = " today-pulse" if is_today else ""
            cells_svg.append(
                f'<rect class="t-cell{extra_cls}" x="{x}" y="{y}" width="{cell}" height="{cell}" rx="3.5" '
                f'fill="{col}" style="animation-delay:{col_delay + di * 0.04:.2f}s"/>'
            )

    # Busiest day tooltip
    tip_txt = f"Peak: {busiest['count']} on {busiest['date']}"
    used[("Fragment Mono", 400)].append(tip_txt)
    tip_w = fonts.measure_width(tip_txt, "Fragment Mono", 400, 11) + 18
    tip_x = max(gx0, min(W - tip_w - 30, busiest_pos[0] - tip_w / 2))
    tip_y = busiest_pos[1] - 32

    # Legend
    leg_squares = "".join(
        f'<rect x="{1080 + i * 20}" y="276" width="14" height="14" rx="3" fill="{c}"/>'
        for i, c in enumerate(HEAT)
    )

    defs = f"""
  <linearGradient id="tetrisSweep" x1="0%" y1="0%" x2="100%" y2="0%">
    <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0"/>
    <stop offset="50%" stop-color="#FFFFFF" stop-opacity="0.45"/>
    <stop offset="100%" stop-color="#FFFFFF" stop-opacity="0"/>
  </linearGradient>
  <mask id="gridMask">
    <rect x="{gx0}" y="{gy0}" width="{53 * step}" height="{7 * step}" fill="#FFFFFF"/>
  </mask>
"""
    css = """
  .t-cell {
    transform-box: fill-box;
    transform-origin: center;
    animation: tetrisDrop 16s cubic-bezier(0.34, 1.56, 0.64, 1) infinite;
  }
  @keyframes tetrisDrop {
    0%       { transform: translateY(-42px); opacity: 0; }
    10%, 72% { transform: translateY(0); opacity: 1; }
    82%      { transform: scale(1.25); opacity: 1; }
    90%, 100%{ transform: scale(0); opacity: 0; }
  }
  .crane { animation: craneMove 16s linear infinite; }
  @keyframes craneMove {
    0%   { transform: translateX(0px); }
    42%  { transform: translateX(1080px); }
    75%  { transform: translateX(1080px); }
    95%, 100% { transform: translateX(0px); }
  }
  .sweep-bar { animation: sweepX 16s ease-in-out infinite; }
  @keyframes sweepX {
    0%, 45% { transform: translateX(-180px); }
    65%, 100%{ transform: translateX(1200px); }
  }
  .today-pulse { stroke: #FF8A3D; stroke-width: 2; }
"""
    if STATIC_MODE:
        css += "\n  .t-cell { opacity: 1 !important; transform: none !important; }\n"

    body = f"""
  {card_frame(W, H)}
  <text x="36" y="42" font-family="'Bricolage Grotesque', sans-serif" font-weight="700" font-size="20" fill="{TEXT}">CONTRIBUTION TETRIS</text>

  <!-- Crane Rail &amp; Gantry Crane -->
  <line x1="{gx0}" y1="62" x2="{gx0 + 53 * step}" y2="62" stroke="{BORDER}" stroke-width="3"/>
  <g class="crane">
    <rect x="{gx0 - 12}" y="52" width="28" height="14" rx="3" fill="{BUTTER}"/>
    <line x1="{gx0 + 2}" y1="66" x2="{gx0 + 2}" y2="82" stroke="{MUTED}" stroke-width="2"/>
    <path d="M{gx0 - 6} 82 L{gx0 + 10} 82 L{gx0 + 13} 89 M{gx0 - 6} 82 L{gx0 - 9} 89" stroke="{BUTTER}" stroke-width="2" fill="none"/>
    <rect x="{gx0 - 5}" y="84" width="14" height="14" rx="2.5" fill="{TANGERINE}"/>
  </g>

  <!-- Weekday Labels &amp; Months -->
  <text x="52" y="{gy0 + step * 1 + 13}" font-family="'Fragment Mono', monospace" font-size="11" fill="{MUTED}">Mon</text>
  <text x="52" y="{gy0 + step * 3 + 13}" font-family="'Fragment Mono', monospace" font-size="11" fill="{MUTED}">Wed</text>
  <text x="52" y="{gy0 + step * 5 + 13}" font-family="'Fragment Mono', monospace" font-size="11" fill="{MUTED}">Fri</text>
  {"".join(month_labels)}

  <!-- Grid + Light Sweep -->
  <g mask="url(#gridMask)">
    {"".join(cells_svg)}
    <rect class="sweep-bar" x="{gx0}" y="{gy0}" width="120" height="{7 * step}" fill="url(#tetrisSweep)"/>
  </g>

  <!-- Busiest Day Tooltip -->
  <g transform="translate({tip_x:.1f},{tip_y:.1f})">
    <rect width="{tip_w:.0f}" height="24" rx="6" fill="{SURFACE}" stroke="{TANGERINE}" stroke-width="1"/>
    <text x="{tip_w / 2:.1f}" y="16" text-anchor="middle" font-family="'Fragment Mono', monospace" font-size="11" fill="{TEXT}">{esc(tip_txt)}</text>
  </g>

  <!-- Legend -->
  <text x="1040" y="287" font-family="'Fragment Mono', monospace" font-size="11" fill="{MUTED}">Less</text>
  {leg_squares}
  <text x="1208" y="287" font-family="'Fragment Mono', monospace" font-size="11" fill="{MUTED}">More</text>
"""
    return build_svg(W, H, css, defs, body, fonts, used, "Contribution Tetris")


# ---------------------------------------------------------------------------
# Card 7: Contribution Activity — 3D Extruded Ribbon (1280 x 360)
# ---------------------------------------------------------------------------
def render_activity_ribbon(fonts: FontManager, data: dict[str, Any]) -> str:
    W, H = 1280, 360
    used: dict[tuple[str, int], list[str]] = {
        ("Bricolage Grotesque", 700): ["CONTRIBUTION ACTIVITY"],
        ("Fragment Mono", 400): ["LAST 60 DAYS · 3D RIBBON"],
    }

    days = [d for w in data["weeks"] for d in w][-60:]
    max_c = max((d["count"] for d in days), default=1)
    peak = max(days, key=lambda d: d["count"], default={"date": "", "count": 0})
    peak_txt = f"Peak {peak['count']} ({peak['date']})"
    used[("Fragment Mono", 400)].append(peak_txt)

    # Isometric floor grid
    grid_lines = []
    for gx in range(70, 1210, 95):
        grid_lines.append(f'<line x1="{gx}" y1="295" x2="{gx + 40}" y2="255" stroke="{BORDER}" stroke-width="1"/>')
    for gy in [255, 275, 295]:
        grid_lines.append(f'<line x1="70" y1="{gy}" x2="1210" y2="{gy}" stroke="{BORDER}" stroke-width="1"/>')

    # Compute ridge points
    pts_front = []
    pts_back = []
    dx = 1100.0 / max(1, len(days) - 1)
    peak_xy = (80.0, 290.0)
    for i, d in enumerate(days):
        x = 80.0 + i * dx
        h = (d["count"] / max(1, max_c)) * 165.0
        y = 290.0 - h
        pts_front.append((x, y))
        pts_back.append((x + 28.0, y - 22.0))
        if d["date"] == peak["date"]:
            peak_xy = (x, y)

    roof_quads = []
    for i in range(len(pts_front) - 1):
        fx1, fy1 = pts_front[i]
        fx2, fy2 = pts_front[i + 1]
        bx1, by1 = pts_back[i]
        bx2, by2 = pts_back[i + 1]
        avg_h = (290.0 - (fy1 + fy2) / 2.0) / 165.0
        qcol = mix_color(BUTTER, TANGERINE, min(1.0, max(0.0, avg_h)))
        roof_quads.append(
            f'<polygon points="{fx1:.1f},{fy1:.1f} {fx2:.1f},{fy2:.1f} {bx2:.1f},{by2:.1f} {bx1:.1f},{by1:.1f}" '
            f'fill="{qcol}" stroke="{BG}" stroke-width="0.6"/>'
        )

    front_poly = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts_front) + f" {pts_front[-1][0]:.1f},290 {pts_front[0][0]:.1f},290"
    ridge_path = "M " + " L ".join(f"{x:.1f} {y:.1f}" for x, y in pts_front)

    motion_dot = ""
    if not STATIC_MODE:
        motion_dot = (
            f'<circle r="6" fill="{TEXT}" stroke="{TANGERINE}" stroke-width="2.5">'
            f'<animateMotion dur="6s" repeatCount="indefinite" path="{ridge_path}"/>'
            f'</circle>'
        )

    pw = fonts.measure_width(peak_txt, "Fragment Mono", 400, 11.5) + 20
    px_tag = max(70, min(W - pw - 40, peak_xy[0] - pw / 2))
    py_tag = max(56, peak_xy[1] - 42)

    defs = f"""
  <linearGradient id="ribbonFront" x1="0%" y1="0%" x2="0%" y2="100%">
    <stop offset="0%" stop-color="{TANGERINE}" stop-opacity="0.85"/>
    <stop offset="100%" stop-color="{BG}" stop-opacity="0.95"/>
  </linearGradient>
"""
    css = """
  .ribbon-rise { transform-origin: 640px 290px; animation: riseUp 1s cubic-bezier(0.22, 1, 0.36, 1) both; }
  @keyframes riseUp { from { transform: scaleY(0.05); opacity: 0.2; } to { transform: scaleY(1); opacity: 1; } }
"""
    body = f"""
  {card_frame(W, H)}
  <text x="36" y="44" font-family="'Bricolage Grotesque', sans-serif" font-weight="700" font-size="20" fill="{TEXT}">CONTRIBUTION ACTIVITY</text>
  <text x="1244" y="44" text-anchor="end" font-family="'Fragment Mono', monospace" font-size="12" fill="{MUTED}">LAST 60 DAYS · 3D RIBBON</text>
  {"".join(grid_lines)}
  <g class="ribbon-rise">
    {"".join(roof_quads)}
    <polygon points="{front_poly}" fill="url(#ribbonFront)"/>
    <path d="{ridge_path}" fill="none" stroke="{BUTTER}" stroke-width="2.2"/>
    {motion_dot}
  </g>
  <g transform="translate({px_tag:.1f},{py_tag:.1f})">
    <rect width="{pw:.0f}" height="24" rx="6" fill="{SURFACE}" stroke="{BUTTER}"/>
    <text x="{pw / 2:.1f}" y="16" text-anchor="middle" font-family="'Fragment Mono', monospace" font-size="11.5" fill="{TEXT}">{esc(peak_txt)}</text>
  </g>
"""
    return build_svg(W, H, css, defs, body, fonts, used, "Contribution Activity — 3D Ribbon")


# ---------------------------------------------------------------------------
# Card 8: Trophy Cabinet (1280 x 340)
# ---------------------------------------------------------------------------
def render_trophies(fonts: FontManager, data: dict[str, Any]) -> str:
    W, H = 1280, 340
    used: dict[tuple[str, int], list[str]] = {
        ("Bricolage Grotesque", 700): ["TROPHY CABINET"],
        ("Bricolage Grotesque", 800): [],
        ("Fragment Mono", 400): [],
    }

    specs = [
        ("Commits", data["commits"], [1000, 300, 50]),
        ("Stars", data["stars"], [300, 80, 15]),
        ("PRs", data["prs"], [120, 40, 10]),
        ("Repos", data["repos"], [30, 15, 5]),
        ("Followers", data["followers"], [100, 35, 10]),
        ("Issues", data["issues"], [60, 20, 5]),
        ("Years", data["account_years"], [4, 2, 1]),
    ]

    trophies_svg = []
    for idx, (lbl, val, (g_th, s_th, b_th)) in enumerate(specs):
        if val >= g_th:
            tier, r_txt, g_id = "GOLD", "S", "goldCup"
            next_th = g_th
        elif val >= s_th:
            tier, r_txt, g_id = "SILVER", "A", "silverCup"
            next_th = g_th
        else:
            tier, r_txt, g_id = "BRONZE", "B", "bronzeCup"
            next_th = s_th if val >= b_th else b_th

        pct = min(1.0, val / max(1, next_th))
        cx = 114 + idx * 175
        used[("Bricolage Grotesque", 800)].append(r_txt)
        val_txt = f"{fmt_num(val)}"
        used[("Fragment Mono", 400)].extend([lbl, tier, val_txt])

        trophies_svg.append(
            f'<g transform="translate({cx},0)">'
            f'<polygon points="-50,70 50,70 72,265 -72,265" fill="url(#spotGrad)" opacity="0.22"/>'
            f'<g class="trophy-float" style="animation-delay:{idx * 0.25:.2f}s">'
            f'<path d="M-26 98 H26 L20 154 C18 172 -18 172 -20 154 Z" fill="url(#{g_id})"/>'
            f'<path d="M-26 106 C-42 106 -42 134 -23 138 M26 106 C42 106 42 134 23 138" fill="none" stroke="url(#{g_id})" stroke-width="4.5"/>'
            f'<rect x="-6" y="168" width="12" height="22" fill="url(#{g_id})"/>'
            f'<rect x="-22" y="190" width="44" height="10" rx="3" fill="url(#{g_id})"/>'
            f'<text x="0" y="142" text-anchor="middle" font-family="'
            f'\'Bricolage Grotesque\', sans-serif" font-weight="800" font-size="24" fill="#1C1408">{r_txt}</text>'
            f'</g>'
            f'<polygon points="-46,232 46,232 56,246 -56,246" fill="#2A2D34"/>'
            f'<rect x="-56" y="246" width="112" height="14" rx="2" fill="#1A1C21" stroke="{BORDER}"/>'
            f'<text x="0" y="278" text-anchor="middle" font-family="\'Fragment Mono\', monospace" font-size="12.5" fill="{TEXT}">{esc(lbl)}</text>'
            f'<text x="0" y="295" text-anchor="middle" font-family="\'Fragment Mono\', monospace" font-size="11" fill="{MUTED}">{tier} · {esc(val_txt)}</text>'
            f'<rect x="-46" y="305" width="92" height="6" rx="3" fill="{SURFACE}"/>'
            f'<rect x="-46" y="305" width="{92 * pct:.1f}" height="6" rx="3" fill="{BUTTER if tier == "GOLD" else (SAGE if tier == "SILVER" else TANGERINE)}"/>'
            f'</g>'
        )

    defs = f"""
  <linearGradient id="spotGrad" x1="0%" y1="0%" x2="0%" y2="100%">
    <stop offset="0%" stop-color="{BUTTER}" stop-opacity="0.7"/>
    <stop offset="100%" stop-color="{BG}" stop-opacity="0"/>
  </linearGradient>
  <linearGradient id="goldCup" x1="0%" y1="0%" x2="100%" y2="0%">
    <stop offset="0%" stop-color="#C98A1C"/><stop offset="50%" stop-color="#FFF2B2"/><stop offset="100%" stop-color="#C98A1C"/>
  </linearGradient>
  <linearGradient id="silverCup" x1="0%" y1="0%" x2="100%" y2="0%">
    <stop offset="0%" stop-color="#8C939E"/><stop offset="50%" stop-color="#F3F5F8"/><stop offset="100%" stop-color="#8C939E"/>
  </linearGradient>
  <linearGradient id="bronzeCup" x1="0%" y1="0%" x2="100%" y2="0%">
    <stop offset="0%" stop-color="#9A5328"/><stop offset="50%" stop-color="#F3B88C"/><stop offset="100%" stop-color="#9A5328"/>
  </linearGradient>
"""
    css = """
  .trophy-float { animation: tFloat 3.2s ease-in-out infinite alternate; }
  @keyframes tFloat { from { transform: translateY(0px); } to { transform: translateY(-7px); } }
"""
    body = f"""
  {card_frame(W, H)}
  <text x="36" y="44" font-family="'Bricolage Grotesque', sans-serif" font-weight="700" font-size="20" fill="{TEXT}">TROPHY CABINET</text>
  {"".join(trophies_svg)}
"""
    return build_svg(W, H, css, defs, body, fonts, used, "Trophy Cabinet")


# ---------------------------------------------------------------------------
# Card 9: GitHub Achievements (1280 x 280)
# ---------------------------------------------------------------------------
def render_achievements(fonts: FontManager, data: dict[str, Any]) -> str:
    W, H = 1280, 280
    used: dict[tuple[str, int], list[str]] = {
        ("Bricolage Grotesque", 700): ["GITHUB ACHIEVEMENTS"],
        ("Fragment Mono", 400): [],
    }
    achs = data["achievements"][:6]
    accents = [TANGERINE, BUTTER, SAGE, BLUSH, TANGERINE, SAGE]

    badges_svg = []
    for idx, ac in enumerate(achs):
        cx = 128 + idx * 205
        cy = 148
        col = accents[idx % len(accents)]
        tier = ac.get("tier", "")
        used[("Fragment Mono", 400)].extend([ac["name"], tier])
        pts = " ".join(
            f"{cx + 52 * math.cos(math.radians(60 * k - 30)):.1f},{cy + 52 * math.sin(math.radians(60 * k - 30)):.1f}"
            for k in range(6)
        )
        tier_chip = ""
        if tier:
            tier_chip = (
                f'<rect x="{cx + 22}" y="{cy + 26}" width="32" height="20" rx="10" fill="{col}"/>'
                f'<text x="{cx + 38}" y="{cy + 40}" text-anchor="middle" font-family="'
                f'\'Fragment Mono\', monospace" font-size="11" fill="#0F1012">{esc(tier)}</text>'
            )
        # Original drawn glyph per badge
        glyph = (
            f'<circle cx="{cx}" cy="{cy}" r="18" fill="none" stroke="{col}" stroke-width="2.5"/>'
            f'<path d="M{cx - 8} {cy} L{cx - 2} {cy + 7} L{cx + 9} {cy - 6}" fill="none" stroke="{TEXT}" stroke-width="3" stroke-linecap="round"/>'
        )
        badges_svg.append(
            f'<g class="ach-hex" style="transform-origin:{cx}px {cy}px;animation-delay:{idx * 0.4:.1f}s">'
            f'<polygon points="{pts}" fill="{SURFACE}" stroke="{col}" stroke-width="2.5"/>'
            f'{glyph}'
            f'{tier_chip}'
            f'</g>'
            f'<text x="{cx}" y="238" text-anchor="middle" font-family="\'Fragment Mono\', monospace" font-size="12.5" fill="{TEXT}">{esc(ac["name"])}</text>'
        )

    css = """
  .ach-hex { animation: hexFlip 8s ease-in-out infinite; }
  @keyframes hexFlip {
    0%, 76% { transform: scaleX(1); }
    85%     { transform: scaleX(0.12); }
    94%, 100%{ transform: scaleX(1); }
  }
"""
    body = f"""
  {card_frame(W, H)}
  <text x="36" y="44" font-family="'Bricolage Grotesque', sans-serif" font-weight="700" font-size="20" fill="{TEXT}">GITHUB ACHIEVEMENTS</text>
  {"".join(badges_svg)}
"""
    return build_svg(W, H, css, "", body, fonts, used, "GitHub Achievements")


# ---------------------------------------------------------------------------
# Card 10: Competitive Programming (1280 x 240)
# ---------------------------------------------------------------------------
def render_competitive(fonts: FontManager, icons: dict[str, Any]) -> str:
    W, H = 1280, 240
    used: dict[tuple[str, int], list[str]] = {
        ("Bricolage Grotesque", 700): ["COMPETITIVE PROGRAMMING"],
        ("Bricolage Grotesque", 800): [],
        ("Fragment Mono", 400): [],
    }
    bgs = [TANGERINE, BLUSH, SAGE, BUTTER]
    cards_svg = []
    cw = 286
    for idx, cp in enumerate(PROFILE["competitive"][:4]):
        x = 36 + idx * (cw + 21)
        y = 66
        bg = bgs[idx]
        ic = icons.get(cp["key"], icons["github"])
        pct = min(1.0, cp["count"] / max(1, cp["target"]))
        cnt_str = f"{cp['count']}"
        used[("Bricolage Grotesque", 800)].append(cnt_str)
        used[("Bricolage Grotesque", 700)].append(cp["name"])
        used[("Fragment Mono", 400)].extend([cp["unit"], cp["sub"]])

        cards_svg.append(
            f'<g class="cp-float" style="animation-delay:{idx * 0.3:.2f}s" transform="translate({x},{y})">'
            f'<rect width="{cw}" height="150" rx="16" fill="{bg}"/>'
            f'<g transform="translate(175,20) scale(4.2)" opacity="0.14"><path d="{ic["path"]}" fill="#0F1012"/></g>'
            f'<text x="20" y="34" font-family="\'Bricolage Grotesque\', sans-serif" font-weight="700" font-size="18" fill="#0F1012">{esc(cp["name"])}</text>'
            f'<text x="20" y="88" font-family="\'Bricolage Grotesque\', sans-serif" font-weight="800" font-size="42" fill="#0F1012">{esc(cnt_str)}</text>'
            f'<text x="20" y="108" font-family="\'Fragment Mono\', monospace" font-size="12" fill="#2A2D34">{esc(cp["unit"])} · {esc(cp["sub"])}</text>'
            f'<rect x="20" y="126" width="246" height="6" rx="3" fill="#0F1012" opacity="0.18"/>'
            f'<rect x="20" y="126" width="{246 * pct:.1f}" height="6" rx="3" fill="#0F1012"/>'
            f'</g>'
        )

    css = """
  .cp-float { animation: cpBob 4s ease-in-out infinite alternate; }
  @keyframes cpBob { from { transform: translateY(0px); } to { transform: translateY(-4px); } }
"""
    body = f"""
  {card_frame(W, H)}
  <text x="36" y="44" font-family="'Bricolage Grotesque', sans-serif" font-weight="700" font-size="20" fill="{TEXT}">COMPETITIVE PROGRAMMING</text>
  {"".join(cards_svg)}
"""
    return build_svg(W, H, css, "", body, fonts, used, "Competitive Programming")


# ---------------------------------------------------------------------------
# Card 11: Four Pinned Project Cards (630 x 210 each)
# ---------------------------------------------------------------------------
def render_project_card(fonts: FontManager, icons: dict[str, Any], proj: dict[str, Any]) -> str:
    W, H = 630, 210
    bg = proj["bg"]
    used: dict[tuple[str, int], list[str]] = {
        ("Bricolage Grotesque", 500): [],
        ("Bricolage Grotesque", 800): [proj["name"]],
        ("Fragment Mono", 400): ["Public", proj["language"]],
    }

    # Wrap description into 2 lines using hmtx
    words = proj["description"].split()
    line1, line2 = "", ""
    for w in words:
        cand = (line1 + " " + w).strip()
        if fonts.measure_width(cand, "Bricolage Grotesque", 500, 14.5) <= 560 and not line2:
            line1 = cand
        else:
            line2 = (line2 + " " + w).strip()
    used[("Bricolage Grotesque", 500)].extend([line1, line2])

    nw = fonts.measure_width(proj["name"], "Bricolage Grotesque", 800, 22)
    pub_x = 28 + nw + 14

    lang_w = fonts.measure_width(proj["language"], "Fragment Mono", 400, 12) + 32
    chips = [
        f'<g transform="translate(28,154)">'
        f'<rect width="{lang_w:.0f}" height="28" rx="14" fill="#0F1012"/>'
        f'<circle cx="14" cy="14" r="4" fill="{bg}"/>'
        f'<text x="24" y="18" font-family="\'Fragment Mono\', monospace" font-size="12" fill="{TEXT}">{esc(proj["language"])}</text>'
        f'</g>'
    ]
    cx = 28 + int(lang_w) + 10
    for tk in proj["tech"][:3]:
        ic = icons.get(tk, icons["github"])
        tw = fonts.measure_width(ic["title"], "Fragment Mono", 400, 11.5) + 34
        used[("Fragment Mono", 400)].append(ic["title"])
        chips.append(
            f'<g transform="translate({cx},154)">'
            f'<rect width="{tw:.0f}" height="28" rx="14" fill="#0F1012" opacity="0.14"/>'
            f'<g transform="translate(10,6) scale(0.667)"><path d="{ic["path"]}" fill="#0F1012"/></g>'
            f'<text x="30" y="18" font-family="\'Fragment Mono\', monospace" font-size="11.5" fill="#0F1012">{esc(ic["title"])}</text>'
            f'</g>'
        )
        cx += int(tw) + 8

    body = f"""
  <rect x="0" y="0" width="{W}" height="{H}" rx="18" fill="{bg}"/>
  <text x="28" y="46" font-family="'Bricolage Grotesque', sans-serif" font-weight="800" font-size="22" fill="#0F1012">{esc(proj["name"])}</text>
  <rect x="{pub_x:.1f}" y="27" width="58" height="22" rx="11" fill="none" stroke="#0F1012" stroke-width="1.4"/>
  <text x="{pub_x + 29:.1f}" y="42" text-anchor="middle" font-family="'Fragment Mono', monospace" font-size="11" fill="#0F1012">Public</text>
  <text x="28" y="88" font-family="'Bricolage Grotesque', sans-serif" font-weight="500" font-size="14.5" fill="#17191D">{esc(line1)}</text>
  <text x="28" y="112" font-family="'Bricolage Grotesque', sans-serif" font-weight="500" font-size="14.5" fill="#17191D">{esc(line2)}</text>
  {"".join(chips)}
"""
    return build_svg(W, H, "", "", body, fonts, used, f"Project — {proj['name']}")


# ---------------------------------------------------------------------------
# Card 12a: Seven Link Buttons (170 x 62 each)
# ---------------------------------------------------------------------------
def render_link_button(fonts: FontManager, icons: dict[str, Any], link: dict[str, Any]) -> str:
    W, H = 170, 62
    used: dict[tuple[str, int], list[str]] = {
        ("Fragment Mono", 400): [link["label"]],
    }
    ic = icons.get(link["key"], icons["github"])
    acc = link["accent"]
    css = """
  .glow-line { animation: pulseLine 2.8s ease-in-out infinite alternate; }
  @keyframes pulseLine { from { opacity: 0.45; } to { opacity: 1; } }
"""
    body = f"""
  {card_frame(W, H, radius=14)}
  <g transform="translate(22,19) scale(0.95)"><path d="{ic["path"]}" fill="{acc}"/></g>
  <text x="56" y="36" font-family="'Fragment Mono', monospace" font-size="14" fill="{TEXT}">{esc(link["label"])}</text>
  <rect class="glow-line" x="18" y="54" width="134" height="3" rx="1.5" fill="{acc}"/>
"""
    return build_svg(W, H, css, "", body, fonts, used, link["label"])


# ---------------------------------------------------------------------------
# Card 12b: Monospace Footer (1280 x 84)
# ---------------------------------------------------------------------------
def render_footer(fonts: FontManager) -> str:
    W, H = 1280, 84
    msg = "Thanks for stopping by — let's build something that scales."
    used: dict[tuple[str, int], list[str]] = {
        ("Fragment Mono", 400): [msg],
    }
    tw = fonts.measure_width(msg, "Fragment Mono", 400, 16)
    sx = (W - tw) / 2.0
    defs = f'<clipPath id="typeClip"><rect class="type-mask" x="{sx:.1f}" y="20" width="{tw + 4:.1f}" height="44"/></clipPath>'
    css = f"""
  .type-mask {{ animation: typeOut 6s steps(56, end) infinite; }}
  @keyframes typeOut {{
    0% {{ width: 0px; }}
    65%, 92% {{ width: {tw + 4:.1f}px; }}
    100% {{ width: 0px; }}
  }}
  .f-cur {{ animation: blink 0.8s steps(1, end) infinite; }}
  @keyframes blink {{ 0%, 49% {{ opacity: 1; }} 50%, 100% {{ opacity: 0; }} }}
"""
    if STATIC_MODE:
        css += f"\n  .type-mask {{ width: {tw + 4:.1f}px !important; }}\n"
    body = f"""
  {card_frame(W, H)}
  <g clip-path="url(#typeClip)">
    <text x="{sx:.1f}" y="48" font-family="'Fragment Mono', monospace" font-size="16" fill="{TEXT}">{esc(msg)}</text>
  </g>
  <rect class="f-cur" x="{sx + tw + 6:.1f}" y="31" width="10" height="20" rx="2" fill="{TANGERINE}"/>
"""
    return build_svg(W, H, css, defs, body, fonts, used, "Footer")


# ---------------------------------------------------------------------------
# Main Entrypoint
# ---------------------------------------------------------------------------
def main() -> None:
    CARDS_DIR.mkdir(parents=True, exist_ok=True)
    icons = json.loads(ICONS_PATH.read_text(encoding="utf-8"))
    fonts = FontManager()
    username = PROFILE["username"]
    data = fetch_github_data(username)
    avatar_b64, tiles = load_avatar_and_tiles(username)

    outputs: dict[str, str] = {
        "01-header.svg": render_header(fonts, icons, data, avatar_b64, tiles),
        "02-about-chat.svg": render_about_chat(fonts, avatar_b64),
        "03-tech-stack.svg": render_tech_stack(fonts, icons),
        "04a-github-stats.svg": render_github_stats(fonts, data),
        "04b-languages.svg": render_languages(fonts, data),
        "05-streak.svg": render_streak(fonts, data),
        "06-tetris.svg": render_tetris(fonts, data),
        "07-activity-ribbon.svg": render_activity_ribbon(fonts, data),
        "08-trophies.svg": render_trophies(fonts, data),
        "09-achievements.svg": render_achievements(fonts, data),
        "10-competitive.svg": render_competitive(fonts, icons),
        "12-footer.svg": render_footer(fonts),
    }

    for idx, proj in enumerate(PROFILE["projects"][:4], start=1):
        outputs[f"11-project-{idx}.svg"] = render_project_card(fonts, icons, proj)

    for idx, link in enumerate(PROFILE["links"][:7], start=1):
        outputs[f"12-btn-{idx}.svg"] = render_link_button(fonts, icons, link)

    for fname, content in outputs.items():
        (CARDS_DIR / fname).write_text(content, encoding="utf-8")
        print(f"Wrote {fname} ({len(content):,} bytes)")


if __name__ == "__main__":
    main()
