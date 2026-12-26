import html
import json
import math
import os
import urllib.request
from collections import Counter
from datetime import datetime, timezone

GITHUB_USER = "tripathishivam1411"
LEETCODE_USER = "shiv_am395"
CODEFORCES_USER = "shivam395"
GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN", "")


def github_request(url):
    headers = {
        "User-Agent": "Mozilla/5.0",
        "Accept": "application/vnd.github+json",
    }
    if GITHUB_TOKEN:
        headers["Authorization"] = f"Bearer {GITHUB_TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=15) as res:
        return json.loads(res.read().decode("utf-8"))


def fetch_github(username):
    try:
        user = github_request(f"https://api.github.com/users/{username}")
        repos = github_request(
            f"https://api.github.com/users/{username}/repos?per_page=100&type=owner&sort=updated"
        )
        own_repos = [r for r in repos if not r.get("fork")]
        total_stars = sum(r.get("stargazers_count", 0) for r in own_repos)
        total_forks = sum(r.get("forks_count", 0) for r in own_repos)

        top_repo = max(
            own_repos,
            key=lambda r: (r.get("stargazers_count", 0), r.get("forks_count", 0)),
            default=None,
        )
        top_repo_name = top_repo.get("name", "—") if top_repo else "—"
        top_repo_stars = top_repo.get("stargazers_count", 0) if top_repo else None

        langs = Counter(r.get("language") for r in own_repos if r.get("language"))
        total_lang_repos = sum(langs.values()) or 1
        top_langs = [
            (lang, round((count / total_lang_repos) * 100, 1))
            for lang, count in langs.most_common(6)
        ]

        return {
            "public_repos": user.get("public_repos"),
            "followers": user.get("followers"),
            "stars": total_stars,
            "forks": total_forks,
            "top_langs": top_langs,
            "top_repo_name": top_repo_name,
            "top_repo_stars": top_repo_stars,
        }
    except Exception:
        return {
            "public_repos": None,
            "followers": None,
            "stars": None,
            "forks": None,
            "top_langs": [],
            "top_repo_name": "—",
            "top_repo_stars": None,
        }


def fetch_leetcode(username):
    url = "https://leetcode.com/graphql"
    query = """
    query getUserProfile($username: String!) {
      matchedUser(username: $username) {
        profile {
          ranking
        }
        submitStats: submitStatsGlobal {
          acSubmissionNum {
            difficulty
            count
          }
        }
      }
    }
    """
    payload = json.dumps({"query": query, "variables": {"username": username}}).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=payload,
        headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"},
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as res:
            data = json.loads(res.read().decode("utf-8"))
            matched = data["data"]["matchedUser"]
            stats = matched["submitStats"]["acSubmissionNum"]
            counts = {item["difficulty"]: item["count"] for item in stats}
            ranking = matched.get("profile", {}).get("ranking")
            return {
                "total": counts.get("All", 0),
                "easy": counts.get("Easy", 0),
                "medium": counts.get("Medium", 0),
                "hard": counts.get("Hard", 0),
                "ranking": ranking,
            }
    except Exception:
        return {"total": None, "easy": None, "medium": None, "hard": None, "ranking": None}


def fetch_codeforces(username):
    url = f"https://codeforces.com/api/user.info?handles={username}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=15) as res:
            data = json.loads(res.read().decode("utf-8"))
            if data.get("status") == "OK":
                user = data["result"][0]
                return {
                    "rating": user.get("rating"),
                    "rank": user.get("rank", "Unrated").title(),
                    "max_rating": user.get("maxRating"),
                    "max_rank": user.get("maxRank", "—").title(),
                }
    except Exception:
        pass
    return {"rating": None, "rank": "Unrated", "max_rating": None, "max_rank": "—"}


def format_num(n):
    if n is None:
        return "—"
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M"
    if n >= 10_000:
        return f"{n / 1_000:.1f}K"
    return f"{n:,}"


def generate_github_svg(gh):
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    palette = ["#00E5FF", "#7C4DFF", "#FF4DA6", "#38BDF8", "#A78BFA", "#FB7185"]

    # Stacked multi-segment bar (width = 344)
    bar_x = 462
    bar_total_w = 344
    segments = []
    legend_items = []

    if gh["top_langs"]:
        total_pct = sum(pct for _, pct in gh["top_langs"]) or 100
        curr_x = bar_x
        for idx, (lang, pct) in enumerate(gh["top_langs"]):
            color = palette[idx % len(palette)]
            seg_w = max(4, round((pct / total_pct) * bar_total_w, 1))
            if idx == len(gh["top_langs"]) - 1:
                seg_w = max(4, round((bar_x + bar_total_w) - curr_x, 1))
            segments.append(
                f'    <rect x="{curr_x}" y="94" width="{seg_w}" height="10" fill="{color}"/>'
            )
            curr_x += seg_w

            col = idx % 2
            row = idx // 2
            lx = 462 + col * 178
            ly = 132 + row * 28
            safe_lang = html.escape(lang[:14])
            legend_items.append(
                f"""  <circle cx="{lx + 5}" cy="{ly - 4}" r="4.5" fill="{color}"/>
  <text x="{lx + 16}" y="{ly}" fill="#E6EDF3" font-family="Segoe UI, Ubuntu, sans-serif" font-size="12.5" font-weight="600">{safe_lang}</text>
  <text x="{lx + 162}" y="{ly}" fill="#8B949E" font-family="Fira Code, monospace" font-size="11.5" text-anchor="end">{pct}%</text>"""
            )
    else:
        segments.append(
            f'    <rect x="{bar_x}" y="94" width="{bar_total_w}" height="10" fill="#21262D"/>'
        )
        legend_items.append(
            '  <text x="462" y="136" fill="#8B949E" font-family="Segoe UI, Ubuntu, sans-serif" font-size="13">No language data yet</text>'
        )

    segments_svg = "\n".join(segments)
    legend_svg = "\n".join(legend_items)
    safe_top_repo = html.escape(gh["top_repo_name"][:22])
    public_repos = format_num(gh["public_repos"])
    stars = format_num(gh["stars"])
    followers = format_num(gh["followers"])
    forks = format_num(gh["forks"])
    top_repo_stars = format_num(gh["top_repo_stars"])

    return f"""<svg width="840" height="275" viewBox="0 0 840 275" fill="none" xmlns="http://www.w3.org/2000/svg">
  <style>
    @keyframes pulse {{
      0%, 100% {{ opacity: 1; transform: scale(1); }}
      50% {{ opacity: 0.4; transform: scale(0.85); }}
    }}
    @keyframes growX {{
      from {{ transform: scaleX(0); }}
      to {{ transform: scaleX(1); }}
    }}
    .live-dot {{
      transform-box: fill-box;
      transform-origin: center;
      animation: pulse 2s ease-in-out infinite;
    }}
    .bar-anim {{
      transform-box: fill-box;
      transform-origin: left center;
      animation: growX 1s cubic-bezier(0.22, 1, 0.36, 1) forwards;
    }}
  </style>

  <defs>
    <linearGradient id="accent" x1="0" y1="0" x2="840" y2="0" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#00E5FF"/>
      <stop offset="50%" stop-color="#7C4DFF"/>
      <stop offset="100%" stop-color="#FF4DA6"/>
    </linearGradient>
    <radialGradient id="glowLeft" cx="0" cy="0" r="1" gradientUnits="userSpaceOnUse" gradientTransform="translate(110 40) rotate(45) scale(240)">
      <stop offset="0%" stop-color="#00E5FF" stop-opacity="0.14"/>
      <stop offset="100%" stop-color="#00E5FF" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="glowRight" cx="0" cy="0" r="1" gradientUnits="userSpaceOnUse" gradientTransform="translate(740 230) rotate(45) scale(250)">
      <stop offset="0%" stop-color="#FF4DA6" stop-opacity="0.13"/>
      <stop offset="100%" stop-color="#FF4DA6" stop-opacity="0"/>
    </radialGradient>
    <pattern id="dotGrid" width="20" height="20" patternUnits="userSpaceOnUse">
      <circle cx="2" cy="2" r="1" fill="#30363D" fill-opacity="0.35"/>
    </pattern>
    <clipPath id="cardClip">
      <rect width="840" height="275" rx="14"/>
    </clipPath>
    <clipPath id="langBarClip">
      <rect x="{bar_x}" y="94" width="{bar_total_w}" height="10" rx="5"/>
    </clipPath>
  </defs>

  <g clip-path="url(#cardClip)">
    <rect width="840" height="275" fill="#0D1117"/>
    <rect width="840" height="275" fill="url(#dotGrid)"/>
    <rect width="840" height="275" fill="url(#glowLeft)"/>
    <rect width="840" height="275" fill="url(#glowRight)"/>
    <rect width="840" height="4" fill="url(#accent)"/>
  </g>
  <rect x="0.75" y="0.75" width="838.5" height="273.5" rx="13.25" stroke="#30363D" stroke-width="1.5"/>

  <!-- Live Pill -->
  <rect x="742" y="24" width="64" height="22" rx="11" fill="#161B22" stroke="#30363D"/>
  <circle class="live-dot" cx="755" cy="35" r="3.5" fill="#3FB950"/>
  <text x="764" y="39" fill="#C9D1D9" font-family="Fira Code, monospace" font-size="10.5" font-weight="600">LIVE</text>

  <!-- Vertical Divider -->
  <line x1="428" y1="30" x2="428" y2="245" stroke="#21262D" stroke-width="1.5"/>

  <!-- LEFT: GitHub Overview -->
  <text x="32" y="46" fill="#FFFFFF" font-family="Segoe UI, Ubuntu, sans-serif" font-size="20" font-weight="800">GitHub Overview</text>
  <text x="32" y="66" fill="#00E5FF" font-family="Fira Code, monospace" font-size="12.5">@{GITHUB_USER}</text>

  <!-- Tile 1: Public Repos -->
  <rect x="32" y="88" width="174" height="72" rx="10" fill="#161B22" fill-opacity="0.88" stroke="#30363D"/>
  <text x="48" y="124" fill="#00E5FF" font-family="Segoe UI, Ubuntu, sans-serif" font-size="28" font-weight="800">{public_repos}</text>
  <text x="48" y="146" fill="#8B949E" font-family="Segoe UI, Ubuntu, sans-serif" font-size="12" font-weight="600">Public Repos</text>
  <rect x="174" y="102" width="18" height="18" rx="4" fill="#00E5FF" fill-opacity="0.14"/>
  <circle cx="183" cy="111" r="3.5" fill="#00E5FF"/>

  <!-- Tile 2: Total Stars -->
  <rect x="220" y="88" width="174" height="72" rx="10" fill="#161B22" fill-opacity="0.88" stroke="#30363D"/>
  <text x="236" y="124" fill="#7C4DFF" font-family="Segoe UI, Ubuntu, sans-serif" font-size="28" font-weight="800">{stars}</text>
  <text x="236" y="146" fill="#8B949E" font-family="Segoe UI, Ubuntu, sans-serif" font-size="12" font-weight="600">Total Stars</text>
  <rect x="362" y="102" width="18" height="18" rx="4" fill="#7C4DFF" fill-opacity="0.18"/>
  <circle cx="371" cy="111" r="3.5" fill="#7C4DFF"/>

  <!-- Tile 3: Followers -->
  <rect x="32" y="172" width="174" height="72" rx="10" fill="#161B22" fill-opacity="0.88" stroke="#30363D"/>
  <text x="48" y="208" fill="#FF4DA6" font-family="Segoe UI, Ubuntu, sans-serif" font-size="28" font-weight="800">{followers}</text>
  <text x="48" y="230" fill="#8B949E" font-family="Segoe UI, Ubuntu, sans-serif" font-size="12" font-weight="600">Followers</text>
  <rect x="174" y="186" width="18" height="18" rx="4" fill="#FF4DA6" fill-opacity="0.16"/>
  <circle cx="183" cy="195" r="3.5" fill="#FF4DA6"/>

  <!-- Tile 4: Total Forks -->
  <rect x="220" y="172" width="174" height="72" rx="10" fill="#161B22" fill-opacity="0.88" stroke="#30363D"/>
  <text x="236" y="208" fill="#E6EDF3" font-family="Segoe UI, Ubuntu, sans-serif" font-size="28" font-weight="800">{forks}</text>
  <text x="236" y="230" fill="#8B949E" font-family="Segoe UI, Ubuntu, sans-serif" font-size="12" font-weight="600">Total Forks</text>
  <rect x="362" y="186" width="18" height="18" rx="4" fill="#E6EDF3" fill-opacity="0.12"/>
  <circle cx="371" cy="195" r="3.5" fill="#E6EDF3"/>

  <!-- RIGHT: Top Languages -->
  <text x="462" y="46" fill="#FFFFFF" font-family="Segoe UI, Ubuntu, sans-serif" font-size="20" font-weight="800">Top Languages</text>
  <text x="462" y="66" fill="#8B949E" font-family="Fira Code, monospace" font-size="12">distribution across owned repos</text>

  <!-- Multi-segment Bar -->
  <g clip-path="url(#langBarClip)">
    <g class="bar-anim">
{segments_svg}
    </g>
  </g>

  <!-- 2-Column Legend -->
{legend_svg}

  <!-- Highlight Pill: Top Repo -->
  <rect x="462" y="210" width="344" height="34" rx="8" fill="#161B22" fill-opacity="0.9" stroke="#30363D"/>
  <text x="476" y="231" fill="#8B949E" font-family="Segoe UI, Ubuntu, sans-serif" font-size="12">Top Repo:</text>
  <text x="540" y="231" fill="#00E5FF" font-family="Fira Code, monospace" font-size="12" font-weight="600">{safe_top_repo}</text>
  <text x="792" y="231" fill="#E6EDF3" font-family="Fira Code, monospace" font-size="12" text-anchor="end">★ {top_repo_stars}</text>

  <text x="806" y="262" fill="#6E7681" font-family="Fira Code, monospace" font-size="10.5" text-anchor="end">updated {today}</text>
</svg>
"""


def generate_coding_svg(lc, cf):
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    total = lc["total"] or 0
    easy, medium, hard = (lc["easy"] or 0), (lc["medium"] or 0), (lc["hard"] or 0)
    total_text = format_num(lc["total"])
    easy_text, medium_text, hard_text = (format_num(lc["easy"]), format_num(lc["medium"]), format_num(lc["hard"]))
    denom = max(easy + medium + hard, 1)

    # Donut ring math (r = 38, circumference ≈ 238.76)
    r = 38
    circ = 2 * math.pi * r
    easy_arc = (easy / denom) * circ
    med_arc = (medium / denom) * circ
    hard_arc = (hard / denom) * circ

    med_offset = -easy_arc
    hard_offset = -(easy_arc + med_arc)

    # Progress bars (width = 210)
    bar_max_w = 210
    max_bar = max(easy, medium, hard, 1)
    easy_w = max(8, int((easy / max_bar) * bar_max_w)) if easy else 0
    med_w = max(8, int((medium / max_bar) * bar_max_w)) if medium else 0
    hard_w = max(8, int((hard / max_bar) * bar_max_w)) if hard else 0

    lc_rank_text = f"Rank #{format_num(lc['ranking'])}" if lc["ranking"] else "Active Solver"

    # Codeforces
    cf_rating_text = str(cf["rating"]) if cf["rating"] is not None else "Unrated"
    cf_rank_text = cf["rank"] if cf["rating"] is not None else "Unrated"
    cf_bar_w = int((min(cf["rating"], 3000) / 3000) * 344) if cf["rating"] else 0
    cf_dot_x = 462 + cf_bar_w
    peak_rating = str(cf["max_rating"]) if cf["max_rating"] else "—"
    peak_rank = cf["max_rank"] if cf["max_rating"] else "—"

    return f"""<svg width="840" height="275" viewBox="0 0 840 275" fill="none" xmlns="http://www.w3.org/2000/svg">
  <style>
    @keyframes pulse {{
      0%, 100% {{ opacity: 1; transform: scale(1); }}
      50% {{ opacity: 0.4; transform: scale(0.85); }}
    }}
    @keyframes growX {{
      from {{ transform: scaleX(0); }}
      to {{ transform: scaleX(1); }}
    }}
    .live-dot {{
      transform-box: fill-box;
      transform-origin: center;
      animation: pulse 2s ease-in-out infinite;
    }}
    .bar-anim {{
      transform-box: fill-box;
      transform-origin: left center;
      animation: growX 1s cubic-bezier(0.22, 1, 0.36, 1) forwards;
    }}
  </style>

  <defs>
    <linearGradient id="accent" x1="0" y1="0" x2="840" y2="0" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#00E5FF"/>
      <stop offset="50%" stop-color="#7C4DFF"/>
      <stop offset="100%" stop-color="#FF4DA6"/>
    </linearGradient>
    <linearGradient id="textGrad" x1="0" y1="0" x2="200" y2="0" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#00E5FF"/>
      <stop offset="50%" stop-color="#7C4DFF"/>
      <stop offset="100%" stop-color="#FF4DA6"/>
    </linearGradient>
    <radialGradient id="glowLeft" cx="0" cy="0" r="1" gradientUnits="userSpaceOnUse" gradientTransform="translate(120 230) rotate(45) scale(240)">
      <stop offset="0%" stop-color="#7C4DFF" stop-opacity="0.16"/>
      <stop offset="100%" stop-color="#7C4DFF" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="glowRight" cx="0" cy="0" r="1" gradientUnits="userSpaceOnUse" gradientTransform="translate(740 50) rotate(45) scale(240)">
      <stop offset="0%" stop-color="#00E5FF" stop-opacity="0.13"/>
      <stop offset="100%" stop-color="#00E5FF" stop-opacity="0"/>
    </radialGradient>
    <pattern id="dotGrid" width="20" height="20" patternUnits="userSpaceOnUse">
      <circle cx="2" cy="2" r="1" fill="#30363D" fill-opacity="0.35"/>
    </pattern>
    <clipPath id="cardClip">
      <rect width="840" height="275" rx="14"/>
    </clipPath>
  </defs>

  <g clip-path="url(#cardClip)">
    <rect width="840" height="275" fill="#0D1117"/>
    <rect width="840" height="275" fill="url(#dotGrid)"/>
    <rect width="840" height="275" fill="url(#glowLeft)"/>
    <rect width="840" height="275" fill="url(#glowRight)"/>
    <rect width="840" height="4" fill="url(#accent)"/>
  </g>
  <rect x="0.75" y="0.75" width="838.5" height="273.5" rx="13.25" stroke="#30363D" stroke-width="1.5"/>

  <!-- Live Pill -->
  <rect x="742" y="24" width="64" height="22" rx="11" fill="#161B22" stroke="#30363D"/>
  <circle class="live-dot" cx="755" cy="35" r="3.5" fill="#3FB950"/>
  <text x="764" y="39" fill="#C9D1D9" font-family="Fira Code, monospace" font-size="10.5" font-weight="600">LIVE</text>

  <!-- Vertical Divider -->
  <line x1="428" y1="30" x2="428" y2="245" stroke="#21262D" stroke-width="1.5"/>

  <!-- LEFT: LeetCode -->
  <text x="32" y="46" fill="#FFFFFF" font-family="Segoe UI, Ubuntu, sans-serif" font-size="20" font-weight="800">LeetCode</text>
  <text x="32" y="66" fill="#00E5FF" font-family="Fira Code, monospace" font-size="12.5">@{LEETCODE_USER}</text>

  <!-- LeetCode Rank Pill -->
  <rect x="258" y="24" width="136" height="24" rx="12" fill="#161B22" stroke="#30363D"/>
  <text x="326" y="40" fill="#C9D1D9" font-family="Fira Code, monospace" font-size="11" text-anchor="middle">{lc_rank_text}</text>

  <!-- Big Total + Donut Chart -->
  <text x="32" y="124" fill="url(#textGrad)" font-family="Segoe UI, Ubuntu, sans-serif" font-size="48" font-weight="800">{total_text}</text>
  <text x="32" y="146" fill="#8B949E" font-family="Segoe UI, Ubuntu, sans-serif" font-size="12.5">problems solved</text>

  <!-- Donut Ring -->
  <g transform="translate(342, 114) rotate(-90)">
    <circle cx="0" cy="0" r="{r}" stroke="#21262D" stroke-width="9" fill="none"/>
    <circle cx="0" cy="0" r="{r}" stroke="#00E5FF" stroke-width="9" fill="none" stroke-dasharray="{easy_arc:.2f} {circ:.2f}" stroke-dashoffset="0"/>
    <circle cx="0" cy="0" r="{r}" stroke="#7C4DFF" stroke-width="9" fill="none" stroke-dasharray="{med_arc:.2f} {circ:.2f}" stroke-dashoffset="{med_offset:.2f}"/>
    <circle cx="0" cy="0" r="{r}" stroke="#FF4DA6" stroke-width="9" fill="none" stroke-dasharray="{hard_arc:.2f} {circ:.2f}" stroke-dashoffset="{hard_offset:.2f}"/>
  </g>
  <text x="342" y="119" fill="#E6EDF3" font-family="Fira Code, monospace" font-size="13" font-weight="700" text-anchor="middle">DSA</text>

  <!-- Easy -->
  <text x="32" y="188" fill="#8B949E" font-family="Segoe UI, Ubuntu, sans-serif" font-size="12.5" font-weight="600">Easy</text>
  <rect x="104" y="179" width="210" height="8" rx="4" fill="#21262D"/>
  <rect class="bar-anim" x="104" y="179" width="{easy_w}" height="8" rx="4" fill="#00E5FF"/>
  <text x="392" y="188" fill="#E6EDF3" font-family="Fira Code, monospace" font-size="12.5" text-anchor="end">{easy_text}</text>

  <!-- Medium -->
  <text x="32" y="214" fill="#8B949E" font-family="Segoe UI, Ubuntu, sans-serif" font-size="12.5" font-weight="600">Medium</text>
  <rect x="104" y="205" width="210" height="8" rx="4" fill="#21262D"/>
  <rect class="bar-anim" x="104" y="205" width="{med_w}" height="8" rx="4" fill="#7C4DFF"/>
  <text x="392" y="214" fill="#E6EDF3" font-family="Fira Code, monospace" font-size="12.5" text-anchor="end">{medium_text}</text>

  <!-- Hard -->
  <text x="32" y="240" fill="#8B949E" font-family="Segoe UI, Ubuntu, sans-serif" font-size="12.5" font-weight="600">Hard</text>
  <rect x="104" y="231" width="210" height="8" rx="4" fill="#21262D"/>
  <rect class="bar-anim" x="104" y="231" width="{hard_w}" height="8" rx="4" fill="#FF4DA6"/>
  <text x="392" y="240" fill="#E6EDF3" font-family="Fira Code, monospace" font-size="12.5" text-anchor="end">{hard_text}</text>

  <!-- RIGHT: Codeforces -->
  <text x="462" y="46" fill="#FFFFFF" font-family="Segoe UI, Ubuntu, sans-serif" font-size="20" font-weight="800">Codeforces</text>
  <text x="462" y="66" fill="#7C4DFF" font-family="Fira Code, monospace" font-size="12.5">@{CODEFORCES_USER}</text>

  <text x="462" y="124" fill="url(#textGrad)" font-family="Segoe UI, Ubuntu, sans-serif" font-size="48" font-weight="800">{cf_rating_text}</text>
  <text x="462" y="146" fill="#8B949E" font-family="Segoe UI, Ubuntu, sans-serif" font-size="12.5">current rating · {cf_rank_text}</text>

  <!-- Rating Gauge -->
  <rect x="462" y="176" width="344" height="9" rx="4.5" fill="#21262D"/>
  <rect class="bar-anim" x="462" y="176" width="{cf_bar_w}" height="9" rx="4.5" fill="url(#accent)"/>
  <circle cx="{cf_dot_x}" cy="180.5" r="5.5" fill="#FFFFFF" stroke="#00E5FF" stroke-width="2"/>
  <text x="462" y="201" fill="#8B949E" font-family="Fira Code, monospace" font-size="11">0</text>
  <text x="634" y="201" fill="#6E7681" font-family="Fira Code, monospace" font-size="11" text-anchor="middle">1500</text>
  <text x="806" y="201" fill="#8B949E" font-family="Fira Code, monospace" font-size="11" text-anchor="end">3000</text>

  <!-- Peak Pill -->
  <rect x="462" y="212" width="344" height="32" rx="8" fill="#161B22" fill-opacity="0.9" stroke="#30363D"/>
  <text x="476" y="232" fill="#8B949E" font-family="Segoe UI, Ubuntu, sans-serif" font-size="12">Peak Rating:</text>
  <text x="556" y="232" fill="#FF4DA6" font-family="Fira Code, monospace" font-size="12.5" font-weight="700">{peak_rating}</text>
  <text x="792" y="232" fill="#C9D1D9" font-family="Fira Code, monospace" font-size="12" text-anchor="end">{peak_rank}</text>

  <text x="806" y="262" fill="#6E7681" font-family="Fira Code, monospace" font-size="10.5" text-anchor="end">updated {today}</text>
</svg>
"""


if __name__ == "__main__":
    os.makedirs("assets", exist_ok=True)

    gh_data = fetch_github(GITHUB_USER)
    with open("assets/github-card.svg", "w", encoding="utf-8") as f:
        f.write(generate_github_svg(gh_data))

    lc_data = fetch_leetcode(LEETCODE_USER)
    cf_data = fetch_codeforces(CODEFORCES_USER)
    with open("assets/coding-card.svg", "w", encoding="utf-8") as f:
        f.write(generate_coding_svg(lc_data, cf_data))

    print("Generated next-level assets/github-card.svg and assets/coding-card.svg!")
