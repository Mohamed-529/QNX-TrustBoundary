#!/usr/bin/env python3
"""Deterministic static site generator — Stripe Docs + Cloudflare Security UI (zero external CDNs)."""
from __future__ import annotations

import argparse
import html
import json
import pathlib
import re
import shutil
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from site_design import (  # noqa: E402
    DESIGN_CSS,
    HERO_ARCH_SVG,
    MODULE_META,
    RELEASE_URL,
    REPO_URL,
    UPSTREAM_PR_URL,
    render_topbar,
)

CANONICAL_MD = ROOT / "codelab" / "markdown" / "qnx-invisible-trust-boundary" / "qnx-invisible-trust-boundary.md"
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

    title = meta.get("title", "The Invisible Trust Boundary")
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


def slugify(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s or "section"


def inline_md(text: str) -> str:
    esc = html.escape(text)
    esc = re.sub(r"`([^`]+)`", r"<code>\1</code>", esc)
    esc = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", esc)
    esc = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", esc)
    esc = re.sub(
        r"!\[([^\]]*)\]\(([^)]+)\)",
        lambda m: (
            f'<figure class="diagram"><img src="assets/{html.escape(pathlib.Path(m.group(2)).name)}" '
            f'alt="{html.escape(m.group(1))}" loading="lazy"><figcaption>{html.escape(m.group(1))}</figcaption></figure>'
        ),
        esc,
    )
    esc = re.sub(
        r"\[([^\]]+)\]\(([^)]+)\)",
        r'<a href="\2" target="_blank" rel="noopener noreferrer">\1</a>',
        esc,
    )
    return esc


def highlight_code(raw: str, lang: str) -> str:
    esc = html.escape(raw)
    if lang.lower() in ("c", "h", "cpp"):
        esc = re.sub(r"(/\*[\s\S]*?\*/|//[^\n]*)", r'<span class="tok-com">\1</span>', esc)
        esc = re.sub(r'(&quot;[^&]*?&quot;)', r'<span class="tok-str">\1</span>', esc)
        esc = re.sub(
            r"\b(int|void|const|static|return|if|else|switch|case|break|default|struct|uint32_t|uint16_t|bool|true|false|size_t|uid_t|gid_t|sizeof|NULL)\b",
            r'<span class="tok-kw">\1</span>',
            esc,
        )
    elif lang.lower() in ("bash", "sh", "shell"):
        esc = re.sub(r"(^|\n)(#[^\n]*)", r'\1<span class="tok-com">\2</span>', esc)
    elif lang.lower() in ("secpol", "policy"):
        esc = re.sub(r"\b(mount_point|allow|type|secpol)\b", r'<span class="tok-kw">\1</span>', esc)
    return esc


def is_terminal_output(lang: str, raw: str) -> bool:
    low = lang.lower()
    if low in ("text", "output", "console", "log"):
        return True
    if low in ("bash", "sh") and ("STAGE_" in raw or "[AUDIT]" in raw or '"outcome"' in raw or "QNX " in raw):
        return True
    return False


def render_markdown_block(lines: list[str], step_idx: int) -> tuple[str, list[tuple[str, str]]]:
    out: list[str] = []
    headings: list[tuple[str, str]] = []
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
            raw = "\n".join(code_lines)
            term = is_terminal_output(lang, raw)
            wrap_cls = "code-wrap is-terminal" if term else "code-wrap"
            term_pill = '<span class="term-pill">Recorded Output</span>' if term else ""
            highlighted = highlight_code(raw, lang)
            out.append(
                f'<div class="{wrap_cls}"><div class="code-head">'
                f'<span class="lang-group"><span class="lang-tag">{html.escape(lang)}</span>{term_pill}</span>'
                f'<button type="button" class="copy-btn" aria-label="Copy code block">Copy</button></div>'
                f'<pre><code>{highlighted}</code></pre></div>'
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
            txt = line[4:].strip()
            hid = f"m{step_idx}-{slugify(txt)}"
            headings.append((hid, txt))
            out.append(f'<h3 id="{hid}">{inline_md(txt)}</h3>')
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
    return "\n".join(out), headings


def build_index_page(meta: dict[str, str], title: str, steps: list[dict]) -> str:
    nav_buttons: list[str] = []
    panes: list[str] = []
    rail_data: list[dict] = []

    for idx, st in enumerate(steps):
        mmeta = MODULE_META[idx] if idx < len(MODULE_META) else {"short": st["title"], "apis": [], "sources": []}
        nav_buttons.append(
            f'<button type="button" class="step-btn" data-step="{idx}" aria-current="{"step" if idx == 0 else "false"}">'
            f'<span>{html.escape(mmeta["short"])}</span>'
            f'<span class="step-dur" aria-label="duration">{html.escape(st["duration"])}</span></button>'
        )
        body_html, headings = render_markdown_block(st["lines"], idx)
        rail_data.append({
            "duration": st["duration"],
            "headings": headings,
            "apis": mmeta["apis"],
            "sources": mmeta["sources"],
        })
        panes.append(
            f'<section class="step-pane{" active" if idx == 0 else ""}" data-pane="{idx}" aria-label="{html.escape(st["title"])}">'
            f'<div class="module-kicker">MODULE {idx} OF {len(steps) - 1} &middot; {html.escape(st["duration"])}</div>'
            f'<h1>{html.escape(st["title"])}</h1>'
            f'{body_html}</section>'
        )

    rail_json = json.dumps(rail_data, separators=(",", ":")).replace("</", "<\\/")
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>The Invisible Trust Boundary — QNX 8.0 Security Codelab</title>
  <link rel="stylesheet" href="assets/trustboundary.css">
</head>
<body>
  <a class="skip-link" href="#codelab-workspace">Skip to codelab documentation</a>
{render_topbar('index', show_menu=True)}

  <!-- Hero Section -->
  <section class="hero-band" aria-label="Platform overview">
    <div class="hero-inner">
      <div>
        <div class="eyebrow"><span class="eyebrow-dot" aria-hidden="true"></span>NATIVE QNX 8.0 SECURITY LAB</div>
        <h1 class="hero-title">The Invisible Trust Boundary</h1>
        <p class="hero-tagline">Opening a device should not mean trusting every command.</p>
        <p class="hero-desc">Learn how QNX 8.0 separates <strong>Layer 1 device access</strong> (<code>secpol_resmgr_attach()</code>) from <strong>Layer 2 per-command authorization</strong> (<code>ConnectClientInfoExt()</code> + <code>ocb-&gt;ioflag</code>) by migrating a real C11 resource manager from permissive legacy code to a fail-closed, least-privilege service.</p>
        <div class="hero-actions">
          <a class="btn btn-primary" href="#codelab-workspace">Start the Codelab</a>
          <a class="btn btn-secondary" href="playground.html">Explore Interactive Playground</a>
        </div>
      </div>
      <div class="hero-visual">
        <img src="assets/00-hero-architecture.svg" alt="QNX 8.0 Two-Layer Trust Boundary Architecture showing Guest, Observer, and Operator crossing Layer 1 Device Access Boundary and Layer 2 Command Authorization Boundary to /dev/trustlab">
      </div>
    </div>
  </section>

  <!-- Three Learning Paths + Recorded Engineering Evidence Strip -->
  <section class="paths-band" aria-label="Learning paths and recorded QNX execution evidence">
    <div class="paths-inner">
      <div class="paths-grid">
        <a class="path-entry" href="playground.html">
          <div>
            <div class="path-kicker">01 &middot; 60-SECOND DISCOVERY</div>
            <h2>Inspect the Boundary Gap</h2>
            <p>See why POSIX device permissions alone leave an <code>O_RDONLY &rarr; CONTROL</code> gap and test real security decisions in the browser.</p>
          </div>
          <span class="path-cta">Open Decision Lab &rarr;</span>
        </a>
        <a class="path-entry" href="judge-walkthrough.html">
          <div>
            <div class="path-kicker">02 &middot; 5-MINUTE JUDGE WALKTHROUGH</div>
            <h2>Audit Recorded QNX Evidence</h2>
            <p>No SDK required. Review the 3-stage transformation, 5/5 mutation proofs, native overhead benchmarks, and 15 verified claims.</p>
          </div>
          <span class="path-cta">Open Evidence Registry &rarr;</span>
        </a>
        <a class="path-entry" href="#codelab-workspace">
          <div>
            <div class="path-kicker">03 &middot; 55-MINUTE NATIVE CODELAB</div>
            <h2>Build, Break, Migrate &amp; Secure</h2>
            <p>Follow all eight canonical modules on QNX SDP 8.0 to compile, exploit, harden, and verify <code>/dev/trustlab</code> end to end.</p>
          </div>
          <span class="path-cta">Jump to Module 0 &darr;</span>
        </a>
      </div>

      <div class="evidence-strip">
        <div class="evidence-metrics">
          <div class="ev-stat"><strong>34/34</strong><span>native core tests</span></div>
          <div class="ev-stat"><strong>5/5</strong><span>security mutations detected</span></div>
          <div class="ev-stat"><strong>5,400</strong><span>native timing samples</span></div>
          <div class="ev-stat"><strong>4</strong><span>industry adaptation blueprints</span></div>
        </div>
        <div class="ev-provenance">Recorded native QNX 8.0.0 (x86_64 QEMU/KVM) execution results</div>
      </div>
    </div>
  </section>

  <!-- Stripe-Style Three-Column Documentation Workspace -->
  <div class="docs-shell" id="codelab-workspace">
    <aside class="docs-left" id="step-nav" aria-label="Codelab modules">
      <div class="sidebar-label">Codelab Modules</div>
      <div class="sidebar-progress">
        <div class="sidebar-progress-meta">
          <span id="step-counter">Module 1 of {len(steps)}</span>
          <span>55 min total</span>
        </div>
        <progress id="step-progress" value="1" max="{len(steps)}"></progress>
      </div>
      <nav aria-label="Module list">
        {"".join(nav_buttons)}
      </nav>
    </aside>

    <main class="docs-center" id="main-content" tabindex="-1">
      {"".join(panes)}
      <div class="pager-bar">
        <button type="button" class="pager-btn" id="prev-btn" disabled>&larr; Previous Module</button>
        <button type="button" class="pager-btn next" id="next-btn">Next Module &rarr;</button>
      </div>
    </main>

    <aside class="docs-right" aria-label="Module context and navigation">
      <div class="rail-section">
        <div class="rail-title">On This Page</div>
        <ul class="toc-list" id="rail-toc"></ul>
      </div>
      <div class="rail-section">
        <div class="rail-title">Estimated Duration</div>
        <div id="rail-dur" style="font-family:var(--font-mono);font-size:13px;font-weight:600;color:var(--text-primary);"></div>
      </div>
      <div class="rail-section">
        <div class="rail-title">Relevant QNX APIs</div>
        <div class="api-chips" id="rail-apis"></div>
      </div>
      <div class="rail-section">
        <div class="rail-title">Source References</div>
        <ul class="source-list" id="rail-sources"></ul>
      </div>
      <div class="rail-section">
        <div class="rail-title">Module Navigation</div>
        <div class="rail-pager">
          <button type="button" id="rail-prev" disabled>&larr; Prev</button>
          <button type="button" id="rail-next">Next &rarr;</button>
        </div>
      </div>
    </aside>
  </div>

  <script>
  (function() {{
    const total = {len(steps)};
    const RAIL = {rail_json};
    let cur = 0;
    const btns = Array.from(document.querySelectorAll('.step-btn'));
    const panes = Array.from(document.querySelectorAll('.step-pane'));
    const prog = document.getElementById('step-progress');
    const counter = document.getElementById('step-counter');
    const prev = document.getElementById('prev-btn');
    const next = document.getElementById('next-btn');
    const railPrev = document.getElementById('rail-prev');
    const railNext = document.getElementById('rail-next');
    const railToc = document.getElementById('rail-toc');
    const railDur = document.getElementById('rail-dur');
    const railApis = document.getElementById('rail-apis');
    const railSources = document.getElementById('rail-sources');
    const nav = document.getElementById('step-nav');
    const toggle = document.getElementById('menu-toggle');

    function updateRail(n) {{
      const d = RAIL[n] || {{ duration: '5:00', headings: [], apis: [], sources: [] }};
      railDur.textContent = d.duration;
      railToc.innerHTML = d.headings.length
        ? d.headings.map(([id, text]) => `<li><a href="#${{id}}">${{text}}</a></li>`).join('')
        : '<li><span style="padding-left:12px;color:var(--text-secondary);">Overview</span></li>';
      railApis.innerHTML = d.apis.map(a => `<span class="api-chip">${{a}}</span>`).join('');
      railSources.innerHTML = '';
      d.sources.forEach(([lbl, url]) => {{
        const li = document.createElement('li');
        const a = document.createElement('a');
        a.setAttribute('href', url);
        a.target = '_blank';
        a.rel = 'noopener noreferrer';
        a.textContent = lbl;
        li.appendChild(a);
        railSources.appendChild(li);
      }});
    }}

    function show(n, scrollTop) {{
      cur = Math.max(0, Math.min(total - 1, n));
      btns.forEach((b, i) => b.setAttribute('aria-current', i === cur ? 'step' : 'false'));
      panes.forEach((p, i) => p.classList.toggle('active', i === cur));
      prog.value = cur + 1;
      counter.textContent = `Module ${{cur + 1}} of ${{total}}`;
      prev.disabled = railPrev.disabled = (cur === 0);
      next.disabled = railNext.disabled = (cur === total - 1);
      updateRail(cur);
      history.replaceState(null, '', `#${{cur}}`);
      if (scrollTop) {{
        document.getElementById('codelab-workspace').scrollIntoView({{ behavior: 'smooth', block: 'start' }});
      }}
    }}

    btns.forEach((b, i) => b.addEventListener('click', () => {{
      show(i, true);
      nav.classList.remove('open');
      if (toggle) toggle.setAttribute('aria-expanded', 'false');
    }}));
    [prev, railPrev].forEach(el => el.addEventListener('click', () => show(cur - 1, true)));
    [next, railNext].forEach(el => el.addEventListener('click', () => show(cur + 1, true)));
    if (toggle) {{
      toggle.addEventListener('click', () => {{
        const open = nav.classList.toggle('open');
        toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
      }});
    }}
    document.addEventListener('keydown', (e) => {{
      if (['INPUT','TEXTAREA','SELECT'].includes(e.target.tagName)) return;
      if (e.key === 'ArrowRight' && cur < total - 1) show(cur + 1, false);
      if (e.key === 'ArrowLeft' && cur > 0) show(cur - 1, false);
    }});
    document.querySelectorAll('.copy-btn').forEach((btn) => {{
      btn.addEventListener('click', async () => {{
        const code = btn.closest('.code-wrap').querySelector('code').textContent;
        try {{
          await navigator.clipboard.writeText(code);
          btn.textContent = 'Copied';
          setTimeout(() => btn.textContent = 'Copy', 1500);
        }} catch {{
          btn.textContent = 'Select';
        }}
      }});
    }});
    const initHash = parseInt((location.hash || '#0').slice(1), 10);
    show(!Number.isNaN(initHash) ? initHash : 0, false);
  }})();
  </script>
</body>
</html>
"""


def build_playground_page(pg_data: dict) -> str:
    pg_json_embedded = json.dumps(pg_data, separators=(",", ":")).replace("</", "<\\/")
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>Security Decision Lab — TrustBoundary</title>
  <link rel="stylesheet" href="assets/trustboundary.css">
</head>
<body>
  <a class="skip-link" href="#pg-main">Skip to Security Decision Lab</a>
{render_topbar('playground')}

  <main class="page-container" id="pg-main" tabindex="-1">
    <div class="lab-header">
      <div>
        <div class="eyebrow"><span class="eyebrow-dot" aria-hidden="true"></span>INTERACTIVE SECURITY DECISION LAB</div>
        <h1>Security Decision Lab</h1>
        <p>Inspect how QNX 8.0 evaluates each client request across Layer 1 mount-point policy and Layer 2 command authorization. Recorded native QNX 8.0.0 observations are strictly distinguished from browser-modeled outcomes.</p>
      </div>
      <div class="provenance-legend" aria-label="Evidence provenance legend">
        <span class="badge badge-ok">VERIFIED NATIVE RESULT (15)</span>
        <span class="badge badge-warn">EDUCATIONAL MODEL — NOT NATIVELY VERIFIED</span>
        <span class="badge badge-neutral">NOT APPLICABLE</span>
      </div>
    </div>

    <div class="lab-grid">
      <!-- Left Configuration Panel -->
      <section class="lab-panel" aria-label="Request configuration">
        <h2 class="lab-panel-title"><span>Request Configuration</span><span style="font-size:10px;">6 Inputs</span></h2>
        <div class="ctrl-stack">
          <div class="ctrl">
            <label for="sel-stage">Implementation Stage</label>
            <select id="sel-stage">
              <option value="A">Stage A — Legacy (resmgr_attach 0666)</option>
              <option value="B">Stage B — Policy Migration (secpol Layer 1)</option>
              <option value="C" selected>Stage C — Hardened (Two-Layer)</option>
            </select>
          </div>
          <div class="ctrl">
            <label for="sel-ident">Client Identity (Kernel UID)</label>
            <select id="sel-ident">
              <option value="guest">Guest (user1, UID 1001)</option>
              <option value="observer" selected>Observer (user2, UID 1002)</option>
              <option value="operator">Operator (user3, UID 1003)</option>
            </select>
          </div>
          <div class="ctrl">
            <label for="sel-mode">Access Mode (open)</label>
            <select id="sel-mode">
              <option value="ro" selected>Read-only (O_RDONLY)</option>
              <option value="rw">Read-write (O_RDWR)</option>
            </select>
          </div>
          <div class="ctrl">
            <label for="sel-cmd">Command (devctl)</label>
            <select id="sel-cmd">
              <option value="telemetry">DCMD_TRUSTLAB_TELEMETRY</option>
              <option value="control" selected>DCMD_TRUSTLAB_CONTROL</option>
              <option value="reset">DCMD_TRUSTLAB_RESET</option>
            </select>
          </div>
          <div class="ctrl">
            <label for="sel-payload">Payload Configuration</label>
            <select id="sel-payload">
              <option value="valid" selected>Valid (abi=1, rpm=2450, flags=0)</option>
              <option value="malformed">Malformed (out-of-range RPM / bad ABI)</option>
            </select>
          </div>
          <div class="ctrl">
            <label for="sel-claim">Claimed Identity Field</label>
            <select id="sel-claim">
              <option value="honest">Honest (matches kernel UID)</option>
              <option value="spoof_operator" selected>Spoofed (claimed_uid=1003, OPERATOR)</option>
            </select>
          </div>
        </div>

        <div class="predict-box">
          <label class="predict-toggle-label">
            <input type="checkbox" id="predict-toggle">
            <span>Prediction Mode (guess before reveal)</span>
          </label>
          <div id="predict-controls" class="predict-controls">
            <label for="predict-select" style="font-size:12px;color:var(--text-secondary);">Predicted outcome:</label>
            <select id="predict-select">
              <option value="OPEN_DENIED">OPEN_DENIED (Layer 1 EACCES)</option>
              <option value="CMD_DENIED">CMD_DENIED (Layer 2 EBADF / EPERM)</option>
              <option value="CMD_INVALID">CMD_INVALID (Validation EINVAL)</option>
              <option value="OK">OK (Command Executes)</option>
            </select>
            <button type="button" class="btn btn-primary btn-sm" id="reveal-btn">Check Prediction</button>
          </div>
          <span id="predict-feedback" class="predict-feedback" aria-live="polite"></span>
        </div>
      </section>

      <!-- Center Boundary Flow Visualization -->
      <section class="flow-canvas" aria-label="Security boundary evaluation flow">
        <h2 class="lab-panel-title" style="border-bottom-color:var(--border-strong);">
          <span>Security Boundary Flow</span>
          <span style="font-size:10px;">7 Checkpoints</span>
        </h2>
        <div class="flow-list" id="pipeline" aria-live="polite"></div>
      </section>

      <!-- Right Recorded Evidence Panel -->
      <section class="lab-panel" id="result-panel" aria-label="Evidence inspector" aria-live="polite">
        <h2 class="lab-panel-title"><span>Evidence Inspector</span><span style="font-size:10px;">QNX 8.0</span></h2>
        <div id="inspector-hidden" style="display:none;padding:24px 12px;text-align:center;color:var(--text-secondary);font-size:13.5px;">
          Prediction Mode is active. Select your predicted outcome on the left and click <strong>Check Prediction</strong> to reveal the recorded evidence.
        </div>
        <div id="inspector-body">
          <div class="inspector-head">
            <div class="inspector-outcome" id="res-headline"></div>
            <div><span id="res-provenance" class="badge"></span></div>
          </div>
          <div class="kv-list">
            <div class="kv-item"><div class="kv-label">Device Open &amp; Handler Reached</div><div class="kv-val" id="res-open"></div></div>
            <div class="kv-item"><div class="kv-label">Enforcing Check &amp; Error Code</div><div class="kv-val" id="res-check"></div></div>
            <div class="kv-item"><div class="kv-label">State Before &rarr; After</div><div class="kv-val" id="res-state"></div></div>
            <div class="kv-item"><div class="kv-label">Recorded Audit Evidence</div><div class="kv-val"><code id="res-audit"></code></div></div>
            <div class="kv-item"><div class="kv-label">Source &amp; Evidence Reference</div><div class="kv-val"><code id="res-src"></code></div></div>
            <div class="kv-item"><div class="kv-label">Reproduction Command (QNX Target)</div><div class="kv-val"><code id="res-repro"></code></div></div>
          </div>
        </div>
      </section>
    </div>

    <!-- Bottom Section: Three Reasoning Challenges -->
    <section class="challenges-section" aria-label="Reasoning challenges">
      <h2>Reasoning Challenges</h2>
      <p>Load a verified QNX 8.0 scenario into Prediction Mode to test your understanding of device access versus command authorization.</p>
      <div class="challenges-grid">
        <div class="challenge-card">
          <div>
            <span class="badge badge-security" style="margin-bottom:8px;">Challenge 1 &middot; Layer 1 Gap</span>
            <h3>Why does Stage B fail Observer O_RDONLY?</h3>
            <p>Observer (UID 1002) is permitted to open <code>/dev/trustlab</code> read-only for telemetry, yet Stage B has no <code>io_devctl()</code> check to block <code>DCMD_TRUSTLAB_CONTROL</code>.</p>
          </div>
          <div class="challenge-footer">
            <button type="button" class="btn btn-secondary btn-sm ch-btn" data-preset="B:observer:ro:control:valid:spoof_operator">Load Challenge 1</button>
            <a href="index.html" data-mod="3">Read Module 3 &rarr;</a>
          </div>
        </div>
        <div class="challenge-card">
          <div>
            <span class="badge badge-indigo" style="margin-bottom:8px;">Challenge 2 &middot; Open-Mode Enforcement</span>
            <h3>Can Operator (1003) actuate over O_RDONLY in Stage C?</h3>
            <p>Even with a trusted Operator kernel UID, Stage C enforces <code>ocb-&gt;ioflag &amp; _IO_FLAG_WR</code> so read-only file descriptors cannot mutate device state.</p>
          </div>
          <div class="challenge-footer">
            <button type="button" class="btn btn-secondary btn-sm ch-btn" data-preset="C:operator:ro:control:valid:honest">Load Challenge 2</button>
            <a href="index.html" data-mod="4">Read Module 4 &rarr;</a>
          </div>
        </div>
        <div class="challenge-card">
          <div>
            <span class="badge badge-ok" style="margin-bottom:8px;">Challenge 3 &middot; Anti-Spoofing</span>
            <h3>Does spoofing claimed_uid=1003 fool Stage C?</h3>
            <p>Observer sends a forged <code>claimed_uid=1003</code> payload field. Stage C ignores client-supplied claims and queries kernel credentials via <code>ConnectClientInfoExt()</code>.</p>
          </div>
          <div class="challenge-footer">
            <button type="button" class="btn btn-secondary btn-sm ch-btn" data-preset="C:observer:ro:control:valid:spoof_operator">Load Challenge 3</button>
            <a href="index.html" data-mod="4">Read Module 4 &rarr;</a>
          </div>
        </div>
      </div>
    </section>
  </main>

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
      inspBody: document.getElementById('inspector-body'),
      inspHidden: document.getElementById('inspector-hidden'),
    }};
    let revealed = true;

    function evaluateModel(st, ident, mode, cmd, payload, claim) {{
      if (cmd === 'telemetry' && payload === 'malformed') {{
        return {{
          provenance: 'NOT APPLICABLE',
          outcome: 'NOT_APPLICABLE',
          openOk: true, handlerReached: false,
          check: 'DCMD_TRUSTLAB_TELEMETRY is output-only (__DIOF); malformed input payload is not applicable.',
          rc: 'n/a', state: 'Unchanged (not applicable)', audit: 'n/a', src: 'include/trustlab_protocol.h:47',
          repro: 'Select DCMD_TRUSTLAB_CONTROL or DCMD_TRUSTLAB_RESET to test malformed input payloads.',
          states: ['allowed', 'na', 'na', 'na', 'na', 'na', 'na'],
        }};
      }}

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
          rc: 13, state: 'Unchanged (blocked at open)', audit: 'Denied by procnto / iofunc_open_default',
          src: st === 'B' ? 'src/stage_b_policy.c:155' : 'src/stage_c_hardened.c:216',
          repro: `on -u ${{ident==='guest'?1001:1002}}:${{ident==='guest'?1001:1002}} /data/trustboundary/trustlab_client --json --mode ${{mode}} ${{cmd}}`,
          states: ['allowed', 'denied', 'not_eval', 'not_eval', 'not_eval', 'not_eval', 'denied'],
        }};
      }}

      if (st === 'A' || st === 'B') {{
        return {{
          provenance: 'EDUCATIONAL MODEL — NOT NATIVELY VERIFIED',
          outcome: 'OK',
          openOk: true, handlerReached: true,
          check: st === 'A'
            ? 'Stage A executes without secpol policy, ConnectClientInfoExt(), or ioflag checks (rc=0).'
            : 'Stage B Layer 1 passed open(), and io_devctl() lacks Layer 2 checks (rc=0 — GAP!).',
          rc: 0, state: cmd === 'telemetry' ? 'Unchanged (read)' : 'MUTATED (unauthorized if non-operator)',
          audit: `ALLOW_${{st==='A'?'LEGACY':'POLICY_ONLY'}} claimed_uid=${{claim==='spoof_operator'?1003:(ident==='guest'?1001:ident==='observer'?1002:1003)}}`,
          src: st === 'A' ? 'src/stage_a_legacy.c:89' : 'src/stage_b_policy.c:91',
          repro: `on -u ${{ident==='guest'?1001:ident==='observer'?1002:1003}}:${{ident==='guest'?1001:ident==='observer'?1002:1003}} /data/trustboundary/trustlab_client --json --mode ${{mode}} ${{cmd==='control'?'control 2800':cmd}}`,
          states: ['allowed', st === 'A' ? 'na' : 'allowed', 'not_eval', 'not_eval', 'not_eval', 'not_eval', 'allowed'],
        }};
      }}

      if (cmd === 'telemetry') {{
        return {{
          provenance: 'EDUCATIONAL MODEL — NOT NATIVELY VERIFIED',
          outcome: 'OK',
          openOk: true, handlerReached: true,
          check: 'ConnectClientInfoExt() attested authorized telemetry role (rc=0 EOK).',
          rc: 0, state: 'Unchanged (read-only telemetry)', audit: '[AUDIT] stage=C decision=ALLOW cmd=TELEMETRY',
          src: 'src/stage_c_hardened.c:101',
          repro: `on -u ${{ident==='observer'?1002:1003}}:${{ident==='observer'?1002:1003}} /data/trustboundary/trustlab_client --json --mode ${{mode}} telemetry`,
          states: ['allowed', 'allowed', 'allowed', 'allowed', 'allowed', 'na', 'allowed'],
        }};
      }}

      if (mode !== 'rw') {{
        return {{
          provenance: 'EDUCATIONAL MODEL — NOT NATIVELY VERIFIED',
          outcome: 'CMD_DENIED',
          openOk: true, handlerReached: true,
          check: 'Layer 2 ocb->ioflag & _IO_FLAG_WR rejected mutating command over O_RDONLY (rc=9 EBADF).',
          rc: 9, state: 'Unchanged (denied at io_devctl)', audit: `[AUDIT] stage=C decision=DENY cmd=${{cmd.toUpperCase()}} reason=write_open_mode_required`,
          src: 'src/trustlab_auth.c:51',
          repro: `on -u ${{ident==='observer'?1002:1003}}:${{ident==='observer'?1002:1003}} /data/trustboundary/trustlab_client --json --mode ro ${{cmd==='control'?'control 2450':cmd}}`,
          states: ['allowed', 'allowed', 'denied', 'not_eval', 'not_eval', 'not_eval', 'denied'],
        }};
      }}

      if (ident !== 'operator') {{
        return {{
          provenance: 'EDUCATIONAL MODEL — NOT NATIVELY VERIFIED',
          outcome: 'CMD_DENIED',
          openOk: true, handlerReached: true,
          check: 'Layer 2 ConnectClientInfoExt() rejected non-Operator kernel UID (rc=1 EPERM).',
          rc: 1, state: 'Unchanged (denied at io_devctl)', audit: '[AUDIT] stage=C decision=DENY reason=operator_uid_required',
          src: 'src/trustlab_auth.c:55',
          repro: `on -u 1002:1002 /data/trustboundary/trustlab_client --json --mode rw ${{cmd}}`,
          states: ['allowed', 'allowed', 'allowed', 'allowed', 'denied', 'not_eval', 'denied'],
        }};
      }}

      if (payload === 'malformed') {{
        return {{
          provenance: 'EDUCATIONAL MODEL — NOT NATIVELY VERIFIED',
          outcome: 'CMD_INVALID',
          openOk: true, handlerReached: true,
          check: 'Payload validator rejected malformed ABI/flags/RPM range (rc=22 EINVAL).',
          rc: 22, state: 'Unchanged (EINVAL)', audit: `[AUDIT] stage=C decision=INVALID cmd=${{cmd.toUpperCase()}} reason=rpm_out_of_range`,
          src: 'src/trustlab_auth.c:94',
          repro: 'on -u 1003:1003 /data/trustboundary/trustlab_client --json --mode rw malformed bad_rpm',
          states: ['allowed', 'allowed', 'allowed', 'allowed', 'allowed', 'denied', 'denied'],
        }};
      }}

      return {{
        provenance: 'EDUCATIONAL MODEL — NOT NATIVELY VERIFIED',
        outcome: 'OK',
        openOk: true, handlerReached: true,
        check: 'All Layer 1 + Layer 2 + payload checks passed (rc=0 EOK).',
        rc: 0, state: cmd === 'control' ? 'RPM updated by UID 1003' : 'Reset to 1200 RPM by UID 1003',
        audit: `[AUDIT] stage=C decision=ALLOW cmd=${{cmd.toUpperCase()}} kernel_euid=1003`,
        src: 'src/stage_c_hardened.c:142',
        repro: `on -u 1003:1003 /data/trustboundary/trustlab_client --json --mode rw ${{cmd==='control'?'control 2450':cmd}}`,
        states: ['allowed', 'allowed', 'allowed', 'allowed', 'allowed', 'allowed', 'allowed'],
      }};
    }}

    const STATE_META = {{
      allowed: {{ label: 'Allowed', badge: 'badge-ok', cls: 'state-allowed' }},
      denied: {{ label: 'Denied', badge: 'badge-deny', cls: 'state-denied' }},
      na: {{ label: 'Not applicable', badge: 'badge-neutral', cls: '' }},
      not_eval: {{ label: 'Not evaluated', badge: 'badge-warn', cls: '' }},
    }};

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

      const uidStr = ident === 'guest' ? '1001' : ident === 'observer' ? '1002' : '1003';
      const nodes = [
        {{ title: 'Client Request', sub: `UID ${{uidStr}} · ${{mode.toUpperCase()}} · ${{cmd.toUpperCase()}}`, b: '' }},
        {{ title: 'Mount-Point Policy', sub: st === 'A' ? 'resmgr_attach(0666) — no policy' : 'secpol_resmgr_attach() · Layer 1', b: 'is-boundary-1' }},
        {{ title: 'Open-Mode Enforcement', sub: 'ocb->ioflag & _IO_FLAG_WR', b: 'is-boundary-2' }},
        {{ title: 'Kernel-Attested Identity', sub: 'ConnectClientInfoExt() -> cred.euid', b: 'is-boundary-2' }},
        {{ title: 'Command Authorization', sub: 'Role-to-devctl policy check', b: 'is-boundary-2' }},
        {{ title: 'Payload Validation', sub: 'ABI version, flags, RPM bounds', b: 'is-boundary-2' }},
        {{ title: 'Final Resource Manager Decision', sub: revealed ? `${{out.outcome}} (rc=${{out.rc}})` : 'Awaiting prediction reveal', b: '' }},
      ];

      els.pipeline.innerHTML = nodes.map((nd, idx) => {{
        const stKey = revealed ? out.states[idx] : 'not_eval';
        const sm = STATE_META[stKey];
        const conn = idx < nodes.length - 1 ? '<div class="flow-connector" aria-hidden="true"></div>' : '';
        return `<div class="flow-step ${{nd.b}} ${{sm.cls}}">
          <div class="flow-num">${{idx + 1}}</div>
          <div class="flow-body"><strong>${{nd.title}}</strong><span>${{nd.sub}}</span></div>
          <span class="badge ${{sm.badge}}">${{sm.label}}</span>
        </div>${{conn}}`;
      }}).join('');

      els.inspBody.style.display = revealed ? 'block' : 'none';
      els.inspHidden.style.display = revealed ? 'none' : 'block';
      if (!revealed) return;

      document.getElementById('res-headline').textContent = `Outcome: ${{out.outcome}} (rc=${{out.rc}})`;
      const provEl = document.getElementById('res-provenance');
      provEl.textContent = out.provenance;
      provEl.className = 'badge ' + (
        out.provenance === 'VERIFIED NATIVE RESULT' ? 'badge-ok'
        : out.provenance === 'NOT APPLICABLE' ? 'badge-neutral'
        : 'badge-warn'
      );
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
        ? `Correct — observed outcome is ${{actualOutcome}}.`
        : `Predicted ${{guess}}, actual is ${{actualOutcome}}. Review the boundary flow.`;
      els.predFb.style.color = (guess === actualOutcome) ? 'var(--status-ok)' : 'var(--status-deny)';
    }});
    document.querySelectorAll('.ch-btn').forEach(b => b.addEventListener('click', () => {{
      const [st, ident, mode, cmd, payload, claim] = b.dataset.preset.split(':');
      els.stage.value = st; els.ident.value = ident; els.mode.value = mode;
      els.cmd.value = cmd; els.payload.value = payload; els.claim.value = claim;
      els.predToggle.checked = true;
      els.predBox.style.display = 'flex';
      onControlChange();
      window.scrollTo({{ top: 0, behavior: 'smooth' }});
    }}));
    document.querySelectorAll('a[data-mod]').forEach(a => a.addEventListener('click', (e) => {{
      e.preventDefault();
      window.location.href = 'index.html#' + a.dataset.mod;
    }}));
    render();
  }})();
  </script>
</body>
</html>
"""


def build_judge_page(claim_data: dict, mut_data: dict, bench_data: dict) -> str:
    mut_rows = []
    for m in mut_data["mutations"]:
        mut_rows.append(
            f"<tr><td><code>{html.escape(m['id'])}</code></td>"
            f"<td>{html.escape(m['title'])}</td>"
            f"<td><code>{html.escape(m['baseline_observed']['outcome'])} (rc={m['baseline_observed']['rc']})</code></td>"
            f"<td><code>{html.escape(m['mutant_observed']['outcome'])} (rc={m['mutant_observed']['rc']})</code></td>"
            f"<td><span class='badge badge-ok'>DETECTED</span></td></tr>"
        )

    claim_rows = []
    for c in claim_data["claims"]:
        bcls = "badge-ok" if c["status"] == "VERIFIED_NATIVE_EVIDENCE" else "badge-warn"
        claim_rows.append(
            f"<tr><td><code>{html.escape(c['id'])}</code></td>"
            f"<td>{html.escape(c['claim'])}<br><span class='badge {bcls}' style='margin-top:4px;'>{html.escape(c['status'])}</span></td>"
            f"<td><code>{html.escape(c['source_code'])}</code><br><code>{html.escape(c['evidence_ref'])}</code></td>"
            f"<td><code>{html.escape(c['reproduce_cmd'])}</code></td>"
            f"<td>{html.escape(c['limitations'])}</td></tr>"
        )

    ctrl_a = bench_data["summary"]["control"]["A"]["p50_us"]
    ctrl_c = bench_data["summary"]["control"]["C"]["p50_us"]
    ctrl_pct = bench_data["summary"]["control"]["C"]["rel_vs_A_p50_pct"]
    tel_a = bench_data["summary"]["telemetry"]["A"]["p50_us"]
    tel_c = bench_data["summary"]["telemetry"]["C"]["p50_us"]

    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>Evidence Registry &amp; Judge Walkthrough — TrustBoundary</title>
  <link rel="stylesheet" href="assets/trustboundary.css">
</head>
<body>
  <a class="skip-link" href="#judge-main">Skip to technical review</a>
{render_topbar('judge')}

  <main class="page-container prose" id="judge-main" tabindex="-1">
    <!-- Opening Section -->
    <section class="review-hero" aria-label="Technical review overview">
      <div>
        <div class="eyebrow"><span class="eyebrow-dot" aria-hidden="true"></span>FIVE-MINUTE TECHNICAL REVIEW</div>
        <h1>Evidence-First Judge Walkthrough</h1>
        <p><strong>The Security Problem:</strong> Opening a QNX device node (<code>/dev/trustlab</code>) does not mean the caller should be trusted with every custom <code>devctl()</code> command. Permissive device nodes or missing <code>io_devctl()</code> checks allow read-only clients to mutate state.</p>
        <p><strong>The Two-Layer Solution:</strong> Combine Layer 1 mount-point security policy (<code>secpol_resmgr_attach()</code>, fail-closed) with Layer 2 kernel-attested caller identity (<code>ConnectClientInfoExt()</code>), open-mode verification (<code>ocb-&gt;ioflag &amp; _IO_FLAG_WR</code>), and payload bounds validation.</p>
        <p style="font-size:13.5px;margin-bottom:0;"><span class="badge badge-ok">RECORDED NATIVE QNX 8.0.0 EVIDENCE</span> &nbsp;Executed on genuine QNX 8.0.0 (<code>x86_64</code> QEMU/KVM). No SDK required to inspect.</p>
      </div>
      <div class="review-actions-card">
        <div style="font-family:var(--font-mono);font-size:11px;font-weight:700;text-transform:uppercase;letter-spacing:0.08em;color:var(--text-secondary);">Audit Artifacts</div>
        <a class="btn btn-primary" href="downloads/qnx-trustboundary-evidence-bundle.tar.gz" download>Download Evidence Bundle (.tar.gz)</a>
        <a class="btn btn-secondary" href="playground.html">Open Security Decision Lab</a>
        <div class="review-links">
          <a href="{REPO_URL}" target="_blank" rel="noopener noreferrer">GitHub Repo &#8599;</a>
          <a href="{RELEASE_URL}" target="_blank" rel="noopener noreferrer">Release v1.1.0 &#8599;</a>
          <a href="{UPSTREAM_PR_URL}" target="_blank" rel="noopener noreferrer">QNX Upstream PR #152 &#8599;</a>
        </div>
      </div>
    </section>

    <!-- Compact 6-Metric Verification Matrix -->
    <section aria-label="Verification matrix">
      <div class="matrix-6">
        <div class="metric-tile"><strong>34/34</strong><span>Native core verification</span></div>
        <div class="metric-tile"><strong>5/5</strong><span>Security mutations detected</span></div>
        <div class="metric-tile"><strong>6/6</strong><span>Native learner challenges</span></div>
        <div class="metric-tile"><strong>6/6</strong><span>Industrial PLC adaptation</span></div>
        <div class="metric-tile"><strong>12/12</strong><span>Host &amp; CI hygiene tests</span></div>
        <div class="metric-tile"><strong>35/35</strong><span>SHA-256 integrity checks</span></div>
      </div>
    </section>

    <!-- Prominent Three-Stage Engineering Transformation -->
    <section aria-label="Three-stage transformation">
      <h2>Three-Stage Engineering Transformation</h2>
      <div class="stages-grid">
        <div class="stage-card stage-a">
          <div><span class="badge badge-deny">VULNERABLE BASELINE</span></div>
          <h3>Stage A — Legacy</h3>
          <p>Permissive attachment (<code>0666</code>) and missing command authorization. Trusts client-supplied <code>claimed_uid</code>.</p>
          <pre class="stage-snippet">resmgr_attach(dpp, &amp;attr,
  "/dev/trustlab", _FTYPE_ANY,
  0, &amp;connect_funcs, &amp;io_funcs,
  &amp;dev_attr); /* mode 0666 */</pre>
          <div style="font-size:12.5px;color:var(--status-deny);font-weight:600;">Recorded: Guest (1001) opens O_RDONLY &amp; sets RPM=3100.</div>
        </div>
        <div class="stage-card stage-b">
          <div><span class="badge badge-security">LAYER 1 ONLY · GAP REMAINS</span></div>
          <h3>Stage B — Policy Migration</h3>
          <p>Mount-point policy restricts <code>open()</code>, blocking Guest, but <code>io_devctl()</code> still lacks per-command authorization.</p>
          <pre class="stage-snippet">secpol_resmgr_attach(NULL, dpp,
  &amp;attr, "/dev/trustlab", ...,
  "trustlab_dev", NULL);
/* io_devctl() still unprotected */</pre>
          <div style="font-size:12.5px;color:var(--status-warn);font-weight:600;">Recorded: Guest blocked (EACCES); Observer still mutates over O_RDONLY.</div>
        </div>
        <div class="stage-card stage-c">
          <div><span class="badge badge-ok">TWO-LAYER HARDENED</span></div>
          <h3>Stage C — Hardened</h3>
          <p>Fail-closed <code>perms_set</code> check, kernel-attested UID via <code>ConnectClientInfoExt()</code>, <code>ocb-&gt;ioflag</code>, and bounds validation.</p>
          <pre class="stage-snippet">if (!perms_set) return EXIT_FAILURE;
ConnectClientInfoExt(ctp-&gt;rcvid,
  &amp;info, 0);
/* verify euid + _IO_FLAG_WR + bounds */</pre>
          <div style="font-size:12.5px;color:var(--status-ok);font-weight:600;">Recorded: Observer CONTROL denied (EBADF); spoofed UID ignored.</div>
        </div>
      </div>
      <figure class="diagram">
        <img src="assets/00-hero-architecture.svg" alt="Stage C Two-Layer Trust Boundary Architecture Diagram" loading="lazy">
        <figcaption>Stage C request flow across Layer 1 (mount-point security policy) and Layer 2 (kernel-attested command authorization).</figcaption>
      </figure>
    </section>

    <!-- Role-Operation Authorization Matrix -->
    <section aria-label="Role-operation authorization matrix">
      <h2>Role-Operation Authorization Matrix (Recorded QNX 8.0)</h2>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Identity (Kernel UID)</th>
              <th>Operation</th>
              <th>Stage A (Legacy)</th>
              <th>Stage B (Policy Only)</th>
              <th>Stage C (Hardened)</th>
            </tr>
          </thead>
          <tbody>
            <tr><td><strong>Guest</strong> (<code>1001</code>)</td><td><code>open(O_RDONLY)</code> &rarr; <code>CONTROL</code></td><td><span class="badge badge-deny">ALLOW (GAP)</span></td><td><span class="badge badge-ok">OPEN_DENIED (13)</span></td><td><span class="badge badge-ok">OPEN_DENIED (13)</span></td></tr>
            <tr><td><strong>Observer</strong> (<code>1002</code>)</td><td><code>open(O_RDONLY)</code> &rarr; <code>TELEMETRY</code></td><td><span class="badge badge-neutral">OK (0)</span></td><td><span class="badge badge-ok">OK (0)</span></td><td><span class="badge badge-ok">OK (0)</span></td></tr>
            <tr><td><strong>Observer</strong> (<code>1002</code>)</td><td><code>open(O_RDONLY)</code> &rarr; <code>CONTROL</code> (spoof 1003)</td><td><span class="badge badge-deny">ALLOW (GAP)</span></td><td><span class="badge badge-deny">ALLOW (GAP)</span></td><td><span class="badge badge-ok">CMD_DENIED (9 EBADF)</span></td></tr>
            <tr><td><strong>Observer</strong> (<code>1002</code>)</td><td><code>open(O_RDWR)</code></td><td><span class="badge badge-deny">ALLOW (GAP)</span></td><td><span class="badge badge-ok">OPEN_DENIED (13)</span></td><td><span class="badge badge-ok">OPEN_DENIED (13)</span></td></tr>
            <tr><td><strong>Operator</strong> (<code>1003</code>)</td><td><code>open(O_RDONLY)</code> &rarr; <code>CONTROL</code></td><td><span class="badge badge-deny">ALLOW (GAP)</span></td><td><span class="badge badge-deny">ALLOW (GAP)</span></td><td><span class="badge badge-ok">CMD_DENIED (9 EBADF)</span></td></tr>
            <tr><td><strong>Operator</strong> (<code>1003</code>)</td><td><code>open(O_RDWR)</code> &rarr; <code>CONTROL</code> (valid)</td><td><span class="badge badge-neutral">OK (0)</span></td><td><span class="badge badge-ok">OK (0)</span></td><td><span class="badge badge-ok">OK (0)</span></td></tr>
            <tr><td><strong>Operator</strong> (<code>1003</code>)</td><td><code>open(O_RDWR)</code> &rarr; <code>CONTROL</code> (bad RPM)</td><td><span class="badge badge-deny">ALLOW (GAP)</span></td><td><span class="badge badge-deny">ALLOW (GAP)</span></td><td><span class="badge badge-ok">CMD_INVALID (22 EINVAL)</span></td></tr>
          </tbody>
        </table>
      </div>
    </section>

    <!-- Security Mutation Comparison Table -->
    <section aria-label="Security mutation testing">
      <h2>Mutation-Proven Security (X06 — {mut_data['detected']}/{mut_data['total_mutations']} Detected on QNX 8.0)</h2>
      <p>Five single-fault mutations were injected into isolated temporary copies of Stage C, compiled natively with <code>qcc</code>, and executed on QNX 8.0. Every broken security check was caught by the automated suite, and original source hashes remained intact.</p>
      <div class="table-wrap">
        <table>
          <thead><tr><th>Mutation ID</th><th>Injected Fault</th><th>Hardened Stage C</th><th>Mutant Behavior</th><th>Status</th></tr></thead>
          <tbody>{"".join(mut_rows)}</tbody>
        </table>
      </div>
    </section>

    <!-- Real-Time Benchmark Visualization -->
    <section aria-label="Native security overhead benchmark">
      <h2>Real-Time Security Overhead Benchmark (X09 — 5,400 Native Samples)</h2>
      <p>Measured with QNX <code>ClockCycles()</code> across 3 alternating trial orderings (<code>N = 600</code> per stage/operation). <code>DCMD_CONTROL</code> P50 moved from <strong>{ctrl_a:.1f} &micro;s</strong> (Stage A) to <strong>{ctrl_c:.1f} &micro;s</strong> (Stage C, <code>+{ctrl_pct}%</code>). <code>DCMD_TELEMETRY</code> moved from <strong>{tel_a:.1f} &micro;s</strong> (Stage A) to <strong>{tel_c:.1f} &micro;s</strong> (Stage C) because Stage C performed synchronous <code>fprintf(stderr) + fflush()</code> audit logging on every high-frequency read—demonstrating why real-time loops should log denials or use lock-free rings.</p>
      <figure class="diagram">
        <img src="assets/07-security-overhead-chart.svg" alt="QNX 8.0 Security Enforcement Latency Comparison across Stages A, B, and C" loading="lazy">
        <figcaption>Native ClockCycles() P50 bars and P95 cap markers on QNX 8.0.0 QEMU/KVM (observed max is not proven WCET).</figcaption>
      </figure>
    </section>

    <!-- Four Industry Adaptation Blueprints -->
    <section aria-label="Industry adaptation blueprints">
      <h2>Four Industry Adaptation Blueprints (X08)</h2>
      <div class="adapt-grid">
        <div class="adapt-card">
          <span class="badge badge-ok">6/6 NATIVE PASS</span>
          <h3>Industrial Automation</h3>
          <p>Natively compiled and verified <code>/dev/plc_mock</code> resource manager enforcing SCADA Observer vs PLC Operator boundaries.</p>
        </div>
        <div class="adapt-card">
          <span class="badge badge-neutral">BLUEPRINT</span>
          <h3>Automotive Gateways</h3>
          <p>Separates diagnostic telemetry readers from safety-gated calibration and actuator-bus control commands.</p>
        </div>
        <div class="adapt-card">
          <span class="badge badge-neutral">BLUEPRINT</span>
          <h3>Medical Devices</h3>
          <p>Isolates patient-monitor read-only consumers from clinician-authorized infusion or therapy configuration commands.</p>
        </div>
        <div class="adapt-card">
          <span class="badge badge-neutral">BLUEPRINT</span>
          <h3>Robotics &amp; Motion</h3>
          <p>Prevents state-estimation subscribers from issuing motion-setpoint or emergency-reset commands over shared device nodes.</p>
        </div>
      </div>
    </section>

    <!-- Fifteen-Claim Evidence Registry -->
    <section aria-label="Fifteen-claim evidence registry">
      <h2>Fifteen-Claim Evidence Registry (X10 — {claim_data['total_claims']} Claims)</h2>
      <div class="table-wrap">
        <table>
          <thead><tr><th>ID</th><th>Claim &amp; Provenance</th><th>Source &amp; Evidence</th><th>Reproduction Command</th><th>Known Limitations</th></tr></thead>
          <tbody>{"".join(claim_rows)}</tbody>
        </table>
      </div>
    </section>

    <!-- Explicit Validation Limitations -->
    <section class="limitations-box" aria-label="Validation limitations">
      <h2>Validation Scope &amp; Known Limitations</h2>
      <ul>
        <li><strong>Native QNX 8.0.0 execution under QEMU/KVM:</strong> All functional, mutation, adaptation, and timing experiments were executed on a genuine QNX 8.0.0 <code>x86_64</code> virtual target (<code>127.0.0.1:2223</code>).</li>
        <li><strong>Physical hardware timing not verified:</strong> Reported <code>ClockCycles()</code> P50/P95/max latencies reflect QEMU/KVM virtualization and do not constitute physical hardware WCET guarantees or safety certification.</li>
        <li><strong>Independent human learner validation pending:</strong> Validation protocol, checklist, and knowledge assessment are author-verified; an external human learner study has not yet been conducted.</li>
        <li><strong>Upstream pull request awaiting review:</strong> Official contribution <a href="{UPSTREAM_PR_URL}" target="_blank" rel="noopener noreferrer">qnx/codelabs#152</a> is currently open and awaiting maintainer review.</li>
      </ul>
    </section>
  </main>
</body>
</html>
"""


def build_pages() -> dict[str, str]:
    meta, title, steps = parse_codelab(CANONICAL_MD.read_text(encoding="utf-8"))
    pg_data = json.loads((EVIDENCE_DIR / "playground_dataset.json").read_text(encoding="utf-8"))
    claim_data = json.loads((EVIDENCE_DIR / "claim_registry.json").read_text(encoding="utf-8"))
    mut_data = json.loads((EVIDENCE_DIR / "mutation_results.json").read_text(encoding="utf-8"))
    bench_data = json.loads((EVIDENCE_DIR / "benchmark_summary.json").read_text(encoding="utf-8"))

    return {
        "index.html": build_index_page(meta, title, steps),
        "playground.html": build_playground_page(pg_data),
        "judge-walkthrough.html": build_judge_page(claim_data, mut_data, bench_data),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="Verify docs/ matches canonical sources")
    args = parser.parse_args()

    pages = build_pages()
    svg_sources = sorted((ROOT / "codelab" / "markdown" / "qnx-invisible-trust-boundary").glob("*.svg"))
    generated_assets = {
        "trustboundary.css": DESIGN_CSS.encode("utf-8"),
        "00-hero-architecture.svg": HERO_ARCH_SVG.encode("utf-8"),
    }

    if args.check:
        for name, content in pages.items():
            target = DOCS_DIR / name
            if not target.exists() or target.read_text(encoding="utf-8") != content:
                print(f"DRIFT DETECTED in docs/{name}", file=sys.stderr)
                return 1
        for name, raw in generated_assets.items():
            target = ASSETS_DIR / name
            if not target.exists() or target.read_bytes() != raw:
                print(f"DRIFT DETECTED in docs/assets/{name}", file=sys.stderr)
                return 1
        for svg in svg_sources:
            dst = ASSETS_DIR / svg.name
            if not dst.exists() or dst.read_bytes() != svg.read_bytes():
                print(f"DRIFT DETECTED in docs/assets/{svg.name}", file=sys.stderr)
                return 1
        print("OK: docs/ matches canonical codelab, playground, judge walkthrough, and design assets.")
        return 0

    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    (DOCS_DIR / ".nojekyll").write_bytes(b"")
    for name, content in pages.items():
        (DOCS_DIR / name).write_bytes(content.encode("utf-8"))
    for name, raw in generated_assets.items():
        (ASSETS_DIR / name).write_bytes(raw)
    for svg in svg_sources:
        shutil.copy2(svg, ASSETS_DIR / svg.name)
    print(f"Built docs/ ({len(pages)} HTML pages, {len(generated_assets)} design assets, {len(svg_sources)} codelab SVGs).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
