#!/usr/bin/env python3
"""Deterministic static codelab website generator (zero external CDN dependencies)."""
from __future__ import annotations

import argparse
import html
import pathlib
import re
import shutil
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
CANONICAL_MD = ROOT / "codelab" / "markdown" / "qnx-invisible-trust-boundary" / "qnx-invisible-trust-boundary.md"
JUDGE_MD = ROOT / "JUDGE_WALKTHROUGH.md"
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
        if line.startswith("# ") and title == meta.get("title", "QNX Codelab"):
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
:root { --bg:#F8FAFC; --panel:#FFFFFF; --ink:#0F172A; --muted:#475569; --border:#CBD5E1; --accent:#0F766E; --accent-dark:#115E59; --code-bg:#0F172A; --code-ink:#F8FAFC; }
* { box-sizing:border-box; }
body { margin:0; font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif; background:var(--bg); color:var(--ink); line-height:1.6; }
a { color:#0369A1; }
a:focus-visible, button:focus-visible { outline:3px solid #0284C7; outline-offset:2px; }
.skip-link { position:absolute; left:-9999px; top:0; background:#0F172A; color:#FFF; padding:8px 12px; z-index:100; }
.skip-link:focus { left:8px; top:8px; }
header.topbar { background:#0F172A; color:#F8FAFC; padding:12px 20px; display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:12px; }
.brand { font-weight:700; font-size:16px; }
.top-actions { display:flex; gap:10px; align-items:center; flex-wrap:wrap; }
.top-actions a, .menu-btn { color:#F8FAFC; text-decoration:none; border:1px solid #334155; padding:6px 10px; border-radius:6px; font-size:13px; background:#1E293B; cursor:pointer; }
.menu-btn { display:none; }
.layout { max-width:1220px; margin:0 auto; display:grid; grid-template-columns:300px 1fr; gap:20px; padding:20px; }
nav.steps { background:var(--panel); border:1px solid var(--border); border-radius:10px; padding:12px; height:fit-content; position:sticky; top:16px; }
.step-btn { width:100%; text-align:left; background:transparent; border:1px solid transparent; border-radius:8px; padding:10px; cursor:pointer; display:flex; justify-content:space-between; gap:8px; font-size:13px; color:var(--ink); margin-bottom:4px; }
.step-btn:hover { background:#F1F5F9; }
.step-btn[aria-current="step"] { background:#CCFBF1; border-color:var(--accent); font-weight:700; color:#134E4A; }
main.card { background:var(--panel); border:1px solid var(--border); border-radius:10px; padding:28px; min-width:0; }
.progress-row { display:flex; align-items:center; justify-content:space-between; gap:12px; margin-bottom:14px; font-size:13px; color:var(--muted); }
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
th, td { border:1px solid var(--border); padding:8px 10px; text-align:left; }
th { background:#F1F5F9; }
.pager { display:flex; justify-content:space-between; margin-top:26px; padding-top:16px; border-top:1px solid var(--border); }
.pager button { background:var(--accent); color:#FFFFFF; border:none; padding:9px 16px; border-radius:6px; font-weight:600; cursor:pointer; }
.pager button[disabled] { background:#94A3B8; cursor:not-allowed; }
@media (max-width:860px) {
  .layout { grid-template-columns:1fr; padding:12px; }
  .menu-btn { display:inline-block; }
  nav.steps { display:none; position:static; }
  nav.steps.open { display:block; }
}
"""


def build_pages() -> dict[str, str]:
    meta, title, steps = parse_codelab(CANONICAL_MD.read_text(encoding="utf-8"))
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
  <header class="topbar">
    <div class="brand">{html.escape(title)}</div>
    <div class="top-actions">
      <button type="button" class="menu-btn" id="menu-toggle" aria-expanded="false" aria-controls="step-nav">Modules</button>
      <a href="judge-walkthrough.html">5-Min Judge Walkthrough</a>
      <a href="https://github.com/Mohamed-529/QNX-TrustBoundary" target="_blank" rel="noopener noreferrer">GitHub Repo</a>
    </div>
  </header>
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
      window.scrollTo({{ top: 0, behavior: 'auto' }});
    }}
    btns.forEach((b, i) => b.addEventListener('click', () => {{ show(i); nav.classList.remove('open'); }}));
    prev.addEventListener('click', () => show(cur - 1));
    next.addEventListener('click', () => show(cur + 1));
    toggle.addEventListener('click', () => {{
      const open = nav.classList.toggle('open');
      toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
    }});
    document.addEventListener('keydown', (e) => {{
      if (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA') return;
      if (e.key === 'ArrowRight' && cur < total - 1) show(cur + 1);
      if (e.key === 'ArrowLeft' && cur > 0) show(cur - 1);
    }});
    document.querySelectorAll('.copy-btn').forEach((btn) => {{
      btn.addEventListener('click', async () => {{
        const code = btn.closest('.code-wrap').querySelector('code').textContent;
        try {{
          await navigator.clipboard.writeText(code);
          btn.textContent = 'Copied';
          setTimeout(() => btn.textContent = 'Copy', 1500);
        }} catch {{ btn.textContent = 'Select'; }}
      }});
    }});
    const initHash = parseInt((location.hash || '#0').slice(1), 10);
    if (!Number.isNaN(initHash)) show(initHash);
  }})();
  </script>
</body>
</html>
"""

    judge_html_body = render_markdown_block(JUDGE_MD.read_text(encoding="utf-8").splitlines())
    judge_html = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>5-Minute Judge Walkthrough — QNX-TrustBoundary</title>
  <style>{COMMON_CSS} .judge-wrap {{ max-width:960px; margin:20px auto; padding:0 16px; }}</style>
</head>
<body>
  <a class="skip-link" href="#judge-main">Skip to walkthrough</a>
  <header class="topbar">
    <div class="brand">QNX-TrustBoundary — 5-Minute Judge Walkthrough</div>
    <div class="top-actions">
      <a href="index.html">Back to Full Codelab</a>
      <a href="https://github.com/Mohamed-529/QNX-TrustBoundary" target="_blank" rel="noopener noreferrer">GitHub Repo</a>
    </div>
  </header>
  <div class="judge-wrap">
    <main class="card" id="judge-main" tabindex="-1">
      {judge_html_body}
    </main>
  </div>
</body>
</html>
"""
    return {"index.html": index_html, "judge-walkthrough.html": judge_html}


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
        print("OK: docs/ matches canonical codelab and judge walkthrough.")
        return 0

    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    (DOCS_DIR / ".nojekyll").write_bytes(b"")
    for name, content in pages.items():
        (DOCS_DIR / name).write_bytes(content.encode("utf-8"))
    for svg in svg_sources:
        shutil.copy2(svg, ASSETS_DIR / svg.name)
    print(f"Built docs/ ({len(pages)} HTML pages, {len(svg_sources)} SVGs).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
