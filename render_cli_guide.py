#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 CLI_GUIDE.md 渲染为单文件 HTML 说明（仅标准库）。"""
import html
import re
from pathlib import Path

BASE = Path(__file__).resolve().parent
SRC = BASE / "CLI_GUIDE.md"
DST = BASE / "CLI_GUIDE.html"


def inline(text):
    s = html.escape(text, quote=False)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    return s


def render(md):
    lines = md.splitlines()
    out, i = [], 0
    while i < len(lines):
        line = lines[i].strip()
        if not line:
            i += 1
            continue
        if line.startswith("```"):
            i += 1
            block = []
            while i < len(lines) and not lines[i].strip().startswith("```"):
                block.append(lines[i])
                i += 1
            i += 1
            out.append("<pre>" + html.escape("\n".join(block), quote=False) + "</pre>")
            continue
        if line.startswith("|") and i + 1 < len(lines) and re.match(r"^\|[\s:\-|]+\|$", lines[i + 1].strip()):
            header = [c.strip() for c in line.strip("|").split("|")]
            i += 2
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            th = "".join("<th>%s</th>" % inline(c) for c in header)
            trs = "".join("<tr>" + "".join("<td>%s</td>" % inline(c) for c in r) + "</tr>" for r in rows)
            out.append("<table><thead><tr>%s</tr></thead><tbody>%s</tbody></table>" % (th, trs))
            continue
        if line.startswith("> "):
            out.append("<blockquote>%s</blockquote>" % inline(line[2:]))
            i += 1
            continue
        m = re.match(r"^(#{1,3})\s+(.*)$", line)
        if m:
            lvl = len(m.group(1))
            out.append("<h%d>%s</h%d>" % (lvl, inline(m.group(2)), lvl))
            i += 1
            continue
        if line.startswith("- "):
            items = []
            while i < len(lines) and lines[i].strip().startswith("- "):
                items.append("<li>%s</li>" % inline(lines[i].strip()[2:]))
                i += 1
            out.append("<ul>" + "".join(items) + "</ul>")
            continue
        para = [line]
        i += 1
        while i < len(lines) and lines[i].strip() and not re.match(
                r"^(#{1,3}\s|\||> |- |```)", lines[i].strip()):
            para.append(lines[i].strip())
            i += 1
        out.append("<p>%s</p>" % inline(" ".join(para)))
    return "\n".join(out)


def main():
    body = render(SRC.read_text(encoding="utf-8"))
    doc = """<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>旅行规划助手 · --server 与 --env 用法说明</title><style>
body{margin:0;padding:28px 16px;background:#f4f7fb;color:#1f2329;
font:15px/1.75 -apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei",sans-serif}
main{max-width:1080px;margin:0 auto;background:#fff;border:1px solid #e2e8f0;border-radius:12px;padding:30px 36px}
h1{font-size:24px;color:#1e3a8a;margin:0 0 14px;border-bottom:3px solid #1d4ed8;padding-bottom:10px}
h2{font-size:19px;color:#1e3a8a;margin:30px 0 12px;border-left:4px solid #1d4ed8;padding-left:10px}
h3{font-size:16px;color:#1d4ed8;margin:22px 0 8px}
p{margin:0 0 13px;text-align:justify}ul{padding-left:22px}li{margin-bottom:6px}
table{border-collapse:collapse;width:100%;margin:10px 0 18px;font-size:13.5px}
th,td{border:1px solid #e2e8f0;padding:8px 10px;text-align:left;vertical-align:top}
th{background:#eff6ff;color:#1e3a8a;font-weight:600;white-space:nowrap}
tr:nth-child(even) td{background:#fafcff}
code{background:#f1f5f9;border:1px solid #e2e8f0;border-radius:4px;padding:1px 5px;font:12.5px Consolas,monospace}
pre{background:#f8fafc;border:1px solid #e2e8f0;border-radius:8px;padding:12px 14px;overflow:auto;font:13px/1.6 Consolas,monospace}
blockquote{margin:12px 0;padding:8px 14px;background:#fffbeb;border-left:3px solid #f59e0b;color:#78350f}
strong{color:#1e3a8a}
</style></head><body><main>
""" + body + "\n</main></body></html>\n"
    DST.write_text(doc, encoding="utf-8")
    print("[render]", DST, len(doc), "chars")


if __name__ == "__main__":
    main()
