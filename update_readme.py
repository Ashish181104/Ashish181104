#!/usr/bin/env python3
"""Regenerate the portfolio tables in README.md from your GitHub repositories.

A repo shows up when it has the GitHub topic "portfolio".
Public  -> "[🔗 Repo](url)"      Private -> "🔒 Private"
Needs env var GH_TOKEN (a PAT that can read your private repos) or run with --mock.
"""
import json, os, re, sys, urllib.request

OWNER = os.environ.get("GH_OWNER", "Ashish181104")
TOPIC = "portfolio"
README = "README.md"
CONFIG = "projects.json"


def fetch_repos(token):
    repos, page = [], 1
    while True:
        req = urllib.request.Request(
            f"https://api.github.com/user/repos?affiliation=owner&per_page=100&page={page}",
            headers={"Authorization": f"Bearer {token}",
                     "Accept": "application/vnd.github+json"})
        with urllib.request.urlopen(req) as r:
            batch = json.load(r)
        if not batch:
            return repos
        repos += batch
        page += 1


ACRONYMS = {"Rtl": "RTL", "Fpga": "FPGA", "Vlsi": "VLSI", "Cdc": "CDC", "Soc": "SoC",
            "Adc": "ADC", "Dac": "DAC", "Fsm": "FSM", "Sram": "SRAM", "Ram": "RAM", "Dv": "DV"}


def nice(words):
    return " ".join(ACRONYMS.get(w, w) for w in words.replace("-", " ").title().split())


def pretty(name):
    return name.replace("-", " ").replace("_", " ")


def select(repos, cfg):
    """Portfolio repos, curated ones first (in projects.json order), new ones after (newest push first)."""
    mine = {r["name"]: r for r in repos
            if TOPIC in r.get("topics", []) and not r["fork"] and not r["archived"]
            and r["owner"]["login"].lower() == OWNER.lower()}
    ordered = [mine.pop(n) for n in cfg if n in mine]
    ordered += sorted(mine.values(), key=lambda r: r["pushed_at"], reverse=True)
    return ordered


def info(repo, cfg):
    c = cfg.get(repo["name"], {})
    desc = (repo.get("description") or "").split("||")
    domain = next((nice(t[7:]) for t in repo.get("topics", [])
                   if t.startswith("domain-")), repo.get("language") or "Engineering")
    arch = (desc[0].strip() or "—")
    return {
        "title": c.get("title", pretty(repo["name"])),
        "domain": c.get("domain", domain),
        "arch": c.get("arch", arch),
        "summary": c.get("summary", arch),
        "verify": c.get("verify", desc[1].strip() if len(desc) > 1 else "—"),
        "emoji": c.get("emoji", "🔹"),
        "access": "🔒 Private" if repo["private"] else f"[🔗 Repo]({repo['html_url']})",
        "tag": "Private" if repo["private"] else "",
    }


def table_main(rows):
    out = ["| Project | Domain | Architecture & Key Metrics | Access |",
           "| :--- | :--- | :--- | :---: |"]
    out += [f"| **{r['title']}** | {r['domain']} | {r['arch']} | {r['access']} |" for r in rows]
    return "\n".join(out)


def table_breakdown(rows):
    out = [f"<details>",
           f"<summary><b>📂 Click to expand uniform architectural breakdowns (All {len(rows)} Projects)</b></summary>",
           "", "<br/>", "",
           "| Project | Architecture & Implementation | Verification & Metrics |",
           "| :--- | :--- | :--- |"]
    for i, r in enumerate(rows, 1):
        tag = " *(Private)*" if r["tag"] else ""
        out.append(f"| **{i}. {r['emoji']} {r['title']}**{tag} | {r['summary']} | {r['verify']} |")
    out += ["", "</details>"]
    return "\n".join(out)


def replace_block(text, name, body):
    pat = re.compile(rf"(<!--{name}:START-->)(.*?)(<!--{name}:END-->)", re.S)
    if not pat.search(text):
        sys.exit(f"Marker <!--{name}:START--> ... <!--{name}:END--> not found in {README}")
    return pat.sub(lambda m: f"{m.group(1)}\n{body}\n{m.group(3)}", text)


def render(repos, cfg):
    rows = [info(r, cfg) for r in select(repos, cfg)]
    return table_main(rows), table_breakdown(rows)


def main():
    cfg = {k: v for k, v in json.load(open(CONFIG, encoding="utf-8")).items() if not k.startswith("_")}
    repos = fetch_repos(os.environ["GH_TOKEN"])
    main_t, break_t = render(repos, cfg)
    text = open(README, encoding="utf-8").read()
    text = replace_block(text, "PORTFOLIO", main_t)
    text = replace_block(text, "BREAKDOWN", break_t)
    open(README, "w", encoding="utf-8").write(text)
    print(f"Updated README with {main_t.count(chr(10)) - 1} projects")


if __name__ == "__main__":
    main()
