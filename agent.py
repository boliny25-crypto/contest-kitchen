#!/usr/bin/env python3
"""Contest Kitchen — a personal agent that lives on a Fly.io Sprite.

It screens hackathon/contest leads against hard gates learned the hard way
(on-site finals, local-company-only prize payout, entry fees, card binding,
real-name verification) BEFORE any work is spent building, then files the
survivors as GitHub issues through a Sprites connector — the GitHub token
never enters the Sprite; the gateway adds it.

No model API required: the gate logic is deterministic rules, so the agent
runs for free on the Sprite. Stdlib only.
"""
import json, os, subprocess, sys, urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer
from dataclasses import dataclass, field

HARD_GATES = [
    ("on_site_final", "final must be attended in person"),
    ("local_company_payout", "prize payout requires a local company"),
    ("entry_fee", "entry fee required"),
    ("card_required", "card binding required to enter"),
    ("real_name_required", "real-name / ID verification required to enter"),
    ("region_excluded", "entrant's region is excluded"),
]

@dataclass
class Lead:
    name: str
    deadline_beijing: str
    prize_usd: int
    flags: dict = field(default_factory=dict)  # gate -> True if it blocks us

    def verdict(self):
        blockers = [why for gate, why in HARD_GATES if self.flags.get(gate)]
        return ("REJECT", blockers) if blockers else ("ENTER", [])

def file_issue_via_connector(lead: Lead) -> str:
    """Create a GitHub issue through the Sprites connector gateway.

    Env (set on the Sprite, no secret among them):
      CONNECTOR_GATEWAY  e.g. http://sprite.internal/v1/gateway/github/<connection_id>
      GITHUB_REPO        e.g. boliny25-crypto/contest-kitchen
    The gateway injects the credential; this code never sees a token.
    """
    gateway, repo = os.environ.get("CONNECTOR_GATEWAY"), os.environ.get("GITHUB_REPO")
    if not gateway:
        try:
            out=subprocess.check_output(["sprite-env","connectors","find","github","--json"],text=True,timeout=20)
            d=json.loads(out)
            if d.get("match")=="connected":
                gateway=d.get("connector",{}).get("gateway_base_url")
        except Exception:
            pass
    repo=repo or "boliny25-crypto/contest-kitchen"
    if not gateway:
        return "dry-run (no connector configured): issue not filed"
    body = json.dumps({
        "title": f"[contest] {lead.name} — deadline {lead.deadline_beijing} Beijing",
        "body": (f"Prize pool top prize: ${lead.prize_usd}\n"
                 f"Hard gates checked: {', '.join(g for g, _ in HARD_GATES)}\n"
                 "Verdict: ENTER. Next: register (zero-cost only), build, submit."),
        "labels": ["contest"],
    }).encode()
    req = urllib.request.Request(f"{gateway}/repos/{repo}/issues", data=body,
                                 headers={"Content-Type": "application/json",
                                          "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return f"issue filed: {json.load(r).get('html_url')}"

DEMO_LEADS = [
    Lead("Dubai-style chambers challenge", "2026-12-28", 150000,
         {"on_site_final": True, "local_company_payout": True}),
    Lead("Fly.io Hack-mas 2026", "2027-01-02 16:00", 2500, {}),
    Lead("Pay-to-enter AI film contest", "2027-01-07", 50000,
         {"entry_fee": True}),
]

def serve(port=8080):
    rows="".join(f"<tr><td>{l.verdict()[0]}</td><td>{l.name}</td><td>${l.prize_usd}</td><td>{l.deadline_beijing}</td><td>{'; '.join(l.verdict()[1]) or 'all hard gates pass'}</td></tr>" for l in DEMO_LEADS)
    html=f"<!doctype html><title>Contest Kitchen</title><h1>🍳 Contest Kitchen</h1><p>A personal agent living on a Fly.io Sprite. It screens contest leads against hard gates before building, then files survivors as GitHub issues through a Sprites connector — the GitHub credential never enters the Sprite.</p><table border=1 cellpadding=8><tr><th>Verdict</th><th>Contest</th><th>Top prize</th><th>Deadline (Beijing)</th><th>Why</th></tr>{rows}</table>"
    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            b=html.encode(); self.send_response(200); self.send_header("Content-Type","text/html; charset=utf-8"); self.send_header("Content-Length",str(len(b))); self.end_headers(); self.wfile.write(b)
        def log_message(self,*a): pass
    HTTPServer(("0.0.0.0",port),H).serve_forever()

if __name__ == "__main__":
    if len(sys.argv)>1 and sys.argv[1]=="serve":
        serve(int(os.environ.get("PORT","8080"))); raise SystemExit
    leads = [Lead(**d) for d in json.load(open(sys.argv[1]))] if len(sys.argv) > 1 else DEMO_LEADS
    for lead in leads:
        verdict, blockers = lead.verdict()
        print(f"{verdict:6} {lead.name} (${lead.prize_usd}, due {lead.deadline_beijing} Beijing)")
        for b in blockers:
            print(f"       blocked: {b}")
        if verdict == "ENTER":
            print(f"       {file_issue_via_connector(lead)}")
