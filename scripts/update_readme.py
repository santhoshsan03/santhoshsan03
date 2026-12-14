#!/usr/bin/env python3
"""Refreshes the live sections of the profile README. Standard library only.

Env:
  GH_USER            GitHub username (defaults to GITHUB_REPOSITORY_OWNER)
  GITHUB_TOKEN       optional, raises API rate limits
  ANTHROPIC_API_KEY  optional, enables the one-sentence "Recent focus" summary
  ANTHROPIC_MODEL    optional, defaults to claude-haiku-5-5
"""
import html
import json
import os
import re
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
README = ROOT / "README.md"
ASSETS = ROOT / "assets"
USER = os.environ.get("GH_USER") or os.environ.get("GITHUB_REPOSITORY_OWNER")
GH_TOKEN = os.environ.get("GITHUB_TOKEN")
AI_KEY = os.environ.get("ANTHROPIC_API_KEY")
MODEL = os.environ.get("ANTHROPIC_MODEL", "claude-haiku-5-5")
PALETTE = {"Python": "#3776AB", "Java": "#ED8B00", "JavaScript": "#F7DF1E", "HTML": "#E34F26",
           "CSS": "#1572B6", "Jupyter Notebook": "#DA5B0B", "TypeScript": "#3178C6", "SQL": "#4479A1"}
FALLBACK = ["#38bdf8", "#a78bfa", "#34d399", "#f472b6", "#fbbf24", "#fb7185"]


def fetch(url, headers=None, data=None):
    req = urllib.request.Request(url, headers=headers or {}, data=data)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def gh(path):
    h = {"Accept": "application/vnd.github+json", "User-Agent": "profile-readme-bot"}
    if GH_TOKEN:
        h["Authorization"] = f"Bearer {GH_TOKEN}"
    return fetch(f"https://api.github.com{path}", h)


def get_repos():
    repos = gh(f"/users/{USER}/repos?per_page=100&type=owner&sort=pushed")
    return [r for r in repos if not r["fork"] and r["name"].lower() != USER.lower()]


def language_bytes(repos):
    totals = {}
    for r in repos[:15]:
        try:
            for k, v in gh(f"/repos/{USER}/{r['name']}/languages").items():
                totals[k] = totals.get(k, 0) + v
        except Exception:
            continue
    return totals


def languages_svg(totals):
    items = sorted(totals.items(), key=lambda kv: -kv[1])[:6]
    total = sum(v for _, v in items) or 1
    W, row = 560, 36
    H = 64 + row * max(len(items), 1)
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">',
         "<style>text{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Arial,sans-serif}"
         ".bar{transform-origin:0 0;animation:grow 1.2s ease-out both}"
         "@keyframes grow{from{transform:scaleX(0)}to{transform:scaleX(1)}}</style>",
         f'<rect width="{W}" height="{H}" rx="14" fill="#0d1117" stroke="#30363d"/>',
         '<text x="24" y="36" font-size="16" font-weight="600" fill="#e6edf3">Languages across my repos</text>']
    if not items:
        s.append('<text x="24" y="70" font-size="14" fill="#8b949e">No public repositories yet. Ship something!</text>')
    for i, (name, val) in enumerate(items):
        y = 58 + i * row
        pct = val / total
        color = PALETTE.get(name, FALLBACK[i % len(FALLBACK)])
        s.append(f'<text x="24" y="{y + 15}" font-size="13" fill="#c9d1d9">{html.escape(name)}</text>')
        s.append(f'<rect x="160" y="{y + 4}" width="320" height="12" rx="6" fill="#21262d"/>')
        s.append(f'<rect class="bar" x="160" y="{y + 4}" width="{max(pct * 320, 6):.1f}" height="12" rx="6" fill="{color}" style="animation-delay:{i * 0.12:.2f}s"/>')
        s.append(f'<text x="494" y="{y + 15}" font-size="13" fill="#8b949e">{pct * 100:.1f}%</text>')
    s.append("</svg>")
    (ASSETS / "languages.svg").write_text("\n".join(s), encoding="utf-8")


def repos_table(repos):
    if not repos:
        return "_No public repositories yet._"
    rows = ["| Repository | What it does | Language |", "|---|---|---|"]
    for r in repos[:4]:
        desc = (r["description"] or "").replace("|", "/")[:90] or "·"
        rows.append(f"| [{r['name']}]({r['html_url']}) | {desc} | {r['language'] or '·'} |")
    return "\n".join(rows)


def recent_commits():
    out = []
    try:
        events = gh(f"/users/{USER}/events/public?per_page=60")
    except Exception:
        return out
    for e in events:
        if e["type"] != "PushEvent" or e["repo"]["name"].lower().endswith(f"/{USER.lower()}"):
            continue
        for c in reversed(e["payload"].get("commits", [])[-2:]):
            out.append((e["repo"]["name"], c["message"].splitlines()[0][:80]))
        if len(out) >= 5:
            break
    return out[:5]


def commits_md(commits):
    if not commits:
        return "_No recent public commits._"
    return "\n".join(f"- `{repo.split('/')[-1]}` · {msg}" for repo, msg in commits)


def focus_blurb(repos, commits):
    if not AI_KEY or not (repos or commits):
        return None
    ctx = "\n".join([f"repo: {r['name']}: {r['description'] or 'no description'}" for r in repos[:5]]
                    + [f"commit in {repo}: {msg}" for repo, msg in commits])
    prompt = ("Write ONE plain sentence (max 25 words), first person, no hype, summarizing what I have been "
              "building recently. Use ONLY the data below; do not invent anything.\n\n" + ctx)
    body = json.dumps({"model": MODEL, "max_tokens": 120,
                       "messages": [{"role": "user", "content": prompt}]}).encode()
    try:
        data = fetch("https://api.anthropic.com/v1/messages",
                     {"x-api-key": AI_KEY, "anthropic-version": "2023-06-01",
                      "content-type": "application/json"}, body)
        return data["content"][0]["text"].strip()
    except Exception as e:
        print("focus blurb skipped:", e)
        return None


def fill(text, key, content):
    pat = re.compile(rf"(<!--LIVE:{key}-->)(.*?)(<!--/LIVE:{key}-->)", re.S)
    return pat.sub(lambda m: f"{m.group(1)}\n{content}\n{m.group(3)}", text)


def main():
    if not USER:
        raise SystemExit("Set GH_USER (or run inside GitHub Actions).")
    ASSETS.mkdir(exist_ok=True)
    repos = get_repos()
    commits = recent_commits()
    languages_svg(language_bytes(repos))
    text = README.read_text(encoding="utf-8")
    blurb = focus_blurb(repos, commits)
    text = fill(text, "focus", f"> {blurb}" if blurb else "_Heads down, building. Details in the repos below._")
    text = fill(text, "repos", repos_table(repos))
    text = fill(text, "commits", commits_md(commits))
    stamp = datetime.now(timezone.utc).strftime("%d %b %Y, UTC")
    text = re.sub(r"(<!--LIVE:updated-->).*?(<!--/LIVE:updated-->)", lambda m: f"{m.group(1)}{stamp}{m.group(2)}", text)
    README.write_text(text, encoding="utf-8")
    print(f"Updated for {USER}: {len(repos)} repos, {len(commits)} commits, blurb={'yes' if blurb else 'no'}")


if __name__ == "__main__":
    main()
