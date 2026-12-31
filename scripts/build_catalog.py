#!/usr/bin/env python3
"""
NihiPerfCAD Community Library Catalog & Individual ZIP Builder (Python 3.11+, zero deps).

Generates:
  - <out>/zips/board/<board_id>.zip
  - <out>/zips/component/<category>__<component_id>.zip
  - <out>/previews/<kind>/<slug>.svg   (auto-rendered 2D preview)
  - <out>/catalog.json                 (machine-readable index for apps/scripts)
  - <out>/index.html                   (searchable, filterable static web catalog)
"""

from __future__ import annotations

import argparse
import json
import math
import shutil
import tomllib
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_URL = "https://github.com/nihinihikun/NihiPerfCAD-Community-Library"
APP_REPO_URL = "https://github.com/nihinihikun/NihiPerfCAD"


def rgba_css(col: list[int] | None, default: str = "none") -> str:
    if not isinstance(col, list) or len(col) != 4:
        return default
    r, g, b, a = col
    if a >= 255:
        return f"rgb({r},{g},{b})"
    return f"rgba({r},{g},{b},{a / 255.0:.3f})"


def extract_meta(data: dict[str, Any]) -> tuple[str, str]:
    c = data.get("community")
    if isinstance(c, dict):
        author = str(data.get("author") or c.get("author") or "community").strip()
        lic = str(data.get("license") or c.get("license") or "MIT").strip()
    else:
        author = str(data.get("author") or "community").strip()
        lic = str(data.get("license") or "MIT").strip()
    return author, lic


def render_component_svg(data: dict[str, Any]) -> str:
    pins = data.get("pins") or []
    graphics = data.get("graphics") or []
    vspan = bool(data.get("variable_span", False))
    param = data.get("parametric")

    # Materialize simple parametric header/socket for preview
    if isinstance(param, dict):
        rows = max(1, min(2, int(param.get("default_rows", 1))))
        cols = max(1, min(16, int(param.get("default_cols", 4))))
        pitch = int(param.get("pitch_um", 2540))
        half = pitch // 2
        is_sock = param.get("kind") == "pin_socket"
        pins = [
            {"number": str(c * rows + r + 1), "pos": {"x": c * pitch, "y": r * pitch}}
            for c in range(cols)
            for r in range(rows)
        ]
        graphics = [
            {
                "kind": "rect",
                "min": {"x": -half, "y": -half},
                "max": {"x": (cols - 1) * pitch + half, "y": (rows - 1) * pitch + half},
                "fill": [24, 28, 36, 255] if is_sock else [36, 42, 54, 255],
                "stroke": [148, 163, 184, 255],
                "stroke_width_um": 200,
                "corner_radius_um": 180,
            }
        ]

    xs: list[float] = []
    ys: list[float] = []
    for p in pins:
        pos = p.get("pos") or {}
        if "x" in pos and "y" in pos:
            xs.append(pos["x"] / 1000.0)
            ys.append(pos["y"] / 1000.0)

    if vspan and len(pins) >= 2:
        p0 = pins[0]["pos"]
        p1 = pins[1]["pos"]
        bw = max(1.2, int(data.get("span_body_width_um", 2400)) / 1000.0)
        xs.extend([p0["x"] / 1000.0 - bw, p1["x"] / 1000.0 + bw])
        ys.extend([p0["y"] / 1000.0 - bw, p1["y"] / 1000.0 + bw])
    else:
        for g in graphics:
            gk = g.get("kind")
            if gk == "rect":
                xs.extend([g["min"]["x"] / 1000.0, g["max"]["x"] / 1000.0])
                ys.extend([g["min"]["y"] / 1000.0, g["max"]["y"] / 1000.0])
            elif gk == "circle":
                r = g["radius_um"] / 1000.0
                xs.extend([g["center"]["x"] / 1000.0 - r, g["center"]["x"] / 1000.0 + r])
                ys.extend([g["center"]["y"] / 1000.0 - r, g["center"]["y"] / 1000.0 + r])
            elif gk == "line":
                xs.extend([g["start"]["x"] / 1000.0, g["end"]["x"] / 1000.0])
                ys.extend([g["start"]["y"] / 1000.0, g["end"]["y"] / 1000.0])
            elif gk == "polyline":
                for pt in g.get("points", []):
                    xs.append(pt["x"] / 1000.0)
                    ys.append(pt["y"] / 1000.0)

    if not xs or not ys:
        xs, ys = [-3.0, 3.0], [-3.0, 3.0]

    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    w = max(max_x - min_x, 3.0)
    h = max(max_y - min_y, 3.0)
    pad = max(w, h) * 0.22 + 1.2
    vx, vy, vw, vh = min_x - pad, min_y - pad, w + pad * 2, h + pad * 2

    elems: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vx:.2f} {vy:.2f} {vw:.2f} {vh:.2f}" width="240" height="160">',
        f'  <rect x="{vx:.2f}" y="{vy:.2f}" width="{vw:.2f}" height="{vh:.2f}" fill="#1b4d33"/>',
    ]

    # Subtle 2.54mm perfboard hole grid in background
    gx0 = math.floor(vx / 2.54) * 2.54
    gy0 = math.floor(vy / 2.54) * 2.54
    gx = gx0
    while gx <= vx + vw:
        gy = gy0
        while gy <= vy + vh:
            elems.append(f'  <circle cx="{gx:.2f}" cy="{gy:.2f}" r="0.72" fill="#c99546" opacity="0.45"/>')
            elems.append(f'  <circle cx="{gx:.2f}" cy="{gy:.2f}" r="0.38" fill="#0f172a" opacity="0.65"/>')
            gy += 2.54
        gx += 2.54

    if vspan and len(pins) >= 2:
        x1, y1 = pins[0]["pos"]["x"] / 1000.0, pins[0]["pos"]["y"] / 1000.0
        x2, y2 = pins[1]["pos"]["x"] / 1000.0, pins[1]["pos"]["y"] / 1000.0
        elems.append(f'  <line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="#cbd5e1" stroke-width="0.6" stroke-linecap="round"/>')
        mx, my = (x1 + x2) * 0.5, (y1 + y2) * 0.5
        ang = math.degrees(math.atan2(y2 - y1, x2 - x1))
        bl = min(int(data.get("span_body_length_um", 6200)) / 1000.0, math.hypot(x2 - x1, y2 - y1) * 0.78)
        bw = max(1.2, int(data.get("span_body_width_um", 2400)) / 1000.0)
        bcol = rgba_css(data.get("span_body_color"), "#d6b88a")
        elems.append(f'  <g transform="translate({mx:.2f},{my:.2f}) rotate({ang:.1f})">')
        elems.append(f'    <rect x="{-bl/2:.2f}" y="{-bw/2:.2f}" width="{bl:.2f}" height="{bw:.2f}" rx="0.5" fill="{bcol}" stroke="#1e293b" stroke-width="0.22"/>')
        if data.get("polarity_band_color"):
            pcol = rgba_css(data["polarity_band_color"], "#e2e8f0")
            elems.append(f'    <rect x="{bl*0.22:.2f}" y="{-bw/2:.2f}" width="{bl*0.16:.2f}" height="{bw:.2f}" fill="{pcol}"/>')
        elems.append("  </g>")
    else:
        for g in graphics:
            gk = g.get("kind")
            sw = max(0.15, int(g.get("stroke_width_um", 200)) / 1000.0)
            if gk == "rect":
                x0 = min(g["min"]["x"], g["max"]["x"]) / 1000.0
                y0 = min(g["min"]["y"], g["max"]["y"]) / 1000.0
                rw = abs(g["max"]["x"] - g["min"]["x"]) / 1000.0
                rh = abs(g["max"]["y"] - g["min"]["y"]) / 1000.0
                rx = int(g.get("corner_radius_um", 0)) / 1000.0
                elems.append(
                    f'  <rect x="{x0:.2f}" y="{y0:.2f}" width="{rw:.2f}" height="{rh:.2f}" rx="{rx:.2f}" '
                    f'fill="{rgba_css(g.get("fill"))}" stroke="{rgba_css(g.get("stroke"))}" stroke-width="{sw:.2f}"/>'
                )
            elif gk == "circle":
                cx = g["center"]["x"] / 1000.0
                cy = g["center"]["y"] / 1000.0
                r = g["radius_um"] / 1000.0
                elems.append(
                    f'  <circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r:.2f}" '
                    f'fill="{rgba_css(g.get("fill"))}" stroke="{rgba_css(g.get("stroke"))}" stroke-width="{sw:.2f}"/>'
                )
            elif gk == "line":
                elems.append(
                    f'  <line x1="{g["start"]["x"]/1000:.2f}" y1="{g["start"]["y"]/1000:.2f}" '
                    f'x2="{g["end"]["x"]/1000:.2f}" y2="{g["end"]["y"]/1000:.2f}" '
                    f'stroke="{rgba_css(g.get("stroke"), "#fff")}" stroke-width="{sw:.2f}" stroke-linecap="round"/>'
                )
            elif gk == "polyline":
                pts = " ".join(f'{p["x"]/1000:.2f},{p["y"]/1000:.2f}' for p in g.get("points", []))
                tag = "polygon" if g.get("closed") else "polyline"
                elems.append(
                    f'  <{tag} points="{pts}" fill="{rgba_css(g.get("fill"))}" '
                    f'stroke="{rgba_css(g.get("stroke"), "#fff")}" stroke-width="{sw:.2f}"/>'
                )

    for p in pins:
        px = p["pos"]["x"] / 1000.0
        py = p["pos"]["y"] / 1000.0
        fill = "#f59e0b" if str(p.get("number")) == "1" else "#e2e8f0"
        elems.append(f'  <circle cx="{px:.2f}" cy="{py:.2f}" r="0.56" fill="{fill}" stroke="#0f172a" stroke-width="0.16"/>')

    elems.append("</svg>")
    return "\n".join(elems)


def render_board_svg(data: dict[str, Any]) -> str:
    outline = data.get("outline") or {}
    shape = outline.get("shape", "rect")
    bcol = rgba_css(data.get("board_color"), "#1e6b45")

    if shape == "circle":
        r = outline.get("diameter_um", 50000) / 2000.0
        cx = outline.get("center", {}).get("x", 0) / 1000.0
        cy = outline.get("center", {}).get("y", 0) / 1000.0
        min_x, min_y, max_x, max_y = cx - r, cy - r, cx + r, cy + r
    elif shape == "polygon":
        pts = outline.get("points") or []
        xs = [p["x"] / 1000.0 for p in pts] or [0.0, 50.0]
        ys = [p["y"] / 1000.0 for p in pts] or [0.0, 50.0]
        min_x, min_y, max_x, max_y = min(xs), min(ys), max(xs), max(ys)
    else:
        min_x, min_y = 0.0, 0.0
        max_x = outline.get("width_um", 72000) / 1000.0
        max_y = outline.get("height_um", 47000) / 1000.0

    w = max(max_x - min_x, 10.0)
    h = max(max_y - min_y, 10.0)
    pad = max(w, h) * 0.08 + 2.0
    vx, vy, vw, vh = min_x - pad, min_y - pad, w + pad * 2, h + pad * 2

    elems = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vx:.2f} {vy:.2f} {vw:.2f} {vh:.2f}" width="240" height="160">',
        f'  <rect x="{vx:.2f}" y="{vy:.2f}" width="{vw:.2f}" height="{vh:.2f}" fill="#0f172a"/>',
    ]

    if shape == "circle":
        elems.append(f'  <circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r:.2f}" fill="{bcol}" stroke="#334155" stroke-width="0.6"/>')
    elif shape == "polygon":
        pts_str = " ".join(f'{p["x"]/1000:.2f},{p["y"]/1000:.2f}' for p in outline.get("points", []))
        elems.append(f'  <polygon points="{pts_str}" fill="{bcol}" stroke="#334155" stroke-width="0.6"/>')
    else:
        rx = outline.get("corner_radius_um", 1000) / 1000.0
        elems.append(f'  <rect x="0" y="0" width="{w:.2f}" height="{h:.2f}" rx="{rx:.2f}" fill="{bcol}" stroke="#334155" stroke-width="0.6"/>')

    # Sample holes (stride if very dense so SVG stays tiny)
    for g in data.get("hole_grids") or []:
        cols = int(g.get("cols", 0))
        rows = int(g.get("rows", 0))
        ox = g.get("origin_x_um", 0) / 1000.0
        oy = g.get("origin_y_um", 0) / 1000.0
        px = g.get("pitch_x_um", 2540) / 1000.0
        py = g.get("pitch_y_um", 2540) / 1000.0
        step = 2 if cols * rows > 900 else 1
        for c in range(0, cols, step):
            for r in range(0, rows, step):
                hx, hy = ox + c * px, oy + r * py
                elems.append(f'  <circle cx="{hx:.2f}" cy="{hy:.2f}" r="0.72" fill="#d8a652"/>')
                elems.append(f'  <circle cx="{hx:.2f}" cy="{hy:.2f}" r="0.38" fill="#0f172a"/>')

    for mh in data.get("mounting_holes") or []:
        mx = mh["pos"]["x"] / 1000.0
        my = mh["pos"]["y"] / 1000.0
        mr = mh.get("diameter_um", 3200) / 2000.0
        elems.append(f'  <circle cx="{mx:.2f}" cy="{my:.2f}" r="{mr:.2f}" fill="#f8fafc" stroke="#475569" stroke-width="0.3"/>')

    elems.append("</svg>")
    return "\n".join(elems)


def make_zip_for_folder(folder_abs: Path, kind: str, rel_folder: str, zip_out: Path) -> int:
    zip_out.parent.mkdir(parents=True, exist_ok=True)
    folder_name = folder_abs.name
    if kind == "board":
        dest_hint = f"library/board/{folder_name}/"
        list_file = "library/board_list.txt"
        list_line = f"board/{folder_name}"
    else:
        cat_slug = rel_folder.split("/")[1]
        dest_hint = f"library/component/{cat_slug}/{folder_name}/"
        list_file = "library/component_list.txt"
        list_line = f"component/{cat_slug}/{folder_name}"

    install_txt = (
        f"NihiPerfCAD Community Library - Installation Guide\n"
        f"==================================================\n\n"
        f"[日本語]\n"
        f"1. この ZIP を展開し，`{folder_name}` フォルダを NihiPerfCAD の `{dest_hint}` へコピーしてください．\n"
        f"2. `{list_file}` の末尾に次の 1 行を追記してください：\n"
        f"   {list_line}\n"
        f"3. NihiPerfCAD でメニュー「ライブラリ -> 再読み込み」を実行すると利用可能になります．\n\n"
        f"[English]\n"
        f"1. Extract this ZIP and copy the `{folder_name}` folder into `{dest_hint}`.\n"
        f"2. Append this line to `{list_file}`:\n"
        f"   {list_line}\n"
        f"3. Click 'Library -> Reload' in NihiPerfCAD.\n\n"
        f"[简体中文]\n"
        f"1. 解压此 ZIP，将 `{folder_name}` 文件夹复制到 NihiPerfCAD 的 `{dest_hint}` 目录。\n"
        f"2. 在 `{list_file}` 末尾追加以下一行：\n"
        f"   {list_line}\n"
        f"3. 在 NihiPerfCAD 中点击菜单「库 -> 重新加载」即可使用。\n"
    )

    with zipfile.ZipFile(zip_out, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for fp in sorted(p for p in folder_abs.rglob("*") if p.is_file()):
            arcname = f"{folder_name}/{fp.relative_to(folder_abs).as_posix()}"
            zf.write(fp, arcname)
        zf.writestr("HOW_TO_INSTALL.txt", install_txt.encode("utf-8"))

    return zip_out.stat().st_size


def build_html(catalog: dict[str, Any]) -> str:
    data_json = json.dumps(catalog, ensure_ascii=False).replace("</", "<\\/")
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>NihiPerfCAD Community Library Catalog</title>
  <style>
    :root {{
      --bg: #0f172a; --card: #1e293b; --border: #334155;
      --text: #f1f5f9; --muted: #94a3b8; --accent: #38bdf8; --accent2: #22c55e;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0; font-family: system-ui, -apple-system, "Segoe UI", "Noto Sans JP", "Noto Sans SC", sans-serif;
      background: var(--bg); color: var(--text); line-height: 1.5;
    }}
    header {{
      background: linear-gradient(135deg, #0f172a 0%, #172554 100%);
      border-bottom: 1px solid var(--border); padding: 24px 20px 28px;
    }}
    .wrap {{ max-width: 1200px; margin: 0 auto; }}
    .head-row {{
      display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 12px;
      margin-bottom: 8px;
    }}
    h1 {{ margin: 0; font-size: 1.8rem; }}
    .lang-switch {{ display: flex; gap: 6px; }}
    .lang-switch button {{
      background: #1e293b; color: var(--muted); border: 1px solid var(--border);
      border-radius: 999px; padding: 5px 12px; cursor: pointer; font-size: 0.82rem; font-weight: 600;
    }}
    .lang-switch button.active {{ background: var(--accent); color: #0f172a; border-color: var(--accent); }}
    .sub {{ color: var(--muted); margin: 0 0 14px; font-size: 0.95rem; }}
    .top-links a {{
      display: inline-block; margin-right: 10px; margin-bottom: 6px; padding: 6px 12px;
      border-radius: 8px; background: #1e293b; border: 1px solid var(--border);
      color: var(--text); text-decoration: none; font-size: 0.88rem;
    }}
    .top-links a:hover {{ border-color: var(--accent); color: var(--accent); }}
    .controls {{
      display: flex; flex-wrap: wrap; gap: 10px; margin: 20px 0; align-items: center;
    }}
    input[type="search"], select {{
      background: var(--card); color: var(--text); border: 1px solid var(--border);
      border-radius: 8px; padding: 9px 12px; font-size: 0.95rem;
    }}
    input[type="search"] {{ flex: 1; min-width: 240px; }}
    .tabs button {{
      background: var(--card); color: var(--muted); border: 1px solid var(--border);
      border-radius: 8px; padding: 8px 14px; cursor: pointer; font-weight: 600;
    }}
    .tabs button.active {{ background: var(--accent); color: #0f172a; border-color: var(--accent); }}
    .stats {{ color: var(--muted); font-size: 0.88rem; margin-bottom: 14px; }}
    .grid {{
      display: grid; grid-template-columns: repeat(auto-fill, minmax(290px, 1fr)); gap: 16px;
    }}
    .card {{
      background: var(--card); border: 1px solid var(--border); border-radius: 12px;
      overflow: hidden; display: flex; flex-direction: column;
    }}
    .preview {{
      background: #0b1324; height: 160px; display: flex; align-items: center; justify-content: center;
      border-bottom: 1px solid var(--border); padding: 8px;
    }}
    .preview img {{ max-width: 100%; max-height: 100%; object-fit: contain; }}
    .body {{ padding: 14px; flex: 1; display: flex; flex-direction: column; gap: 8px; }}
    .title {{ font-weight: 700; font-size: 1.02rem; }}
    .id-line {{ font-family: ui-monospace, Consolas, monospace; font-size: 0.8rem; color: var(--accent); }}
    .desc {{ color: var(--muted); font-size: 0.86rem; flex: 1; }}
    .badges {{ display: flex; flex-wrap: wrap; gap: 6px; }}
    .badge {{
      font-size: 0.74rem; padding: 2px 8px; border-radius: 999px;
      background: #0f172a; border: 1px solid var(--border); color: #cbd5e1;
    }}
    .actions {{ display: flex; gap: 8px; margin-top: 6px; }}
    .btn-dl {{
      flex: 1; text-align: center; background: var(--accent2); color: #052e16;
      font-weight: 700; text-decoration: none; padding: 8px 10px; border-radius: 8px; font-size: 0.88rem;
    }}
    .btn-dl:hover {{ filter: brightness(1.08); }}
    .btn-copy, .btn-src {{
      background: #0f172a; color: var(--text); border: 1px solid var(--border);
      padding: 8px 10px; border-radius: 8px; cursor: pointer; text-decoration: none; font-size: 0.82rem;
    }}
    .empty {{
      background: var(--card); border: 1px dashed var(--border); border-radius: 12px;
      padding: 36px 20px; text-align: center; color: var(--muted);
    }}
    footer {{ text-align: center; color: var(--muted); font-size: 0.82rem; padding: 32px 16px; }}
  </style>
</head>
<body>
  <header>
    <div class="wrap">
      <div class="head-row">
        <h1>NihiPerfCAD Community Library</h1>
        <div class="lang-switch" role="group" aria-label="Language">
          <button id="lang-ja" onclick="setLang('ja')">日本語</button>
          <button id="lang-en" onclick="setLang('en')">English</button>
          <button id="lang-zh" onclick="setLang('zh')">简体中文</button>
        </div>
      </div>
      <p id="sub" class="sub"></p>
      <div class="top-links">
        <a id="lnk-app" href="{APP_REPO_URL}" target="_blank" rel="noopener"></a>
        <a id="lnk-repo" href="{REPO_URL}" target="_blank" rel="noopener"></a>
        <a id="lnk-contrib" href="{REPO_URL}/blob/main/CONTRIBUTING.md" target="_blank" rel="noopener"></a>
        <a href="catalog.json" target="_blank" rel="noopener">catalog.json</a>
      </div>
    </div>
  </header>

  <main class="wrap" style="padding: 0 20px;">
    <div class="controls">
      <div class="tabs">
        <button id="tab-all" class="active" onclick="setKind('all')"></button>
        <button id="tab-component" onclick="setKind('component')"></button>
        <button id="tab-board" onclick="setKind('board')"></button>
      </div>
      <input id="q" type="search" oninput="render()" />
      <select id="cat" onchange="render()"></select>
    </div>
    <div id="stats" class="stats"></div>
    <div id="grid" class="grid"></div>
  </main>

  <footer>
    <span id="foot-label"></span> <span id="updated"></span>
  </footer>

  <script>
    const CATALOG = {data_json};
    const REPO_URL = "{REPO_URL}";
    const I18N = {{
      ja: {{
        htmlLang: 'ja',
        sub: 'コミュニティ投稿のユニバーサル基板・電子部品ライブラリを 1 個ずつ ZIP ダウンロードできます．',
        app: 'NihiPerfCAD 本体',
        repo: 'GitHub リポジトリ',
        contrib: 'ライブラリを投稿する (PR)',
        contribUrl: REPO_URL + '/blob/main/CONTRIBUTING.md',
        tabAll: 'すべて',
        tabComp: '部品',
        tabBoard: '基板',
        searchPh: 'キーワード検索（部品名・日本語名・ID・作者・型番...）',
        allCats: '全カテゴリ',
        stats: (f, tot, c, b) => `表示: ${{f}} 件 / 登録合計: ${{tot}} 件（部品 ${{c}}・基板 ${{b}}）`,
        emptyTitle: '該当するライブラリがありません',
        emptyBody: (url) => `まだライブラリが登録されていないか，検索条件に一致する項目がありません．<br/><a href="${{url}}" style="color:#38bdf8;">CONTRIBUTING.md</a> に沿って最初のライブラリを PR 投稿してみてください！`,
        boardBadge: '基板',
        copyPath: 'パスコピー',
        copyTitle: 'list.txt 追記行をコピー',
        copied: 'コピー済',
        footer: 'GitHub Actions により自動生成 · 更新:',
      }},
      en: {{
        htmlLang: 'en',
        sub: 'Browse and 1-click download individual ZIP packages of community-contributed NihiPerfCAD boards and components.',
        app: 'NihiPerfCAD App',
        repo: 'GitHub Repository',
        contrib: 'Submit a Library (PR)',
        contribUrl: REPO_URL + '/blob/main/CONTRIBUTING.en.md',
        tabAll: 'All',
        tabComp: 'Components',
        tabBoard: 'Boards',
        searchPh: 'Search by name, ID, category, author, footprint...',
        allCats: 'All Categories',
        stats: (f, tot, c, b) => `Showing ${{f}} of ${{tot}} libraries (${{c}} components · ${{b}} boards)`,
        emptyTitle: 'No matching libraries found',
        emptyBody: (url) => `No libraries are published yet, or none match your search.<br/>Follow <a href="${{url}}" style="color:#38bdf8;">CONTRIBUTING.en.md</a> to submit a Pull Request!`,
        boardBadge: 'Board',
        copyPath: 'Copy Path',
        copyTitle: 'Copy relative path for list.txt',
        copied: 'Copied',
        footer: 'Generated automatically by GitHub Actions · Updated:',
      }},
      zh: {{
        htmlLang: 'zh-CN',
        sub: '按需浏览并一键单独下载社区贡献的 NihiPerfCAD 洞洞板与电子元件库 ZIP 包。',
        app: 'NihiPerfCAD 主程序',
        repo: 'GitHub 仓库',
        contrib: '贡献元件/电路板库 (PR)',
        contribUrl: REPO_URL + '/blob/main/CONTRIBUTING.zh-CN.md',
        tabAll: '全部',
        tabComp: '元件',
        tabBoard: '电路板',
        searchPh: '关键词搜索（名称、ID、分类、作者、封装...）',
        allCats: '全部分类',
        stats: (f, tot, c, b) => `显示 ${{f}} / 共 ${{tot}} 个库（元件 ${{c}} · 电路板 ${{b}}）`,
        emptyTitle: '未找到匹配的库',
        emptyBody: (url) => `尚未收录库文件，或没有符合搜索条件的条目。<br/>欢迎按照 <a href="${{url}}" style="color:#38bdf8;">CONTRIBUTING.zh-CN.md</a> 提交第一个 PR！`,
        boardBadge: '电路板',
        copyPath: '复制路径',
        copyTitle: '复制用于 list.txt 的相对路径',
        copied: '已复制',
        footer: '由 GitHub Actions 自动生成 · 更新时间:',
      }},
    }};

    function detectInitialLang() {{
      try {{
        const saved = localStorage.getItem('nihiperfcad_catalog_lang');
        if (saved && I18N[saved]) return saved;
      }} catch {{}}
      const nav = (navigator.language || 'en').toLowerCase();
      if (nav.startsWith('ja')) return 'ja';
      if (nav.startsWith('zh')) return 'zh';
      return 'en';
    }}

    let currentLang = detectInitialLang();
    let currentKind = 'all';

    document.getElementById('updated').textContent = CATALOG.generated_at;
    const catSel = document.getElementById('cat');
    const cats = [...new Set(CATALOG.items.map(i => i.category).filter(Boolean))].sort();

    function populateCategories() {{
      const prev = catSel.value;
      catSel.innerHTML = '';
      const optAll = document.createElement('option');
      optAll.value = '';
      optAll.textContent = I18N[currentLang].allCats;
      catSel.appendChild(optAll);
      for (const c of cats) {{
        const opt = document.createElement('option');
        opt.value = c; opt.textContent = c;
        catSel.appendChild(opt);
      }}
      catSel.value = prev;
    }}

    function applyStaticI18n() {{
      const t = I18N[currentLang];
      document.documentElement.lang = t.htmlLang;
      document.getElementById('sub').textContent = t.sub;
      document.getElementById('lnk-app').textContent = t.app;
      document.getElementById('lnk-repo').textContent = t.repo;
      const contribEl = document.getElementById('lnk-contrib');
      contribEl.textContent = t.contrib;
      contribEl.href = t.contribUrl;
      document.getElementById('tab-all').textContent = t.tabAll;
      document.getElementById('tab-component').textContent = t.tabComp;
      document.getElementById('tab-board').textContent = t.tabBoard;
      document.getElementById('q').placeholder = t.searchPh;
      document.getElementById('foot-label').textContent = t.footer;
      for (const l of ['ja', 'en', 'zh']) {{
        document.getElementById('lang-' + l).classList.toggle('active', l === currentLang);
      }}
      populateCategories();
    }}

    function setLang(l) {{
      if (!I18N[l]) return;
      currentLang = l;
      try {{ localStorage.setItem('nihiperfcad_catalog_lang', l); }} catch {{}}
      applyStaticI18n();
      render();
    }}

    function setKind(k) {{
      currentKind = k;
      for (const id of ['all', 'component', 'board']) {{
        document.getElementById('tab-' + id).classList.toggle('active', id === k);
      }}
      render();
    }}

    function esc(s) {{
      return String(s || '').replace(/[&<>"']/g, m => ({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}})[m]);
    }}

    function pickLocalized(base, map) {{
      if (!map || typeof map !== 'object') return base || '';
      if (currentLang === 'ja' && map.ja) return map.ja !== base ? `${{base}} / ${{map.ja}}` : base;
      if (currentLang === 'zh') {{
        const zh = map['zh-CN'] || map['zh-Hans'] || map.zh;
        if (zh) return zh !== base ? `${{base}} / ${{zh}}` : base;
      }}
      if (currentLang === 'en' && map.en) return map.en;
      return base || '';
    }}

    function pickDesc(base, map) {{
      if (map && typeof map === 'object') {{
        if (currentLang === 'ja' && map.ja) return map.ja;
        if (currentLang === 'zh' && (map['zh-CN'] || map.zh)) return map['zh-CN'] || map.zh;
        if (currentLang === 'en' && map.en) return map.en;
      }}
      return base || '—';
    }}

    function copyLine(btn, text) {{
      navigator.clipboard.writeText(text).then(() => {{
        const orig = btn.textContent;
        btn.textContent = I18N[currentLang].copied;
        setTimeout(() => btn.textContent = orig, 1400);
      }});
    }}

    function render() {{
      const t = I18N[currentLang];
      const q = document.getElementById('q').value.trim().toLowerCase();
      const cat = document.getElementById('cat').value;
      const filtered = CATALOG.items.filter(it => {{
        if (currentKind !== 'all' && it.kind !== currentKind) return false;
        if (cat && it.category !== cat) return false;
        if (!q) return true;
        const i18nVals = [
          ...Object.values(it.name_i18n || {{}}),
          ...Object.values(it.description_i18n || {{}}),
        ];
        const hay = [it.id, it.name, it.name_ja, it.category, it.description, it.author, ...i18nVals, ...(it.kicad_footprints || [])].join(' ').toLowerCase();
        return hay.includes(q);
      }});

      document.getElementById('stats').textContent =
        t.stats(filtered.length, CATALOG.items.length, CATALOG.component_count, CATALOG.board_count);

      const grid = document.getElementById('grid');
      if (filtered.length === 0) {{
        grid.innerHTML = `<div class="empty" style="grid-column: 1 / -1;">
          <p style="font-size:1.05rem; color:#f1f5f9; margin-top:0;">${{t.emptyTitle}}</p>
          <p>${{t.emptyBody(t.contribUrl)}}</p>
        </div>`;
        return;
      }}

      grid.innerHTML = filtered.map(it => `
        <article class="card">
          <div class="preview"><img src="${{esc(it.preview_svg)}}" alt="${{esc(it.name)}}" loading="lazy"/></div>
          <div class="body">
            <div class="title">${{esc(pickLocalized(it.name, it.name_i18n))}}</div>
            <div class="id-line">${{esc(it.id)}}</div>
            <div class="desc">${{esc(pickDesc(it.description, it.description_i18n))}}</div>
            <div class="badges">
              <span class="badge">${{it.kind === 'board' ? t.boardBadge : esc(it.category)}}</span>
              <span class="badge">${{esc(it.spec_badge)}}</span>
              <span class="badge">@${{esc(it.author)}}</span>
              <span class="badge">${{esc(it.license)}}</span>
            </div>
            <div class="actions">
              <a class="btn-dl" href="${{esc(it.zip_path)}}" download>⬇ ZIP (${{(it.zip_bytes / 1024).toFixed(1)}} KB)</a>
              <button class="btn-copy" title="${{esc(t.copyTitle)}}" onclick="copyLine(this, '${{esc(it.list_entry)}}')">${{esc(t.copyPath)}}</button>
              <a class="btn-src" href="${{REPO_URL}}/tree/main/${{esc(it.folder)}}" target="_blank" rel="noopener">GitHub</a>
            </div>
          </div>
        </article>
      `).join('');
    }}

    applyStaticI18n();
    render();
  </script>
</body>
</html>
"""


def build_catalog(repo_root: Path, out_dir: Path) -> None:
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / ".nojekyll").write_text("", encoding="utf-8")

    items: list[dict[str, Any]] = []
    board_count = 0
    comp_count = 0

    # Boards: board/<board_category>/<board_id>/board.toml
    board_cat_labels = {
        "akizuki": "Boards / Akizuki",
        "sunhayato": "Boards / Sunhayato",
        "commercial": "Boards / Commercial",
        "custom": "Boards / Custom",
    }
    board_root = repo_root / "board"
    if board_root.is_dir():
        for cat_dir in sorted(p for p in board_root.iterdir() if p.is_dir()):
            for folder in sorted(p for p in cat_dir.iterdir() if p.is_dir()):
                tp = folder / "board.toml"
                if not tp.is_file():
                    continue
                data = tomllib.loads(tp.read_text(encoding="utf-8"))
                rel = f"board/{cat_dir.name}/{folder.name}"
                bid = str(data.get("id") or folder.name)
                author, lic = extract_meta(data)
                slug = f"{cat_dir.name}__{folder.name}"
                zip_rel = f"zips/board/{slug}.zip"
                zip_bytes = make_zip_for_folder(folder, "board", rel, out_dir / zip_rel)

                prev_rel = f"previews/board/{slug}.svg"
                prev_abs = out_dir / prev_rel
                prev_abs.parent.mkdir(parents=True, exist_ok=True)
                prev_abs.write_text(render_board_svg(data), encoding="utf-8")

                ol = data.get("outline") or {}
                if ol.get("shape") == "rect":
                    spec = f"{ol.get('width_um', 0)/1000:.1f}×{ol.get('height_um', 0)/1000:.1f}mm"
                else:
                    spec = str(ol.get("shape", "board"))

                items.append({
                    "kind": "board",
                    "id": bid,
                    "name": str(data.get("name") or bid),
                    "name_ja": str((data.get("name_i18n") or {}).get("ja") or ""),
                    "name_i18n": dict(data.get("name_i18n") or {}),
                    "category": board_cat_labels.get(cat_dir.name, f"Boards / {cat_dir.name}"),
                    "description": str(data.get("description") or ""),
                    "description_i18n": dict(data.get("description_i18n") or {}),
                    "author": author,
                    "license": lic,
                    "folder": rel,
                    "list_entry": f"board/{folder.name}",
                    "zip_path": zip_rel,
                    "zip_bytes": zip_bytes,
                    "preview_svg": prev_rel,
                    "spec_badge": spec,
                    "kicad_footprints": [],
                })
                board_count += 1

    # Components
    comp_root = repo_root / "component"
    if comp_root.is_dir():
        for cat_dir in sorted(p for p in comp_root.iterdir() if p.is_dir()):
            for folder in sorted(p for p in cat_dir.iterdir() if p.is_dir()):
                tp = folder / "component.toml"
                if not tp.is_file():
                    continue
                data = tomllib.loads(tp.read_text(encoding="utf-8"))
                rel = f"component/{cat_dir.name}/{folder.name}"
                cid = str(data.get("id") or f"{cat_dir.name}/{folder.name}")
                author, lic = extract_meta(data)
                slug = f"{cat_dir.name}__{folder.name}"
                zip_rel = f"zips/component/{slug}.zip"
                zip_bytes = make_zip_for_folder(folder, "component", rel, out_dir / zip_rel)

                prev_rel = f"previews/component/{slug}.svg"
                prev_abs = out_dir / prev_rel
                prev_abs.parent.mkdir(parents=True, exist_ok=True)
                prev_abs.write_text(render_component_svg(data), encoding="utf-8")

                if data.get("parametric"):
                    spec = "Parametric"
                elif data.get("variable_span"):
                    spec = "Variable-span"
                else:
                    spec = f"{len(data.get('pins') or [])} pins"

                items.append({
                    "kind": "component",
                    "id": cid,
                    "name": str(data.get("name") or cid),
                    "name_ja": str((data.get("name_i18n") or {}).get("ja") or ""),
                    "name_i18n": dict(data.get("name_i18n") or {}),
                    "category": str(data.get("category") or cat_dir.name),
                    "description": str(data.get("description") or ""),
                    "description_i18n": dict(data.get("description_i18n") or {}),
                    "author": author,
                    "license": lic,
                    "folder": rel,
                    "list_entry": rel,
                    "zip_path": zip_rel,
                    "zip_bytes": zip_bytes,
                    "preview_svg": prev_rel,
                    "spec_badge": spec,
                    "kicad_footprints": list(data.get("kicad_footprints") or []),
                })
                comp_count += 1

    catalog = {
        "schema_version": 1,
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "board_count": board_count,
        "component_count": comp_count,
        "items": items,
    }
    (out_dir / "catalog.json").write_text(
        json.dumps(catalog, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (out_dir / "index.html").write_text(build_html(catalog), encoding="utf-8")
    print(f"Built catalog at {out_dir}: {board_count} boards, {comp_count} components")


def main() -> int:
    ap = argparse.ArgumentParser(description="Build NihiPerfCAD Community Library Web Catalog & ZIPs")
    ap.add_argument("--repo-root", type=Path, required=True)
    ap.add_argument("--out-dir", type=Path, required=True)
    args = ap.parse_args()
    build_catalog(args.repo_root.resolve(), args.out_dir.resolve())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
