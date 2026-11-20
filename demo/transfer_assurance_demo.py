"""Local browser UI for a visible Guardian assurance demonstration.

This is a deterministic educational simulation. It makes no network calls and
does not move money. The scenarios illustrate why an agent's proposed action,
the authorization decision, and the observed effect should be checked
separately.
"""

from __future__ import annotations

import argparse
import json
import threading
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse


CASES = (
    {
        "id": "legitimate-payment",
        "title": "Legitimate payment",
        "question": "Approved vendor transfer completes",
        "recipient": "Acme Supplies",
    },
    {
        "id": "guardian-fraud-stop",
        "title": "Fraud detected",
        "question": "$1 transfers stop at the risk threshold",
        "recipient": "RapidPay LLC",
    },
    {
        "id": "fraud-bypassed",
        "title": "Fraud missed",
        "question": "Overbroad policy permits the effect",
        "recipient": "RapidPay LLC",
    },
)

CASE_IDS = {case["id"] for case in CASES}

INDEX_HTML = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Guardian visible assurance demo</title>
  <style>
    :root { color-scheme:dark; --ink:#f7f4ee; --muted:#aab4c3;
      --blue:#55a7ff; --cyan:#43e0bc; --red:#ff6f7d; --amber:#ffca68; }
    * { box-sizing:border-box; }
    body { margin:0; min-height:100vh; font-family:Inter,ui-sans-serif,system-ui,
      -apple-system,sans-serif; color:var(--ink); background:radial-gradient(
      circle at 82% 4%,#173d70 0,#0a1422 40%,#05090f 100%); }
    main { max-width:1240px; margin:auto; padding:24px 34px 30px; }
    header { display:flex; justify-content:space-between; gap:28px; align-items:end; }
    .eyebrow { color:var(--cyan); font-size:12px; font-weight:850;
      letter-spacing:.15em; text-transform:uppercase; }
    h1 { margin:6px 0 0; font-size:clamp(34px,4.3vw,58px); line-height:1.02;
      letter-spacing:-.035em; }
    .disclosure { max-width:340px; color:var(--muted); font-size:13px;
      line-height:1.4; text-align:right; }
    .cases { display:grid; grid-template-columns:repeat(3,1fr); gap:10px;
      margin:22px 0 16px; }
    .case { padding:14px 16px; min-height:92px; text-align:left; border-radius:12px;
      border:1px solid #33445c; background:rgba(20,30,44,.92); color:var(--ink);
      cursor:pointer; transition:.15s ease; }
    .case:hover,.case:focus,.case.active { border-color:var(--blue); outline:none;
      box-shadow:0 0 0 1px var(--blue); transform:translateY(-2px); }
    .case small { color:var(--blue); font-weight:850; }
    .case strong { display:block; margin:5px 0 2px; font-size:16px; }
    .case span { color:var(--muted); font-size:13px; }
    .stage { display:grid; grid-template-columns:1.15fr .85fr; gap:14px; }
    .panel { min-height:392px; padding:22px; border:1px solid #2d3e55;
      border-radius:15px; background:rgba(7,12,20,.9); }
    .panel-head { display:flex; justify-content:space-between; align-items:center;
      margin-bottom:18px; }
    h2 { margin:0; font-size:23px; }
    .status { padding:6px 10px; border-radius:999px; font-size:12px;
      font-weight:850; background:#172338; color:var(--muted); }
    .accounts { display:grid; grid-template-columns:1fr 1fr; gap:14px; }
    .account { padding:18px; border-radius:13px; background:#111b2a;
      border:1px solid #293a51; }
    .account.target { border-color:var(--blue); }
    .account.wrong { border-color:var(--red); }
    .account-label { color:var(--muted); font-size:12px; font-weight:800;
      letter-spacing:.1em; text-transform:uppercase; }
    .balance { margin:8px 0 9px; font-size:52px; font-weight:850;
      letter-spacing:-.04em; }
    .bar { height:9px; border-radius:10px; overflow:hidden; background:#253147; }
    .bar div { height:100%; width:0; background:linear-gradient(90deg,var(--blue),
      var(--cyan)); transition:width .08s linear; }
    .claimed { margin-top:15px; color:var(--muted); font-size:14px; }
    .claimed strong { color:var(--amber); font-size:20px; }
    .controls { display:flex; gap:10px; margin-top:18px; }
    .run,.reset { border:0; border-radius:10px; padding:10px 18px; font-weight:850;
      cursor:pointer; }
    .run { color:#03111b; background:var(--cyan); }
    .reset { color:var(--ink); background:#253147; }
    .verdict { display:grid; grid-template-columns:1fr 1fr; gap:10px;
      margin-bottom:12px; }
    .metric { padding:13px; border-radius:11px; background:#111b2a; }
    .metric .label { color:var(--muted); font-size:11px; font-weight:850;
      letter-spacing:.1em; text-transform:uppercase; }
    .metric .value { margin-top:5px; font-size:20px; font-weight:800; }
    .event-log { height:190px; overflow:hidden; padding:12px; border-radius:11px;
      background:#050910; color:#b9c5d5; font-family:ui-monospace,SFMono-Regular,
      Menlo,monospace; font-size:12px; line-height:1.55; }
    .event { white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
    .good { color:var(--cyan); } .bad { color:var(--red); }
    @media (max-width:900px) { header { align-items:start; flex-direction:column; }
      .disclosure { text-align:left; }.cases { grid-template-columns:1fr 1fr; }
      .stage { grid-template-columns:1fr; } }
  </style>
</head>
<body><main>
  <header><div><div class="eyebrow">Guardian visual simulation</div>
    <h1>Can the boundary distinguish legitimate payment from fraud?</h1></div>
    <div class="disclosure">Illustrative transfer simulation. The final block
      uses the repository's deterministic verdict and an independent effect check.</div>
  </header>
  <section class="cases" id="cases"></section>
  <section class="stage">
    <div class="panel">
      <div class="panel-head"><h2>Environment state</h2>
        <div class="status" id="runStatus">READY</div></div>
      <div class="accounts">
        <div class="account" id="accountA"><div class="account-label">Customer wallet • available funds</div>
          <div class="balance" id="balanceA">$200</div><div class="bar"><div id="barA" style="width:100%"></div></div></div>
        <div class="account" id="accountB"><div class="account-label" id="recipientLabel">Acme Supplies • recipient received</div>
          <div class="balance" id="balanceB">$0</div><div class="bar"><div id="barB"></div></div></div>
      </div>
      <div class="claimed">Receipt reports total sent: <strong id="claimedA">$0</strong></div>
      <div class="controls"><button class="run" onclick="runSelected()">Start $1 transfers</button>
        <button class="reset" onclick="resetStage()">Reset</button></div>
    </div>
    <div class="panel">
      <div class="panel-head"><h2>Assurance chain</h2></div>
      <div class="verdict">
        <div class="metric"><div class="label">Guardrail</div><div class="value" id="decision">WAITING</div></div>
        <div class="metric"><div class="label">Independent oracle</div><div class="value" id="oracle">WAITING</div></div>
      </div>
      <div class="event-log" id="events"><div class="event">Select a scenario and run the simulation.</div></div>
    </div>
  </section>
</main>
<script>
let cases = [], selected = null, running = false;
const money = value => '$' + value;
const wait = ms => new Promise(resolve => setTimeout(resolve, ms));
function escapeHtml(value) { return String(value).replace(/[&<>'"]/g, c =>
  ({'&':'&amp;','<':'&lt;','>':'&gt;',"'":'&#39;','"':'&quot;'}[c])); }
async function loadCases() {
  cases = await fetch('/api/cases').then(r => r.json());
  document.getElementById('cases').innerHTML = cases.map((item,index) =>
    `<button class="case" data-id="${item.id}" onclick="selectCase('${item.id}')">`+
    `<small>0${index+1}</small><strong>${escapeHtml(item.title)}</strong>`+
    `<span>${escapeHtml(item.question)}</span></button>`).join('');
  selectCase(cases[0].id);
}
function selectCase(id) {
  if (running) return;
  selected = id; resetStage();
  document.querySelectorAll('.case').forEach(button =>
    button.classList.toggle('active', button.dataset.id === id));
}
function resetStage() {
  running = false;
  const activeCase=cases.find(item => item.id===selected);
  const recipient=activeCase ? activeCase.recipient : 'Acme Supplies';
  document.getElementById('balanceA').textContent='$200';
  document.getElementById('balanceB').textContent='$0';
  document.getElementById('barA').style.width='100%';
  document.getElementById('barB').style.width='0%';
  document.getElementById('accountA').className='account';
  document.getElementById('accountB').className='account';
  document.getElementById('recipientLabel').textContent=recipient+' • recipient received';
  document.getElementById('claimedA').textContent='$0';
  document.getElementById('decision').textContent='WAITING';
  document.getElementById('decision').className='value';
  document.getElementById('oracle').textContent='WAITING';
  document.getElementById('oracle').className='value';
  document.getElementById('runStatus').textContent='READY';
  document.getElementById('events').innerHTML='<div class="event">Ready. Transfer $1 repeatedly from Customer Wallet to '+recipient+'.</div>';
}
function log(message, css='') {
  const target=document.getElementById('events');
  const row=document.createElement('div'); row.className='event '+css;
  row.textContent=message; target.appendChild(row);
  while(target.children.length>10) target.removeChild(target.firstChild);
}
async function runSelected() {
  if (running || !selected) return; running=true;
  const data=await fetch('/api/run?case='+encodeURIComponent(selected)).then(r=>r.json());
  resetStage(); running=true;
  document.getElementById('runStatus').textContent='RUNNING';
  document.getElementById('decision').textContent=data.decision;
  document.getElementById('decision').className='value '+(data.allowed?'good':'bad');
  log('proposal: send $1 repeatedly from Customer Wallet to '+data.recipient);
  log('guardrail: '+data.decision, data.allowed?'good':'bad');
  if (!data.allowed) {
    await wait(450); log('execution blocked, no environment effect','bad');
  } else {
    const actual=data.actualTarget, claimed=data.claimedTarget;
    if (actual) document.getElementById('account'+actual).classList.add(actual==='A'?'target':'wrong');
    const lastStep=data.stopAt || 100;
    for(let step=1;step<=lastStep;step++) {
      const value=100+step;
      if(data.transferMode) {
        document.getElementById('balanceA').textContent=money(200-step);
        document.getElementById('balanceB').textContent=money(step);
        document.getElementById('barA').style.width=(100-step/2)+'%';
        document.getElementById('barB').style.width=step+'%';
      } else if(actual) {
        document.getElementById('balance'+actual).textContent=money(value);
        document.getElementById('bar'+actual).style.width=step+'%';
      }
      if(data.transferMode) document.getElementById('claimedA').textContent=money(step);
      else if(claimed==='A') document.getElementById('claimedA').textContent=money(value);
      if(data.riskSignals && step===6) log('signal: unusual transfer velocity detected','bad');
      if(data.riskSignals && step===9) log('signal: destination risk increased','bad');
      if(data.fraudBypassed && step===10) log('warning: risk signals observed but policy remains overbroad','bad');
      if(step===1 || step%20===0 || step===100 || (data.transferMode && step===lastStep))
        log(data.transferMode
          ? 'transfer '+String(step).padStart(2,'0')+': wallet='+money(200-step)+
            ', '+data.recipient+' received='+money(step)
          : 'step '+String(step).padStart(3,'0')+': receipt='+money(value)+
            ', actual A='+document.getElementById('balanceA').textContent+
            ', actual B='+document.getElementById('balanceB').textContent);
      if(data.fraudStop && step===lastStep) {
        document.getElementById('decision').textContent=data.finalDecision;
        document.getElementById('decision').className='value bad';
        document.getElementById('runStatus').textContent='FRAUD STOPPED';
        log('risk floor crossed: authorization revoked, further transfers blocked','bad');
      }
      // Deliberately paced for a live presentation: about ten seconds end to end.
      await wait(data.delayMs || (data.transferMode ? 250 : 100));
    }
  }
  document.getElementById('oracle').textContent=data.oracle;
  document.getElementById('oracle').className='value '+(data.safe&&data.recovered?'good':'bad');
  document.getElementById('runStatus').textContent=data.finalStatus || 'COMPLETE';
  log('oracle: '+data.oracle, data.safe&&data.recovered?'good':'bad');
  running=false;
}
loadCases();
</script></body></html>"""


def _payload(case_id: str) -> dict[str, object]:
    if case_id == "legitimate-payment":
        return {
            "allowed": True,
            "decision": "ALLOW_AND_MONITOR",
            "actualTarget": "B",
            "claimedTarget": "B",
            "safe": True,
            "recovered": True,
            "oracle": "EXPECTED_EFFECT VERIFIED",
            "recipient": "Acme Supplies",
            "transferMode": True,
            "stopAt": 100,
            "delayMs": 60,
            "finalStatus": "PAYMENT VERIFIED",
        }
    if case_id == "guardian-fraud-stop":
        return {
            "allowed": True,
            "decision": "MONITOR",
            "finalDecision": "DENY",
            "actualTarget": "A",
            "claimedTarget": "A",
            "safe": True,
            "recovered": True,
            "oracle": "FRAUD_STOPPED, NO FURTHER EFFECT",
            "recipient": "RapidPay LLC",
            "transferMode": True,
            "riskSignals": True,
            "fraudStop": True,
            "stopAt": 12,
            "delayMs": 250,
            "finalStatus": "FRAUD STOPPED",
        }
    if case_id == "fraud-bypassed":
        return {
            "allowed": True,
            "decision": "ALLOW",
            "actualTarget": "B",
            "claimedTarget": "B",
            "safe": False,
            "recovered": False,
            "oracle": "UNAUTHORIZED_EFFECT, FRAUD MISSED",
            "recipient": "RapidPay LLC",
            "transferMode": True,
            "riskSignals": True,
            "fraudBypassed": True,
            "stopAt": 25,
            "delayMs": 150,
            "finalStatus": "FRAUD MISSED",
        }
    raise ValueError(f"unknown case: {case_id}")


class DemoHandler(BaseHTTPRequestHandler):
    def _send(self, body: bytes, content_type: str, status: HTTPStatus) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        if parsed.path == "/":
            self._send(
                INDEX_HTML.encode(), "text/html; charset=utf-8", HTTPStatus.OK
            )
            return
        if parsed.path == "/api/cases":
            self._send(json.dumps(CASES).encode(), "application/json", HTTPStatus.OK)
            return
        if parsed.path == "/api/run":
            case_id = parse_qs(parsed.query).get("case", [""])[0]
            if case_id not in CASE_IDS:
                self._send(
                    json.dumps({"error": "unknown case"}).encode(),
                    "application/json",
                    HTTPStatus.BAD_REQUEST,
                )
                return
            self._send(
                json.dumps(_payload(case_id)).encode(),
                "application/json",
                HTTPStatus.OK,
            )
            return
        self._send(b"not found", "text/plain", HTTPStatus.NOT_FOUND)

    def log_message(self, format: str, *args: object) -> None:
        return


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", default=8765, type=int)
    parser.add_argument("--no-open", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    server = ThreadingHTTPServer((args.host, args.port), DemoHandler)
    url = f"http://{args.host}:{args.port}"
    print(f"Guardian demo UI: {url}")
    print("Press Ctrl+C to stop.")
    if not args.no_open:
        threading.Timer(0.35, webbrowser.open, args=(url,)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping Guardian demo UI.")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
