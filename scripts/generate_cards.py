import json
import os
import urllib.request
from datetime import datetime, timezone

LEETCODE_USER = "shiv_am395"
CODEFORCES_USER = "tripathishivam1411"


def fetch_leetcode(username):
    url = "https://leetcode.com/graphql"
    query = """
    query getUserProfile($username: String!) {
      matchedUser(username: $username) {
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
            stats = data["data"]["matchedUser"]["submitStats"]["acSubmissionNum"]
            counts = {item["difficulty"]: item["count"] for item in stats}
            return {
                "total": counts.get("All", 0),
                "easy": counts.get("Easy", 0),
                "medium": counts.get("Medium", 0),
                "hard": counts.get("Hard", 0),
            }
    except Exception:
        return {"total": 0, "easy": 0, "medium": 0, "hard": 0}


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


def generate_coding_svg(lc, cf):
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    total = lc["total"]
    easy, medium, hard = lc["easy"], lc["medium"], lc["hard"]
    max_bar = max(easy, medium, hard, 1)
    bar_max_w = 240

    easy_w = max(8, int((easy / max_bar) * bar_max_w)) if easy else 0
    med_w = max(8, int((medium / max_bar) * bar_max_w)) if medium else 0
    hard_w = max(8, int((hard / max_bar) * bar_max_w)) if hard else 0

    cf_rating_text = str(cf["rating"]) if cf["rating"] is not None else "Unrated"
    cf_rank_text = cf["rank"] if cf["rating"] is not None else "Unrated"
    cf_bar_w = int((min(cf["rating"], 3000) / 3000) * 340) if cf["rating"] else 0
    peak_text = f'{cf["max_rating"]} · {cf["max_rank"]}' if cf["max_rating"] else "— · —"

    return f"""<svg width="840" height="260" viewBox="0 0 840 260" fill="none" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="accent" x1="0" y1="0" x2="840" y2="0" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#00E5FF"/>
      <stop offset="50%" stop-color="#7C4DFF"/>
      <stop offset="100%" stop-color="#FF4DA6"/>
    </linearGradient>
    <linearGradient id="textGrad" x1="0" y1="0" x2="180" y2="0" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#00E5FF"/>
      <stop offset="50%" stop-color="#7C4DFF"/>
      <stop offset="100%" stop-color="#FF4DA6"/>
    </linearGradient>
    <clipPath id="cardClip">
      <rect width="840" height="260" rx="12"/>
    </clipPath>
  </defs>

  <g clip-path="url(#cardClip)">
    <rect width="840" height="260" rx="12" fill="#0D1117"/>
    <rect width="840" height="4" fill="url(#accent)"/>
  </g>
  <rect x="0.5" y="0.5" width="839" height="259" rx="11.5" stroke="#30363D"/>

  <!-- Divider -->
  <line x1="420" y1="28" x2="420" y2="232" stroke="#21262D" stroke-width="1.5"/>

  <!-- LEFT: LeetCode -->
  <text x="32" y="46" fill="#FFFFFF" font-family="Segoe UI, Ubuntu, sans-serif" font-size="20" font-weight="700">LeetCode</text>
  <text x="32" y="66" fill="#8B949E" font-family="Fira Code, monospace" font-size="13">@{LEETCODE_USER}</text>

  <text x="32" y="122" fill="url(#textGrad)" font-family="Segoe UI, Ubuntu, sans-serif" font-size="48" font-weight="800">{total}</text>
  <text x="32" y="144" fill="#8B949E" font-family="Segoe UI, Ubuntu, sans-serif" font-size="13">problems solved</text>

  <!-- Easy -->
  <text x="32" y="182" fill="#8B949E" font-family="Segoe UI, Ubuntu, sans-serif" font-size="13">Easy</text>
  <rect x="100" y="173" width="240" height="8" rx="4" fill="#21262D"/>
  <rect x="100" y="173" width="{easy_w}" height="8" rx="4" fill="#00E5FF"/>
  <text x="358" y="182" fill="#C9D1D9" font-family="Fira Code, monospace" font-size="13">{easy}</text>

  <!-- Medium -->
  <text x="32" y="208" fill="#8B949E" font-family="Segoe UI, Ubuntu, sans-serif" font-size="13">Medium</text>
  <rect x="100" y="199" width="240" height="8" rx="4" fill="#21262D"/>
  <rect x="100" y="199" width="{med_w}" height="8" rx="4" fill="#7C4DFF"/>
  <text x="358" y="208" fill="#C9D1D9" font-family="Fira Code, monospace" font-size="13">{medium}</text>

  <!-- Hard -->
  <text x="32" y="234" fill="#8B949E" font-family="Segoe UI, Ubuntu, sans-serif" font-size="13">Hard</text>
  <rect x="100" y="225" width="240" height="8" rx="4" fill="#21262D"/>
  <rect x="100" y="225" width="{hard_w}" height="8" rx="4" fill="#FF4DA6"/>
  <text x="358" y="234" fill="#C9D1D9" font-family="Fira Code, monospace" font-size="13">{hard}</text>

  <!-- RIGHT: Codeforces -->
  <text x="456" y="46" fill="#FFFFFF" font-family="Segoe UI, Ubuntu, sans-serif" font-size="20" font-weight="700">Codeforces</text>
  <text x="456" y="66" fill="#8B949E" font-family="Fira Code, monospace" font-size="13">@{CODEFORCES_USER}</text>

  <text x="456" y="122" fill="url(#textGrad)" font-family="Segoe UI, Ubuntu, sans-serif" font-size="48" font-weight="800">{cf_rating_text}</text>
  <text x="456" y="144" fill="#8B949E" font-family="Segoe UI, Ubuntu, sans-serif" font-size="13">current rating · {cf_rank_text}</text>

  <!-- Rating Bar -->
  <rect x="456" y="173" width="340" height="8" rx="4" fill="#21262D"/>
  <rect x="456" y="173" width="{cf_bar_w}" height="8" rx="4" fill="url(#accent)"/>
  <text x="456" y="198" fill="#8B949E" font-family="Fira Code, monospace" font-size="11">0</text>
  <text x="768" y="198" fill="#8B949E" font-family="Fira Code, monospace" font-size="11">3000</text>

  <text x="456" y="226" fill="#8B949E" font-family="Segoe UI, Ubuntu, sans-serif" font-size="13">Peak {peak_text}</text>
  <text x="706" y="242" fill="#6E7681" font-family="Fira Code, monospace" font-size="11">updated {today}</text>
</svg>
"""


if __name__ == "__main__":
    os.makedirs("assets", exist_ok=True)
    lc_data = fetch_leetcode(LEETCODE_USER)
    cf_data = fetch_codeforces(CODEFORCES_USER)
    svg_content = generate_coding_svg(lc_data, cf_data)
    with open("assets/coding-card.svg", "w", encoding="utf-8") as f:
        f.write(svg_content)
    print("Generated assets/coding-card.svg successfully!")
