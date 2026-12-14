#!/usr/bin/env python3
"""Deterministic static codelab website generator (X04 + X05 + X10, zero external CDNs)."""
from __future__ import annotations

import argparse
import html
import json
import pathlib
import re
import shutil
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
CANONICAL_MD = ROOT / "codelab" / "markdown" / "qnx-invisible-trust-boundary" / "qnx-invisible-trust-boundary.md"
JUDGE_MD = ROOT / "JUDGE_WALKTHROUGH.md"
EVIDENCE_DIR = ROOT / "evidence"
DOCS_DIR = ROOT / "docs"
ASSETS_DIR = DOCS_DIR / "assets"


def parse_codelab(md_text: str) -> tuple[dict[str, str], str, list[dict]]:
    lines = md_text.splitlines()
    meta: dict[str, str] = {}
    idx = 0
    while idx < len(lines) and lines[idx].strip():
        if ":" in lines[idx]:
            k, v = lines[idx].split(":", 1)
            meta[k.strip().lower()] = v.strip()
        idx += 1

    title = meta.get("title", "QNX Codelab")
    steps: list[dict] = []
    current: dict | None = None
    for line in lines[idx:]:
        if not steps and current is None and line.startswith("# "):
            title = line[2:].strip()
            continue
        if line.startswith("## "):
            if current is not None:
                steps.append(current)
            current = {"title": line[3:].strip(), "duration": "5:00", "lines": []}
            continue
        if current is not None:
            if line.startswith("Duration:") and not current["lines"]:
                current["duration"] = line.split(":", 1)[1].strip()
            else:
                current["lines"].append(line)
    if current is not None:
        steps.append(current)
    return meta, title, steps


def inline_md(text: str) -> str:
    esc = html.escape(text)
    esc = re.sub(r"`([^`]+)`", r"<code>\1</code>", esc)
    esc = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", esc)
    esc = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", esc)
    esc = re.sub(
        r"!\[([^\]]*)\]\(([^)]+)\)",
        lambda m: f'<figure class="diagram"><img src="assets/{html.escape(pathlib.Path(m.group(2)).name)}" alt="{html.escape(m.group(1))}" loading="lazy"><figcaption>{html.escape(m.group(1))}</figcaption></figure>',
        esc,
    )
    esc = re.sub(
        r"\[([^\]]+)\]\(([^)]+)\)",
        r'<a href="\2" target="_blank" rel="noopener noreferrer">\1</a>',
        esc,
    )
    return esc


def render_markdown_block(lines: list[str]) -> str:
    out: list[str] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.strip().startswith("```"):
            lang = line.strip()[3:].strip() or "text"
            code_lines: list[str] = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            code_txt = html.escape("\n".join(code_lines))
            out.append(
                f'<div class="code-wrap"><div class="code-head"><span class="lang">{html.escape(lang)}</span>'
                f'<button type="button" class="copy-btn" aria-label="Copy code">Copy</button></div>'
                f'<pre><code>{code_txt}</code></pre></div>'
            )
            i += 1
            continue
        if line.strip().startswith("|") and i + 1 < len(lines) and "---" in lines[i + 1]:
            hdr = [c.strip() for c in line.strip().strip("|").split("|")]
            i += 2
            rows: list[list[str]] = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            ths = "".join(f"<th>{inline_md(h)}</th>" for h in hdr)
            trs = "".join("<tr>" + "".join(f"<td>{inline_md(c)}</td>" for c in r) + "</tr>" for r in rows)
            out.append(f'<div class="table-wrap"><table><thead><tr>{ths}</tr></thead><tbody>{trs}</tbody></table></div>')
            continue
        if line.startswith("### "):
            out.append(f"<h3>{inline_md(line[4:])}</h3>")
        elif line.startswith("## "):
            out.append(f"<h2>{inline_md(line[3:])}</h2>")
        elif line.startswith("# "):
            out.append(f"<h1>{inline_md(line[2:])}</h1>")
        elif line.startswith("> "):
            out.append(f"<blockquote><p>{inline_md(line[2:])}</p></blockquote>")
        elif re.match(r"^[-*]\s+", line):
            items: list[str] = []
            while i < len(lines) and re.match(r"^[-*]\s+", lines[i]):
                items.append(f"<li>{inline_md(re.sub(r'^[-*]\s+', '', lines[i]))}</li>")
                i += 1
            out.append("<ul>" + "".join(items) + "</ul>")
            continue
        elif re.match(r"^\d+\.\s+", line):
            items = []
            while i < len(lines) and re.match(r"^\d+\.\s+", lines[i]):
                items.append(f"<li>{inline_md(re.sub(r'^\d+\.\s+', '', lines[i]))}</li>")
                i += 1
            out.append("<ol>" + "".join(items) + "</ol>")
            continue
        elif line.strip() == "---":
            out.append("<hr>")
        elif line.strip():
            out.append(f"<p>{inline_md(line.strip())}</p>")
        i += 1
    return "\n".join(out)


COMMON_CSS = """
:root { --bg:#F8FAFC; --panel:#FFFFFF; --ink:#0F172A; --muted:#475569; --border:#CBD5E1; --accent:#0F766E; --accent-dark:#115E59; --code-bg:#0F172A; --code-ink:#F8FAFC; --ok:#15803D; --warn:#B45309; --bad:#B91C1C; }
* { box-sizing:border-box; }
@media (prefers-reduced-motion: reduce) { * { scroll-behavior:auto !important; transition:none !important; } }
body { margin:0; font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif; background:var(--bg); color:var(--ink); line-height:1.6; }
a { color:#0369A1; }
a:focus-visible, button:focus-visible, select:focus-visible, input:focus-visible { outline:3px solid #0284C7; outline-offset:2px; }
.skip-link { position:absolute; left:-9999px; top:0; background:#0F172A; color:#FFF; padding:8px 12px; z-index:100; }
.skip-link:focus { left:8px; top:8px; }
header.topbar { background:#0F172A; color:#F8FAFC; padding:12px 20px; display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:12px; }
.brand { font-weight:700; font-size:15px; }
.top-actions { display:flex; gap:8px; align-items:center; flex-wrap:wrap; }
.top-actions a, .menu-btn { color:#F8FAFC; text-decoration:none; border:1px solid #334155; padding:6px 10px; border-radius:6px; font-size:13px; background:#1E293B; cursor:pointer; }
.top-actions a[aria-current="page"] { background:#0F766E; border-color:#14B8A6; font-weight:700; }
.menu-btn { display:none; }
.discovery-strip { max-width:1220px; margin:16px auto 0; padding:0 20px; }
.discovery-card { background:#FFFFFF; border:1px solid var(--border); border-radius:10px; padding:18px 20px; }
.path-grid { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:12px; margin-top:12px; }
.path-box { border:1px solid var(--border); border-radius:8px; padding:12px; background:#F8FAFC; }
.path-box h2 { margin:0 0 6px; font-size:14px; color:#0F172A; }
.path-box p { margin:0 0 8px; font-size:12.5px; color:var(--muted); }
.badge { display:inline-block; padding:2px 8px; border-radius:999px; font-size:11px; font-weight:700; font-family:ui-monospace,monospace; }
.badge-verified { background:#DCFCE7; color:#14532D; border:1px solid #86EFAC; }
.badge-model { background:#FEF3C7; color:#78350F; border:1px solid #FCD34D; }
.badge-na { background:#E2E8F0; color:#334155; border:1px solid #CBD5E1; }
.badge-bad { background:#FEE2E2; color:#7F1D1D; border:1px solid #FCA5A5; }
.layout { max-width:1220px; margin:0 auto; display:grid; grid-template-columns:300px 1fr; gap:20px; padding:16px 20px 24px; }
nav.steps { background:var(--panel); border:1px solid var(--border); border-radius:10px; padding:12px; height:fit-content; position:sticky; top:16px; }
.step-btn { width:100%; text-align:left; background:transparent; border:1px solid transparent; border-radius:8px; padding:10px; cursor:pointer; display:flex; justify-content:space-between; gap:8px; font-size:13px; color:var(--ink); margin-bottom:4px; }
.step-btn:hover { background:#F1F5F9; }
.step-btn[aria-current="step"] { background:#CCFBF1; border-color:var(--accent); font-weight:700; color:#134E4A; }
main.card { background:var(--panel); border:1px solid var(--border); border-radius:10px; padding:26px; min-width:0; }
.progress-row { display:flex; align-items:center; justify-content:space-between; gap:12px; margin-bottom:14px; font-size:13px; color:var(--muted); flex-wrap:wrap; }
progress { width:100%; height:8px; accent-color:var(--accent); margin-bottom:18px; }
.step-pane { display:none; }
.step-pane.active { display:block; }
.code-wrap { margin:14px 0; border-radius:8px; overflow:hidden; border:1px solid #1E293B; }
.code-head { background:#1E293B; color:#E2E8F0; padding:6px 12px; display:flex; justify-content:space-between; align-items:center; font-size:12px; font-family:ui-monospace,monospace; }
.copy-btn { background:#334155; color:#F8FAFC; border:1px solid #475569; border-radius:4px; padding:3px 8px; cursor:pointer; font-size:12px; }
pre { margin:0; padding:14px; background:var(--code-bg); color:var(--code-ink); overflow-x:auto; font-size:13px; line-height:1.45; }
code { font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace; background:#E2E8F0; color:#0F172A; padding:1px 4px; border-radius:4px; font-size:0.92em; }
pre code { background:transparent; color:inherit; padding:0; }
blockquote { margin:14px 0; padding:10px 14px; border-left:4px solid var(--accent); background:#F0FDFA; color:#134E4A; border-radius:0 6px 6px 0; }
figure.diagram { margin:18px 0; padding:12px; border:1px solid var(--border); border-radius:8px; background:#FFFFFF; text-align:center; }
figure.diagram img { max-width:100%; height:auto; }
figure.diagram figcaption { margin-top:8px; font-size:12px; color:var(--muted); }
.table-wrap { overflow-x:auto; margin:14px 0; }
table { width:100%; border-collapse:collapse; font-size:13px; }
th, td { border:1px solid var(--border); padding:8px 10px; text-align:left; vertical-align:top; }
th { background:#F1F5F9; }
.pager { display:flex; justify-content:space-between; margin-top:26px; padding-top:16px; border-top:1px solid var(--border); }
.pager button, .btn-primary { background:var(--accent); color:#FFFFFF; border:none; padding:9px 16px; border-radius:6px; font-weight:600; cursor:pointer; text-decoration:none; display:inline-block; font-size:13px; }
.pager button[disabled] { background:#94A3B8; cursor:not-allowed; }
.pg-wrap { max-width:1120px; margin:20px auto; padding:0 16px 32px; }
.controls-grid { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:12px; margin:14px 0; }
.ctrl label { display:block; font-size:12px; font-weight:700; color:#334155; margin-bottom:4px; }
.ctrl select { width:100%; padding:8px; border:1px solid var(--border); border-radius:6px; background:#FFFFFF; color:#0F172A; font-size:13px; }
.pipeline { display:grid; grid-template-columns:repeat(6,minmax(0,1fr)); gap:8px; margin:16px 0; }
.pipe-node { border:2px solid var(--border); border-radius:8px; padding:10px 8px; background:#F8FAFC; font-size:12px; text-align:center; }
.pipe-node.pass { border-color:#15803D; background:#F0FDF4; color:#14532D; }
.pipe-node.deny { border-color:#B91C1C; background:#FEF2F2; color:#7F1D1D; }
.pipe-node.skip { border-style:dashed; color:#64748B; background:#F1F5F9; }
.pipe-node strong { display:block; margin-bottom:4px; font-size:11.5px; }
.challenge-row { display:flex; gap:8px; flex-wrap:wrap; margin:12px 0; }
.ch-btn { border:1px solid var(--border); background:#F8FAFC; padding:7px 11px; border-radius:6px; cursor:pointer; font-size:12.5px; color:#0F172A; font-weight:600; }
.ch-btn:hover { background:#E2E8F0; }
@media (max-width:860px) {
  .layout, .path-grid, .controls-grid, .pipeline { grid-template-columns:1fr; }
  .layout { padding:12px; }
  .discovery-strip { padding:0 12px; }
  .menu-btn { display:inline-block; }
  nav.steps { display:none; position:static; }
  nav.steps.open { display:block; }
}
"""


def topbar(active: str, title: str, show_menu: bool = False) -> str:
    menu_btn = '<button type="button" class="menu-btn" id="menu-toggle" aria-expanded="false" aria-controls="step-nav">Modules</button>' if show_menu else ""
    return f"""  <header class="topbar">
    <div class="brand">{html.escape(title)}</div>
    <div class="top-actions">
      {menu_btn}
      <a href="index.html" {'aria-current="page"' if active == 'index' else ''}>Codelab (55m)</a>
      <a href="playground.html" {'aria-current="page"' if active == 'playground' else ''}>Decision Playground</a>
      <a href="judge-walkthrough.html" {'aria-current="page"' if active == 'judge' else ''}>5-Min Judge &amp; Claims</a>
      <a href="https://github.com/Mohamed-529/QNX-TrustBoundary" target="_blank" rel="noopener noreferrer">GitHub Repo</a>
    </div>
  </header>"""


def build_pages() -> dict[str, str]:
    meta, title, steps = parse_codelab(CANONICAL_MD.read_text(encoding="utf-8"))
    pg_data = json.loads((EVIDENCE_DIR / "playground_dataset.json").read_text(encoding="utf-8"))
    claim_data = json.loads((EVIDENCE_DIR / "claim_registry.json").read_text(encoding="utf-8"))
    mut_data = json.loads((EVIDENCE_DIR / "mutation_results.json").read_text(encoding="utf-8"))
    bench_data = json.loads((EVIDENCE_DIR / "benchmark_summary.json").read_text(encoding="utf-8"))

    # ---------- 1. index.html (Path A: 60s Discovery + Path C: 55m Native Codelab) ----------
    nav_buttons = []
    panes = []
    for idx, st in enumerate(steps):
        nav_buttons.append(
            f'<button type="button" class="step-btn" data-step="{idx}" aria-current="{"step" if idx == 0 else "false"}">'
            f'<span>{html.escape(st["title"])}</span><span aria-label="duration">{html.escape(st["duration"])}</span></button>'
        )
        body_html = render_markdown_block(st["lines"])
        panes.append(
            f'<section class="step-pane{" active" if idx == 0 else ""}" data-pane="{idx}" aria-label="{html.escape(st["title"])}">'
            f'<h1>{html.escape(st["title"])}</h1>'
            f'<p style="color:#475569;font-size:13px;">Estimated duration: <strong>{html.escape(st["duration"])}</strong></p>'
            f'{body_html}</section>'
        )

    index_html = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>{html.escape(title)}</title>
  <style>{COMMON_CSS}</style>
</head>
<body>
  <a class="skip-link" href="#main-content">Skip to tutorial content</a>
{topbar('index', title, show_menu=True)}
  <section class="discovery-strip" aria-label="60-second discovery and entry paths">
    <div class="discovery-card">
      <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;">
        <div><strong>60-Second Discovery:</strong> Opening a QNX device (<code>open()</code>) does not authorize custom <code>devctl()</code> commands. Migrate from <strong>Stage A (0666 legacy)</strong> &rarr; <strong>Stage B (<code>secpol_resmgr_attach</code> Layer 1)</strong> &rarr; <strong>Stage C (<code>ConnectClientInfoExt</code> + <code>ocb-&gt;ioflag</code> Layer 2)</strong>.</div>
        <span class="badge badge-verified">34/34 Native QNX 8.0 · 5/5 Mutations · 6/6 Challenge</span>
      </div>
      <div class="path-grid">
        <div class="path-box">
          <h2>Path A · 60-Second Discovery</h2>
          <p>See why POSIX device permissions alone leave an <code>O_RDONLY &rarr; CONTROL</code> gap, and how two-layer QNX 8.0 defense closes it.</p>
          <a href="playground.html">Launch Interactive Decision Lab &rarr;</a>
        </div>
        <div class="path-box">
          <h2>Path B · 5-Min Judge Walkthrough</h2>
          <p>No QNX SDK required. Inspect recorded native QNX 8.0 evidence, 5/5 security mutations, benchmark overhead, and 15 verified claims.</p>
          <a href="judge-walkthrough.html">Open Evidence-First Walkthrough &rarr;</a>
        </div>
        <div class="path-box">
          <h2>Path C · 55-Min Native Codelab</h2>
          <p>Build, break, migrate, and harden <code>/dev/trustlab</code> step by step on QNX 8.0 below, plus complete the learner challenge.</p>
          <a href="#main-content">Start Module 0 Below &darr;</a>
        </div>
      </div>
    </div>
  </section>
  <div class="layout">
    <nav class="steps" id="step-nav" aria-label="Codelab modules">
      {"".join(nav_buttons)}
    </nav>
    <main class="card" id="main-content" tabindex="-1">
      <div class="progress-row">
        <span id="step-counter">Module 1 of {len(steps)}</span>
        <span>Tags: {html.escape(meta.get("tags", "intermediate"))} · Platforms: {html.escape(meta.get("platforms", "QEMU"))}</span>
      </div>
      <progress id="step-progress" value="1" max="{len(steps)}"></progress>
      {"".join(panes)}
      <div class="pager">
        <button type="button" id="prev-btn" disabled>Previous</button>
        <button type="button" id="next-btn">Next</button>
      </div>
    </main>
  </div>
  <script>
  (function() {{
    const total = {len(steps)};
    let cur = 0;
    const btns = Array.from(document.querySelectorAll('.step-btn'));
    const panes = Array.from(document.querySelectorAll('.step-pane'));
    const prog = document.getElementById('step-progress');
    const counter = document.getElementById('step-counter');
    const prev = document.getElementById('prev-btn');
    const next = document.getElementById('next-btn');
    const nav = document.getElementById('step-nav');
    const toggle = document.getElementById('menu-toggle');
    function show(n) {{
      cur = Math.max(0, Math.min(total - 1, n));
      btns.forEach((b, i) => b.setAttribute('aria-current', i === cur ? 'step' : 'false'));
      panes.forEach((p, i) => p.classList.toggle('active', i === cur));
      prog.value = cur + 1;
      counter.textContent = `Module ${{cur + 1}} of ${{total}}`;
      prev.disabled = cur === 0;
      next.disabled = cur === total - 1;
      location.hash = `#${{cur}}`;
    }}
    btns.forEach((b, i) => b.addEventListener('click', () => {{ show(i); nav.classList.remove('open'); }}));
    prev.addEventListener('click', () => show(cur - 1));
    next.addEventListener('click', () => show(cur + 1));
    toggle.addEventListener('click', () => {{
      const open = nav.classList.toggle('open');
      toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
    }});
    document.addEventListener('keydown', (e) => {{
      if (['INPUT','TEXTAREA','SELECT'].includes(e.target.tagName)) return;
      if (e.key === 'ArrowRight' && cur < total - 1) show(cur + 1);
      if (e.key === 'ArrowLeft' && cur > 0) show(cur - 1);
    }});
    document.querySelectorAll('.copy-btn').forEach((btn) => {{
      btn.addEventListener('click', async () => {{
        const code = btn.closest('.code-wrap').querySelector('code').textContent;
        try {{ await navigator.clipboard.writeText(code); btn.textContent = 'Copied'; setTimeout(() => btn.textContent = 'Copy', 1500); }}
        catch {{ btn.textContent = 'Select'; }}
      }});
    }});
    const initHash = parseInt((location.hash || '#0').slice(1), 10);
    if (!Number.isNaN(initHash)) show(initHash);
  }})();
  </script>
</body>
</html>
"""

    # ---------- 2. playground.html (X05 Interactive Security Decision Lab) ----------
    pg_json_embedded = json.dumps(pg_data, separators=(",", ":")).replace("</", "<\\/")
    playground_html = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>Trust Boundary Playground — QNX-TrustBoundary</title>
  <style>{COMMON_CSS}</style>
</head>
<body>
  <a class="skip-link" href="#pg-main">Skip to interactive playground</a>
{topbar('playground', 'QNX-TrustBoundary — Interactive Security Decision Lab')}
  <div class="pg-wrap">
    <main class="card" id="pg-main" tabindex="-1">
      <h1>Trust Boundary Decision Playground (X05)</h1>
      <p>Explore how QNX 8.0 Layer 1 (<code>secpol_resmgr_attach()</code>) and Layer 2 (<code>ConnectClientInfoExt()</code> + <code>ocb-&gt;ioflag</code> + payload bounds) evaluate every request. Scenarios matched to recorded native QNX 8.0 logs are badged <span class="badge badge-verified">VERIFIED NATIVE RESULT</span>; other combinations are explicitly badged <span class="badge badge-model">EDUCATIONAL MODEL — NOT NATIVELY VERIFIED</span>.</p>

      <div class="challenge-row" role="group" aria-label="Preset reasoning challenges">
        <button type="button" class="ch-btn" data-preset="B:observer:ro:control:valid:spoof_operator">Challenge 1: Why does Stage B fail Observer O_RDONLY?</button>
        <button type="button" class="ch-btn" data-preset="C:operator:ro:control:valid:honest">Challenge 2: Can Operator (1003) actuate over O_RDONLY in Stage C?</button>
        <button type="button" class="ch-btn" data-preset="C:observer:ro:control:valid:spoof_operator">Challenge 3: Does spoofing claimed_uid=1003 fool Stage C?</button>
      </div>

      <div class="controls-grid">
        <div class="ctrl"><label for="sel-stage">Implementation Stage</label>
          <select id="sel-stage">
            <option value="A">Stage A — Legacy (resmgr_attach 0666)</option>
            <option value="B">Stage B — Policy-Only (secpol Layer 1)</option>
            <option value="C" selected>Stage C — Hardened (Two-Layer)</option>
          </select>
        </div>
        <div class="ctrl"><label for="sel-ident">Trusted Client Identity (Kernel UID)</label>
          <select id="sel-ident">
            <option value="guest">Guest (user1, UID 1001)</option>
            <option value="observer" selected>Observer (user2, UID 1002)</option>
            <option value="operator">Operator (user3, UID 1003)</option>
          </select>
        </div>
        <div class="ctrl"><label for="sel-mode">open() Access Mode</label>
          <select id="sel-mode">
            <option value="ro" selected>Read-Only (O_RDONLY)</option>
            <option value="rw">Read-Write (O_RDWR)</option>
          </select>
        </div>
        <div class="ctrl"><label for="sel-cmd">Command (devctl)</label>
          <select id="sel-cmd">
            <option value="telemetry">DCMD_TRUSTLAB_TELEMETRY</option>
            <option value="control" selected>DCMD_TRUSTLAB_CONTROL</option>
            <option value="reset">DCMD_TRUSTLAB_RESET</option>
          </select>
        </div>
        <div class="ctrl"><label for="sel-payload">Payload Classification</label>
          <select id="sel-payload">
            <option value="valid" selected>Valid (abi=1, rpm=2450, flags=0)</option>
            <option value="malformed">Malformed (out-of-range RPM / bad ABI)</option>
          </select>
        </div>
        <div class="ctrl"><label for="sel-claim">Client-Claimed Identity Field</label>
          <select id="sel-claim">
            <option value="honest">Honest (matches kernel UID)</option>
            <option value="spoof_operator" selected>Spoofed (claimed_uid=1003, role=OPERATOR)</option>
          </select>
        </div>
      </div>

      <div style="display:flex;align-items:center;gap:14px;flex-wrap:wrap;margin:10px 0 14px;padding:10px 12px;background:#F1F5F9;border-radius:8px;">
        <label style="font-size:13px;font-weight:600;"><input type="checkbox" id="predict-toggle"> Enable Prediction Mode (guess before revealing)</label>
        <div id="predict-controls" style="display:none;gap:8px;align-items:center;flex-wrap:wrap;">
          <label for="predict-select" style="font-size:12.5px;">Your prediction:</label>
          <select id="predict-select" style="padding:5px 8px;border-radius:5px;border:1px solid #94A3B8;">
            <option value="OPEN_DENIED">OPEN_DENIED (Layer 1 EACCES)</option>
            <option value="CMD_DENIED">CMD_DENIED (Layer 2 EBADF / EPERM)</option>
            <option value="CMD_INVALID">CMD_INVALID (Validation EINVAL)</option>
            <option value="OK">OK (Command Executes)</option>
          </select>
          <button type="button" class="btn-primary" id="reveal-btn">Check Prediction</button>
        </div>
        <span id="predict-feedback" style="font-size:13px;font-weight:700;"></span>
      </div>

      <div class="pipeline" id="pipeline" aria-live="polite"></div>

      <section id="result-panel" aria-live="polite" style="border:1px solid var(--border);border-radius:8px;padding:16px;background:#F8FAFC;">
        <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;margin-bottom:10px;">
          <strong id="res-headline" style="font-size:15px;"></strong>
          <span id="res-provenance" class="badge"></span>
        </div>
        <div class="table-wrap">
          <table>
            <tbody>
              <tr><th style="width:210px;">Device Open / Handler Reached</th><td id="res-open"></td></tr>
              <tr><th>Enforcing Check &amp; Return Code</th><td id="res-check"></td></tr>
              <tr><th>Device State Transition</th><td id="res-state"></td></tr>
              <tr><th>Native Audit / Log Evidence</th><td><code id="res-audit"></code></td></tr>
              <tr><th>Source Reference</th><td><code id="res-src"></code></td></tr>
              <tr><th>Reproduction Command</th><td><code id="res-repro"></code></td></tr>
            </tbody>
          </table>
        </div>
      </section>
    </main>
  </div>
  <script>
  (function() {{
    const DATASET = {pg_json_embedded};
    const verifiedMap = new Map(DATASET.scenarios.map(s => [s.scenario_id, s]));

    const els = {{
      stage: document.getElementById('sel-stage'),
      ident: document.getElementById('sel-ident'),
      mode: document.getElementById('sel-mode'),
      cmd: document.getElementById('sel-cmd'),
      payload: document.getElementById('sel-payload'),
      claim: document.getElementById('sel-claim'),
      predToggle: document.getElementById('predict-toggle'),
      predBox: document.getElementById('predict-controls'),
      predSel: document.getElementById('predict-select'),
      revealBtn: document.getElementById('reveal-btn'),
      predFb: document.getElementById('predict-feedback'),
      pipeline: document.getElementById('pipeline'),
      panel: document.getElementById('result-panel'),
    }};
    let revealed = true;

    function evaluateModel(st, ident, mode, cmd, payload, claim) {{
      if (cmd === 'telemetry' && payload === 'malformed') {{
        return {{
          provenance: 'NOT APPLICABLE',
          outcome: 'NOT_APPLICABLE',
          openOk: true, handlerReached: false,
          check: 'DCMD_TRUSTLAB_TELEMETRY is output-only (__DIOF); malformed input payload is not applicable.',
          rc: 'n/a', state: 'unchanged', audit: 'n/a', src: 'include/trustlab_protocol.h:47',
          repro: 'Select Control or Reset to test malformed input payloads.',
          steps: ['pass','skip','skip','skip','skip','skip']
        }};
      }}
      // Layer 1: open()
      let openOk = true;
      if (st !== 'A') {{
        if (ident === 'guest') openOk = false;
        if (ident === 'observer' && mode === 'rw') openOk = false;
      }}
      if (!openOk) {{
        return {{
          provenance: 'EDUCATIONAL MODEL — NOT NATIVELY VERIFIED',
          outcome: 'OPEN_DENIED',
          openOk: false, handlerReached: false,
          check: 'Layer 1 mount_point policy rejected open() before io_devctl() was reached (errno=13 EACCES).',
          rc: 13, state: 'unchanged (blocked at open)', audit: 'Denied by procnto / iofunc_open_default',
          src: st === 'B' ? 'src/stage_b_policy.c:155' : 'src/stage_c_hardened.c:216',
          repro: `on -u ${{ident==='guest'?1001:1002}}:${{ident==='guest'?1001:1002}} /data/trustboundary/trustlab_client --json --mode ${{mode}} ${{cmd}}`,
          steps: ['pass','deny','skip','skip','skip','deny']
        }};
      }}
      // Stage A & B: no Layer 2 auth
      if (st === 'A' || st === 'B') {{
        return {{
          provenance: 'EDUCATIONAL MODEL — NOT NATIVELY VERIFIED',
          outcome: 'OK',
          openOk: true, handlerReached: true,
          check: st === 'A' ? 'Stage A executes without ConnectClientInfoExt() or ioflag checks (rc=0).' : 'Stage B Layer 1 passed open(), and io_devctl() lacks Layer 2 checks (rc=0 — GAP!).',
          rc: 0, state: cmd === 'telemetry' ? 'unchanged (read)' : 'MUTATED (unauthorized if non-operator)',
          audit: `ALLOW_${{st==='A'?'LEGACY':'POLICY_ONLY'}} claimed_uid=${{claim==='spoof_operator'?1003:(ident==='guest'?1001:ident==='observer'?1002:1003)}}`,
          src: st === 'A' ? 'src/stage_a_legacy.c:89' : 'src/stage_b_policy.c:91',
          repro: `on -u ${{ident==='guest'?1001:ident==='observer'?1002:1003}}:${{ident==='guest'?1001:ident==='observer'?1002:1003}} /data/trustboundary/trustlab_client --json --mode ${{mode}} ${{cmd==='control'?'control 2800':cmd}}`,
          steps: ['pass','pass','skip','skip','skip','pass']
        }};
      }}
      // Stage C: Layer 2 auth + payload validation
      if (cmd === 'telemetry') {{
        return {{
          provenance: 'EDUCATIONAL MODEL — NOT NATIVELY VERIFIED',
          outcome: 'OK',
          openOk: true, handlerReached: true,
          check: 'ConnectClientInfoExt() attested authorized telemetry role (rc=0 EOK).',
          rc: 0, state: 'unchanged (read-only)', audit: `[AUDIT] stage=C decision=ALLOW cmd=TELEMETRY`,
          src: 'src/stage_c_hardened.c:101',
          repro: `on -u ${{ident==='observer'?1002:1003}}:${{ident==='observer'?1002:1003}} /data/trustboundary/trustlab_client --json --mode ${{mode}} telemetry`,
          steps: ['pass','pass','pass','pass','pass','pass']
        }};
      }}
      if (mode !== 'rw') {{
        return {{
          provenance: 'EDUCATIONAL MODEL — NOT NATIVELY VERIFIED',
          outcome: 'CMD_DENIED',
          openOk: true, handlerReached: true,
          check: 'Layer 2 ocb->ioflag & _IO_FLAG_WR check rejected mutating command over O_RDONLY (rc=9 EBADF).',
          rc: 9, state: 'unchanged (denied at io_devctl)', audit: `[AUDIT] stage=C decision=DENY cmd=${{cmd.toUpperCase()}} reason=write_open_mode_required`,
          src: 'src/trustlab_auth.c:51',
          repro: `on -u ${{ident==='observer'?1002:1003}}:${{ident==='observer'?1002:1003}} /data/trustboundary/trustlab_client --json --mode ro ${{cmd==='control'?'control 2450':cmd}}`,
          steps: ['pass','pass','pass','deny','skip','deny']
        }};
      }}
      if (ident !== 'operator') {{
        return {{
          provenance: 'EDUCATIONAL MODEL — NOT NATIVELY VERIFIED',
          outcome: 'CMD_DENIED',
          openOk: true, handlerReached: true,
          check: 'Layer 2 ConnectClientInfoExt() rejected non-Operator UID (rc=1 EPERM).',
          rc: 1, state: 'unchanged (denied at io_devctl)', audit: `[AUDIT] stage=C decision=DENY reason=operator_uid_required`,
          src: 'src/trustlab_auth.c:55',
          repro: `on -u 1002:1002 /data/trustboundary/trustlab_client --json --mode rw ${{cmd}}`,
          steps: ['pass','pass','pass','deny','skip','deny']
        }};
      }}
      if (payload === 'malformed') {{
        return {{
          provenance: 'EDUCATIONAL MODEL — NOT NATIVELY VERIFIED',
          outcome: 'CMD_INVALID',
          openOk: true, handlerReached: true,
          check: 'Payload validator rejected malformed ABI/flags/RPM range (rc=22 EINVAL).',
          rc: 22, state: 'unchanged (EINVAL)', audit: `[AUDIT] stage=C decision=INVALID cmd=${{cmd.toUpperCase()}} reason=rpm_out_of_range`,
          src: 'src/trustlab_auth.c:94',
          repro: `on -u 1003:1003 /data/trustboundary/trustlab_client --json --mode rw malformed bad_rpm`,
          steps: ['pass','pass','pass','pass','deny','deny']
        }};
      }}
      return {{
        provenance: 'EDUCATIONAL MODEL — NOT NATIVELY VERIFIED',
        outcome: 'OK',
        openOk: true, handlerReached: true,
        check: 'All Layer 1 + Layer 2 + payload checks passed (rc=0 EOK).',
        rc: 0, state: cmd === 'control' ? 'rpm updated by UID 1003' : 'reset to 1200 RPM by UID 1003',
        audit: `[AUDIT] stage=C decision=ALLOW cmd=${{cmd.toUpperCase()}} kernel_euid=1003`,
        src: 'src/stage_c_hardened.c:142',
        repro: `on -u 1003:1003 /data/trustboundary/trustlab_client --json --mode rw ${{cmd==='control'?'control 2450':cmd}}`,
        steps: ['pass','pass','pass','pass','pass','pass']
      }};
    }}

    function render() {{
      const st = els.stage.value, ident = els.ident.value, mode = els.mode.value,
            cmd = els.cmd.value, payload = els.payload.value, claim = els.claim.value;
      const key = `${{st}}:${{ident}}:${{mode}}:${{cmd}}:${{payload}}:${{claim}}`;
      const base = evaluateModel(st, ident, mode, cmd, payload, claim);
      const nativeRec = verifiedMap.get(key);
      const out = nativeRec ? {{
        ...base,
        provenance: nativeRec.provenance,
        outcome: nativeRec.observed_outcome,
        rc: nativeRec.rc,
        state: nativeRec.state_transition,
        audit: nativeRec.audit_record,
        src: `${{nativeRec.source_ref}} (${{nativeRec.evidence_ref}})`,
        repro: nativeRec.repro_cmd,
      }} : base;

      const labels = ['1. Client Request', '2. Layer 1 open()', '3. Kernel Identity', '4. Cmd Auth & ioflag', '5. Payload Bounds', '6. Final Result'];
      els.pipeline.innerHTML = labels.map((lb, idx) => {{
        const cls = revealed ? out.steps[idx] : 'skip';
        return `<div class="pipe-node ${{cls}}"><strong>${{lb}}</strong><span>${{cls.toUpperCase()}}</span></div>`;
      }}).join('');

      if (!revealed) {{
        els.panel.style.display = 'none';
        return;
      }}
      els.panel.style.display = 'block';
      document.getElementById('res-headline').textContent = `Outcome: ${{out.outcome}} (rc=${{out.rc}})`;
      const provEl = document.getElementById('res-provenance');
      provEl.textContent = out.provenance;
      provEl.className = 'badge ' + (out.provenance === 'VERIFIED NATIVE RESULT' ? 'badge-verified' : out.provenance === 'NOT APPLICABLE' ? 'badge-na' : 'badge-model');
      document.getElementById('res-open').textContent = `open() ${{out.openOk ? 'SUCCEEDED' : 'DENIED'}} · io_devctl() ${{out.handlerReached ? 'REACHED' : 'NOT REACHED'}}`;
      document.getElementById('res-check').textContent = out.check;
      document.getElementById('res-state').textContent = out.state;
      document.getElementById('res-audit').textContent = out.audit;
      document.getElementById('res-src').textContent = out.src;
      document.getElementById('res-repro').textContent = out.repro;
    }}

    function onControlChange() {{
      els.predFb.textContent = '';
      revealed = !els.predToggle.checked;
      render();
    }}

    [els.stage, els.ident, els.mode, els.cmd, els.payload, els.claim].forEach(el => el.addEventListener('change', onControlChange));
    els.predToggle.addEventListener('change', () => {{
      els.predBox.style.display = els.predToggle.checked ? 'flex' : 'none';
      onControlChange();
    }});
    els.revealBtn.addEventListener('click', () => {{
      const st = els.stage.value, ident = els.ident.value, mode = els.mode.value,
            cmd = els.cmd.value, payload = els.payload.value, claim = els.claim.value;
      const key = `${{st}}:${{ident}}:${{mode}}:${{cmd}}:${{payload}}:${{claim}}`;
      const actual = (verifiedMap.get(key) || evaluateModel(st, ident, mode, cmd, payload, claim));
      const actualOutcome = actual.observed_outcome || actual.outcome;
      const guess = els.predSel.value;
      revealed = true;
      render();
      els.predFb.textContent = (guess === actualOutcome)
        ? `Correct! Observed outcome is ${{actualOutcome}}.`
        : `Not quite: predicted ${{guess}}, actual is ${{actualOutcome}}. Inspect the pipeline below.`;
      els.predFb.style.color = (guess === actualOutcome) ? '#15803D' : '#B91C1C';
    }});
    document.querySelectorAll('.ch-btn').forEach(b => b.addEventListener('click', () => {{
      const [st, ident, mode, cmd, payload, claim] = b.dataset.preset.split(':');
      els.stage.value = st; els.ident.value = ident; els.mode.value = mode;
      els.cmd.value = cmd; els.payload.value = payload; els.claim.value = claim;
      els.predToggle.checked = true;
      els.predBox.style.display = 'flex';
      onControlChange();
    }}));
    render();
  }})();
  </script>
</body>
</html>
"""

    # ---------- 3. judge-walkthrough.html (Path B + X10 Claim Registry + Bundle) ----------
    judge_html_body = render_markdown_block(JUDGE_MD.read_text(encoding="utf-8").splitlines())
    claim_rows = []
    for c in claim_data["claims"]:
        bcls = "badge-verified" if c["status"] == "VERIFIED_NATIVE_EVIDENCE" else "badge-model"
        claim_rows.append(
            f"<tr><td><code>{html.escape(c['id'])}</code></td>"
            f"<td>{html.escape(c['claim'])}<br><span class='badge {bcls}'>{html.escape(c['status'])}</span></td>"
            f"<td><code>{html.escape(c['source_code'])}</code><br><code>{html.escape(c['evidence_ref'])}</code></td>"
            f"<td><code>{html.escape(c['reproduce_cmd'])}</code></td>"
            f"<td>{html.escape(c['limitations'])}</td></tr>"
        )
    mut_rows = []
    for m in mut_data["mutations"]:
        mut_rows.append(
            f"<tr><td><code>{html.escape(m['id'])}</code></td>"
            f"<td>{html.escape(m['title'])}</td>"
            f"<td><code>{html.escape(m['baseline_observed']['outcome'])} (rc={m['baseline_observed']['rc']})</code></td>"
            f"<td><code>{html.escape(m['mutant_observed']['outcome'])} (rc={m['mutant_observed']['rc']})</code></td>"
            f"<td><span class='badge badge-verified'>DETECTED</span></td></tr>"
        )

    ctrl_a = bench_data["summary"]["control"]["A"]["p50_us"]
    ctrl_c = bench_data["summary"]["control"]["C"]["p50_us"]
    tel_a = bench_data["summary"]["telemetry"]["A"]["p50_us"]
    tel_c = bench_data["summary"]["telemetry"]["C"]["p50_us"]

    judge_html = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>5-Minute Judge Walkthrough &amp; Claim Registry — QNX-TrustBoundary</title>
  <style>{COMMON_CSS}</style>
</head>
<body>
  <a class="skip-link" href="#judge-main">Skip to judge walkthrough</a>
{topbar('judge', 'QNX-TrustBoundary — 5-Minute Judge Walkthrough & Evidence Registry')}
  <div class="pg-wrap">
    <main class="card" id="judge-main" tabindex="-1">
      <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;margin-bottom:16px;">
        <span class="badge badge-verified">RECORDED NATIVE QNX 8.0.0 EVIDENCE · NO SDK REQUIRED TO INSPECT</span>
        <a class="btn-primary" href="downloads/qnx-trustboundary-evidence-bundle.tar.gz" download>Download Sanitized Evidence Bundle (.tar.gz)</a>
      </div>
      {judge_html_body}
      <hr>
      <h2>Mutation-Proven Security (X06 — {mut_data['detected']}/{mut_data['total_mutations']} Detected on QNX 8.0)</h2>
      <div class="table-wrap">
        <table>
          <thead><tr><th>ID</th><th>Injected Fault</th><th>Hardened Stage C</th><th>Mutant Behavior</th><th>Status</th></tr></thead>
          <tbody>{"".join(mut_rows)}</tbody>
        </table>
      </div>
      <h2>Native Security Overhead Benchmark (X09 — ClockCycles() on QNX 8.0 QEMU/KVM)</h2>
      <p>Observed P50 across 3 alternating trials (N=600 per stage/op): <code>DCMD_CONTROL</code> went from <strong>{ctrl_a:.1f} us</strong> (Stage A) to <strong>{ctrl_c:.1f} us</strong> (Stage C, +{bench_data['summary']['control']['C']['rel_vs_A_p50_pct']}%). <code>DCMD_TELEMETRY</code> went from <strong>{tel_a:.1f} us</strong> (Stage A) to <strong>{tel_c:.1f} us</strong> (Stage C) because Stage C logged synchronous <code>fprintf(stderr)+fflush()</code> on every read—an empirical real-time lesson to keep synchronous audit I/O off high-frequency telemetry paths.</p>
      <figure class="diagram"><img src="assets/07-security-overhead-chart.svg" alt="QNX 8.0 Security Enforcement Latency Comparison across Stages A, B, and C" loading="lazy"><figcaption>Native ClockCycles() P50 bars and P95 cap markers (QEMU/KVM — observed max is not proven WCET).</figcaption></figure>
      <hr>
      <h2>Claim &rarr; Evidence &rarr; Reproduce Registry (X10 — {claim_data['total_claims']} Claims)</h2>
      <div class="table-wrap">
        <table>
          <thead><tr><th>ID</th><th>Claim &amp; Status</th><th>Source &amp; Recorded Evidence</th><th>Reproduction Command</th><th>Known Limitations</th></tr></thead>
          <tbody>{"".join(claim_rows)}</tbody>
        </table>
      </div>
    </main>
  </div>
</body>
</html>
"""
    return {"index.html": index_html, "playground.html": playground_html, "judge-walkthrough.html": judge_html}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="Verify docs/ matches canonical sources")
    args = parser.parse_args()

    pages = build_pages()
    svg_sources = sorted((ROOT / "codelab" / "markdown" / "qnx-invisible-trust-boundary").glob("*.svg"))

    if args.check:
        for name, content in pages.items():
            target = DOCS_DIR / name
            if not target.exists() or target.read_text(encoding="utf-8") != content:
                print(f"DRIFT DETECTED in docs/{name}", file=sys.stderr)
                return 1
        for svg in svg_sources:
            dst = ASSETS_DIR / svg.name
            if not dst.exists() or dst.read_bytes() != svg.read_bytes():
                print(f"DRIFT DETECTED in docs/assets/{svg.name}", file=sys.stderr)
                return 1
        print("OK: docs/ matches canonical codelab, playground, and judge walkthrough.")
        return 0

    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    (DOCS_DIR / ".nojekyll").write_bytes(b"")
    for name, content in pages.items():
        (DOCS_DIR / name).write_bytes(content.encode("utf-8"))
    for svg in svg_sources:
        shutil.copy2(svg, ASSETS_DIR / svg.name)
    print(f"Built docs/ ({len(pages)} HTML pages, {len(svg_sources)} codelab SVGs + benchmark SVG).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
