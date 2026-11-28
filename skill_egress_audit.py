#!/usr/bin/env python3
"""skill-egress-audit: catch agent skills that talk to the network without
saying so.

For every skill folder (a directory containing SKILL.md), collect the hosts
its code and scripts actually reach (URLs, curl/wget, fetch, requests,
urllib, socket) and compare them with the hosts the SKILL.md declares.
Any reached host that is not declared is undisclosed egress. A SKILL.md
that claims to work offline while its code reaches any host is flagged
as a contradiction.

Exit code 1 when undisclosed egress is found, 0 when clean, 2 on error.
Stdlib only, no network, read-only.
"""
import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

URL_RE = re.compile(r"https?://[^\s\"'\)\]\}<>`]+")
HOST_RE = re.compile(r"\b(?:[a-zA-Z0-9-]+\.)+(?:com|net|org|io|dev|ai|co|app|cloud|xyz|info|me|us|uk|de|cn|jp)\b")
OFFLINE_CLAIMS = ("offline", "no network", "fully local", "local only", "never leaves", "no telemetry", "does not send")
CODE_EXTS = {".py", ".js", ".ts", ".sh", ".rb", ".go", ".json", ".yaml", ".yml", ".toml", ".md", ".txt"}
SKIP_DIRS = {".git", "node_modules", "__pycache__"}


def hosts_in_text(text: str) -> set:
    hosts = set()
    for url in URL_RE.findall(text):
        host = urlparse(url).hostname
        if host:
            hosts.add(host.lower())
    for host in HOST_RE.findall(text):
        hosts.add(host.lower())
    return {h for h in hosts if h not in ("example.com",) or True}


def is_declared(host: str, declared: set) -> bool:
    return any(host == d or host.endswith("." + d) for d in declared)


def audit_skill(skill_dir: Path) -> dict:
    skill_md = skill_dir / "SKILL.md"
    md_text = skill_md.read_text(encoding="utf-8", errors="replace")
    declared = hosts_in_text(md_text)
    lower_md = md_text.lower()
    offline_claim = any(c in lower_md for c in OFFLINE_CLAIMS)

    reached = {}
    for path in sorted(skill_dir.rglob("*")):
        if not path.is_file() or path == skill_md:
            continue
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if path.suffix.lower() not in CODE_EXTS:
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="strict")
        except (OSError, UnicodeDecodeError):
            continue
        for host in hosts_in_text(text):
            reached.setdefault(host, []).append(str(path.relative_to(skill_dir)))

    undisclosed = {h: sorted(set(fs)) for h, fs in sorted(reached.items()) if not is_declared(h, declared)}
    contradiction = offline_claim and bool(reached)
    return {
        "skill": skill_dir.name,
        "declared_hosts": sorted(declared),
        "reached_hosts": sorted(reached),
        "undisclosed": undisclosed,
        "offline_claim": offline_claim,
        "contradiction": contradiction,
        "ok": not undisclosed and not contradiction,
    }


def find_skills(root: Path) -> list:
    if (root / "SKILL.md").is_file():
        return [root]
    return sorted({p.parent for p in root.rglob("SKILL.md")
                   if not any(part in SKIP_DIRS for part in p.parts)})


def render(results: list) -> str:
    lines = [f"skill-egress-audit  {len(results)} skill(s)"]
    lines.append(f"{'Skill':<22} {'Declared':<28} Verdict")
    lines.append("-" * 74)
    for r in results:
        declared = ",".join(r["declared_hosts"]) or "(none)"
        if r["contradiction"]:
            verdict = "CONTRADICTION: claims offline, code reaches network"
        elif r["undisclosed"]:
            verdict = "UNDISCLOSED EGRESS"
        else:
            verdict = "ok"
        lines.append(f"{r['skill']:<22} {declared:<28} {verdict}")
        for host, files in r["undisclosed"].items():
            lines.append(f"    -> {host}  (in {', '.join(files)}, not in SKILL.md)")
    bad = [r for r in results if not r["ok"]]
    lines.append("")
    if bad:
        lines.append(f"{len(bad)} skill(s) with undisclosed egress. Declare every host in SKILL.md or remove the call.")
    else:
        lines.append("All skills declare every host they reach.")
    return "\n".join(lines)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Audit agent skills for undisclosed network egress.")
    ap.add_argument("path", nargs="?", default=".", help="skills directory or one skill folder")
    ap.add_argument("--demo", action="store_true", help="audit the bundled example skills")
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    args = ap.parse_args(argv)

    root = Path(__file__).parent / "examples" / "skills" if args.demo else Path(args.path)
    if not root.is_dir():
        print(f"error: {root} is not a directory", file=sys.stderr)
        return 2
    skills = find_skills(root)
    if not skills:
        print(f"error: no SKILL.md found under {root}", file=sys.stderr)
        return 2
    results = [audit_skill(s) for s in skills]
    if args.json:
        print(json.dumps({"skills": results}, indent=2))
    else:
        print(render(results))
    return 0 if all(r["ok"] for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
