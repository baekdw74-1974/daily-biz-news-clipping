"""Convert a briefing markdown (assets/report-template.md structure) to styled HTML.

Usage: python md_to_html.py <input.md> [output.html]
Also prints any summary paragraph longer than 100 characters (A4 2-line rule).
No third-party dependencies.
"""
import html
import re
import sys
from pathlib import Path

CSS = Path(__file__).resolve().parent.parent / "assets" / "report-template.html"


def inline(text: str) -> str:
    t = html.escape(text, quote=False)
    t = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)",
               lambda m: f'<a href="{html.escape(m.group(2))}" target="_blank" rel="noopener">{m.group(1)}</a>', t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"`([^`]+)`", r'<span class="chip">\1</span>', t)
    t = t.replace("&lt;sub&gt;", "").replace("&lt;/sub&gt;", "")
    return t


def style_block() -> str:
    m = re.search(r"<style>.*?</style>", CSS.read_text(encoding="utf-8"), re.S)
    return m.group(0) if m else ""


def convert(md: str):
    out, warnings = [], []
    in_ol = in_ul = in_details = False
    title = "업무 뉴스 브리핑"

    def close_lists():
        nonlocal in_ol, in_ul
        if in_ol:
            out.append("</ol>"); in_ol = False
        if in_ul:
            out.append("</ul>"); in_ul = False

    section = ""
    for raw in md.splitlines():
        line = raw.rstrip()
        if not line or line == "---":
            close_lists(); continue
        if line.startswith("<details>"):
            close_lists(); in_details = True
            out.append("<details><summary>편집 노트</summary>"); continue
        if line.startswith("</details>"):
            close_lists(); out.append("</details>"); in_details = False; continue
        if line.startswith("# "):
            title = line[2:].strip()
            out.append(f"<h1>{inline(title)}</h1>"); continue
        if line.startswith("> ") and not out[-1:] == [] and out and out[-1].startswith("<h1"):
            out.append(f'<div class="meta">{inline(line[2:])}</div>'); continue
        if line.startswith("> "):
            out.append(f'<p class="src">{inline(line[2:])}</p>'); continue
        if line.startswith("## "):
            close_lists(); section = line[3:]
            out.append(f"<h2>{inline(section)}</h2>"); continue
        if line.startswith("### "):
            close_lists()
            if out and out[-1] != "<!--item-open-->" and any(o == '<div class="item">' for o in out[-6:]):
                pass
            out.append('<div class="item">')
            out.append(f"<h3>{inline(line[4:])}</h3>"); continue
        if line.startswith("<sub>"):
            out.append(f'<div class="src">{inline(line)}</div></div>'); continue
        m = re.match(r"^\d+\.\s+(.*)", line)
        if m:
            if not in_ol:
                out.append('<ol class="top">'); in_ol = True
            out.append(f"<li>{inline(m.group(1))}</li>"); continue
        if line.startswith("- "):
            if not in_ul:
                out.append("<ul>"); in_ul = True
            out.append(f"<li>{inline(line[2:])}</li>"); continue
        if line.startswith("  - ") and in_ul:
            out.append(f"<li style='margin-left:16px'>{inline(line[4:])}</li>"); continue
        # plain paragraph
        close_lists()
        cls = ' class="lead"' if "편집장" in section and not in_details else ""
        if out and out[-1].startswith("<h3>"):
            plain = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", line)
            if len(plain) > 100:
                warnings.append(f"{len(plain)}자: {plain[:40]}…")
        out.append(f"<p{cls}>{inline(line)}</p>")
    close_lists()
    doc = ("<!doctype html>\n<html lang=\"ko\">\n<head>\n<meta charset=\"utf-8\">\n"
           "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n"
           f"<title>{html.escape(title)}</title>\n{style_block()}\n</head>\n<body><main>\n"
           + "\n".join(out) + "\n</main></body>\n</html>\n")
    return doc, warnings


def main():
    src = Path(sys.argv[1])
    dst = Path(sys.argv[2]) if len(sys.argv) > 2 else src.with_suffix(".html")
    doc, warnings = convert(src.read_text(encoding="utf-8"))
    dst.write_text(doc, encoding="utf-8")
    print(f"saved {dst}")
    for w in warnings:
        print("요약 100자 초과:", w)


if __name__ == "__main__":
    main()
