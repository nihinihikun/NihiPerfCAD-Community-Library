#!/usr/bin/env python3
"""
NihiPerfCAD Community Library PR Validator (Zero external dependencies, Python 3.11+).

Always run from the trusted `main` branch checkout against the PR checkout directory.
Never executes any file from the PR. Optionally delegates an extra real-parser + 2D/3D check
to the official released `nihiperfcad-cli validate-library` binary when `--cli-bin` is provided.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import struct
import subprocess
import sys
import tomllib
from pathlib import Path
from typing import Any

# =============================================================================
# Policy Constants
# =============================================================================

ALLOWED_EXTENSIONS = {
    ".toml",
    ".png",
    ".svg",
    ".wrl",
    ".step",
    ".stp",
    ".kicad_mod",
    ".md",
}

ALLOWED_LICENSES = {
    "MIT",
    "CC0-1.0",
    "CC-BY-4.0",
    "CC-BY-SA-4.0",
    "Apache-2.0",
    "BSD-2-Clause",
    "BSD-3-Clause",
}

RECOMMENDED_CATEGORIES = {
    "Resistors",
    "Capacitors",
    "Diodes & LEDs",
    "Inductors",
    "Transistors & FETs",
    "ICs & Sockets",
    "Connectors & Headers",
    "Switches & Relays",
    "Power & DC-DC",
    "Modules & Dev Boards",
    "Custom",
    "Other",
}

ALLOWED_BOARD_TYPES = {
    "single_sided",
    "double_sided_pth",
    "double_sided_non_pth",
}

ALLOWED_BOARD_CATEGORIES = {
    "akizuki",
    "sunhayato",
    "commercial",
    "custom",
}

ALLOWED_COMPONENT_CATEGORIES = {
    "resistor",
    "capacitor",
    "diode",
    "inductor",
    "transistor",
    "ic",
    "connector",
    "switch",
    "dcdc",
    "mcu_board",
    "sensor",
    "display",
    "module",
    "other",
}

ALLOWED_GRAPHIC_KINDS = {"rect", "circle", "line", "polyline", "text"}
ALLOWED_SIDES = {"top", "bottom"}

WINDOWS_RESERVED_NAMES = {
    "CON", "PRN", "AUX", "NUL",
    *(f"COM{i}" for i in range(1, 10)),
    *(f"LPT{i}" for i in range(1, 10)),
}

SAFE_SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{1,63}$")
SAFE_FILENAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
SAFE_AUTHOR_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?$")
SAFE_REF_PREFIX_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]{0,7}$")
DANGEROUS_SVG_RE = re.compile(
    r"(?i)<\s*script\b|javascript\s*:|\bon[a-z]+\s*=|<\s*foreignobject\b|<\s*iframe\b"
)
DANGEROUS_WRL_RE = re.compile(
    r"(?i)\bScript\s*\{|javascript\s*:|vrmlscript\s*:|https?://|ftp://"
)
DANGEROUS_MD_RE = re.compile(r"(?i)<\s*script\b|javascript\s*:|<\s*iframe\b")
UNSAFE_META_TEXT_RE = re.compile(r"[\r\n<>]|!\[|https?://", re.IGNORECASE)

MAX_FILE_BYTES = 2 * 1024 * 1024       # 2 MB per file
MAX_PR_TOTAL_BYTES = 10 * 1024 * 1024  # 10 MB per PR
MAX_FOLDERS_PER_PR = 5
MAX_FILES_PER_FOLDER = 20
MAX_INNER_DEPTH = 2
MAX_PNG_DIM = 2048

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
EXEC_MAGICS = (b"MZ", b"\x7fELF", b"\xca\xfe\xba\xbe", b"\xfe\xed\xfa\xce", b"\xfe\xed\xfa\xcf", b"PK\x03\x04")


# =============================================================================
# Helpers
# =============================================================================

def run_git(repo: Path, args: list[str]) -> str:
    p = subprocess.run(
        ["git", "-c", "core.quotepath=false", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if p.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {p.stderr.strip()}")
    return p.stdout


def safe_msg_val(val: Any, max_len: int = 80) -> str:
    """Sanitize untrusted values before embedding in backticked error/warning messages."""
    s = re.sub(r"[\r\n\t]+", " ", str(val))
    s = s.replace("`", "'").replace("<", "&lt;").replace(">", "&gt;")
    if len(s) > max_len:
        s = s[:max_len] + "..."
    return s


def get_git_tree_modes(repo: Path, ref: str) -> dict[str, str]:
    """Returns map of posix_path -> git mode (e.g. '100644', '100755', '120000', '160000')."""
    out = run_git(repo, ["ls-tree", "-r", ref])
    modes: dict[str, str] = {}
    for line in out.splitlines():
        if "\t" not in line:
            continue
        meta, path = line.split("\t", 1)
        parts = meta.split()
        if parts:
            modes[path.strip()] = parts[0]
    return modes


def parse_library_path(rel_path: str) -> tuple[str, str, str, str] | None:
    """
    Returns (kind, category_slug, folder_rel_path, inner_rel_path) if rel_path is inside
    `board/<board_cat>/<board_id>/...` or `component/<comp_cat>/<component_id>/...`, else None.
    """
    norm = rel_path.replace("\\", "/")
    parts = norm.split("/")
    if any(part in ("", ".", "..") for part in parts):
        return None
    if parts[0] in ("board", "component") and len(parts) >= 4:
        kind = parts[0]
        cat_slug = parts[1]
        item_id = parts[2]
        if not SAFE_SLUG_RE.match(cat_slug) or not SAFE_SLUG_RE.match(item_id):
            return None
        return (kind, cat_slug, f"{kind}/{cat_slug}/{item_id}", "/".join(parts[3:]))
    return None


def load_official_snapshot() -> dict[str, Any]:
    snap_path = Path(__file__).resolve().parent / "official_catalog_ids.json"
    if not snap_path.is_file():
        return {"board_ids": set(), "board_geom": {}, "component_ids": set(), "component_geom": {}}
    raw = json.loads(snap_path.read_text(encoding="utf-8"))
    return {
        "board_ids": {s.lower() for s in raw.get("board_ids", [])},
        "board_geom": raw.get("board_geom", {}),
        "component_ids": {s.lower() for s in raw.get("component_ids", [])},
        "component_geom": raw.get("component_geom", {}),
    }


def is_int(val: Any) -> bool:
    return isinstance(val, int) and not isinstance(val, bool)


def is_rgba(val: Any) -> bool:
    return isinstance(val, list) and len(val) == 4 and all(is_int(v) and 0 <= v <= 255 for v in val)


def is_coord(val: Any) -> bool:
    return (
        isinstance(val, dict)
        and is_int(val.get("x"))
        and is_int(val.get("y"))
        and abs(val["x"]) <= 2_000_000
        and abs(val["y"]) <= 2_000_000
    )


def extract_author_license(data: dict[str, Any]) -> tuple[str, str]:
    community = data.get("community")
    if isinstance(community, dict):
        author = str(data.get("author") or community.get("author") or "").strip()
        lic = str(data.get("license") or community.get("license") or "").strip()
    else:
        author = str(data.get("author") or "").strip()
        lic = str(data.get("license") or "").strip()
    return author, lic


def validate_safe_meta_text(
    rel_toml: str,
    field: str,
    val: Any,
    max_len: int,
    required: bool,
    fix_errors: list[str],
) -> str:
    if val is None:
        if required:
            fix_errors.append(f"`{rel_toml}`: 必須項目 `{field}` が未設定です")
        return ""
    if not isinstance(val, str):
        fix_errors.append(f"`{rel_toml}`: `{field}` は文字列で指定してください")
        return ""
    s = val.strip()
    if required and not s:
        fix_errors.append(f"`{rel_toml}`: 必須項目 `{field}` が空です")
        return ""
    if len(s) > max_len:
        fix_errors.append(f"`{rel_toml}`: `{field}` が長すぎます（上限 {max_len} 文字，現在 {len(s)} 文字）")
    if UNSAFE_META_TEXT_RE.search(s):
        fix_errors.append(
            f"`{rel_toml}`: `{field}` に改行・HTML タグ (`<` `>`)・Markdown 画像記法・URL は使用できません"
        )
    return s


def validate_i18n_map(rel_toml: str, field: str, val: Any, max_len: int, fix_errors: list[str]) -> None:
    if val is None:
        return
    if not isinstance(val, dict):
        fix_errors.append(f"`{rel_toml}`: `[{field}]` は文字列のキー・値テーブルで指定してください")
        return
    for lang_k, text_v in val.items():
        if not isinstance(lang_k, str) or not re.match(r"^[A-Za-z]{2}(?:-[A-Za-z]{2,4})?$", lang_k):
            fix_errors.append(f"`{rel_toml}`: `{field}` の言語コード `{lang_k}` が不正です（例: `ja`, `en`, `zh-CN`）")
        validate_safe_meta_text(rel_toml, f"{field}.{lang_k}", text_v, max_len, False, fix_errors)


def component_geometry_hash(data: dict[str, Any]) -> str:
    parametric = data.get("parametric")
    if isinstance(parametric, dict):
        payload = f"param:{parametric.get('kind')}:{parametric.get('pitch_um', 2540)}:{parametric.get('allow_dual_row', True)}"
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]

    pins = data.get("pins") or []
    coords = [
        (p["pos"]["x"], p["pos"]["y"])
        for p in pins
        if isinstance(p, dict) and is_coord(p.get("pos"))
    ]
    if not coords:
        return ""
    min_x = min(c[0] for c in coords)
    min_y = min(c[1] for c in coords)
    norm_pins = sorted((round((x - min_x) / 100), round((y - min_y) / 100)) for x, y in coords)
    vspan = bool(data.get("variable_span", False))
    body_l = round(int(data.get("span_body_length_um", 0)) / 500) if vspan else 0
    body_w = round(int(data.get("span_body_width_um", 0)) / 500) if vspan else 0
    payload = json.dumps(
        {"vspan": vspan, "pins": norm_pins, "bl": body_l, "bw": body_w},
        separators=(",", ":"),
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def board_geometry_hash(data: dict[str, Any]) -> str:
    outline = data.get("outline") or {}
    grids = data.get("hole_grids") or []
    grid_sig = sorted(
        (
            g.get("cols", 0),
            g.get("rows", 0),
            g.get("pitch_x_um", 2540),
            g.get("pitch_y_um", 2540),
        )
        for g in grids
        if isinstance(g, dict)
    )
    payload = json.dumps(
        {
            "shape": outline.get("shape"),
            "w": round(int(outline.get("width_um", 0)) / 500),
            "h": round(int(outline.get("height_um", 0)) / 500),
            "d": round(int(outline.get("diameter_um", 0)) / 500),
            "type": data.get("board_type", "double_sided_pth"),
            "grids": grid_sig,
            "holes": len(data.get("holes") or []),
            "prewires": len(data.get("prewires") or []),
        },
        separators=(",", ":"),
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


# =============================================================================
# File & Schema Validators
# =============================================================================

def check_inner_filename(rel_path: str, inner_rel: str, reject_errors: list[str], fix_errors: list[str]) -> None:
    segs = inner_rel.split("/")
    if len(segs) > MAX_INNER_DEPTH:
        fix_errors.append(
            f"`{rel_path}`: フォルダ内の階層が深すぎます（最大 {MAX_INNER_DEPTH} 階層まで）"
        )
    for seg in segs:
        if seg in ("", ".", ".."):
            reject_errors.append(f"`{rel_path}`: 不正なパスセグメント `{seg}` が含まれています")
            return
        if not SAFE_FILENAME_RE.match(seg):
            fix_errors.append(
                f"`{safe_msg_val(rel_path)}`: ファイル名 `{safe_msg_val(seg)}` は英数字・`.`・`_`・`-` のみを使用してください / Filename must use safe ASCII characters only (`A-Za-z0-9._-`)"
            )
        stem = seg.split(".", 1)[0].upper()
        if stem in WINDOWS_RESERVED_NAMES:
            fix_errors.append(
                f"`{safe_msg_val(rel_path)}`: `{safe_msg_val(seg)}` は Windows 予約デバイス名のため使用できません / Windows reserved filename is not allowed"
            )


def check_file_safety(
    repo_root: Path,
    rel_path: str,
    inner_rel: str,
    git_modes: dict[str, str] | None,
    reject_errors: list[str],
    fix_errors: list[str],
) -> int:
    check_inner_filename(rel_path, inner_rel, reject_errors, fix_errors)

    if git_modes is not None and rel_path in git_modes:
        mode = git_modes[rel_path]
        if mode != "100644":
            reject_errors.append(
                f"`{safe_msg_val(rel_path)}`: 許可されない Git ファイルモード `{mode}` です（実行権限・symlink・submodule 禁止） / Disallowed Git mode `{mode}` (must be `100644`)"
            )
            return 0

    full = repo_root / rel_path
    if full.is_symlink():
        reject_errors.append(f"`{safe_msg_val(rel_path)}`: シンボリックリンクは禁止されています / Symlinks are not allowed")
        return 0
    if not full.is_file():
        fix_errors.append(f"`{safe_msg_val(rel_path)}`: ファイルが存在しません / File not found")
        return 0

    ext = full.suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        reject_errors.append(
            f"`{safe_msg_val(rel_path)}`: 許可されていない拡張子 `{ext or '(なし)'}` です（許可: {', '.join(sorted(ALLOWED_EXTENSIONS))}） / Disallowed file extension"
        )
        return 0

    size = full.stat().st_size
    if size > MAX_FILE_BYTES:
        fix_errors.append(
            f"`{safe_msg_val(rel_path)}`: ファイルサイズが上限（{MAX_FILE_BYTES // (1024 * 1024)} MB）を超えています（{size / (1024 * 1024):.2f} MB） / File exceeds {MAX_FILE_BYTES // (1024 * 1024)} MB limit"
        )

    raw = full.read_bytes()
    if ext == ".png":
        if not raw.startswith(PNG_MAGIC) or len(raw) < 24 or raw[12:16] != b"IHDR":
            reject_errors.append(f"`{safe_msg_val(rel_path)}`: PNG ヘッダ（IHDR）が不正です / Invalid PNG header (IHDR)")
            return size
        w, h = struct.unpack(">II", raw[16:24])
        if w == 0 or h == 0 or w > MAX_PNG_DIM or h > MAX_PNG_DIM:
            reject_errors.append(
                f"`{safe_msg_val(rel_path)}`: PNG 解像度（{w}x{h}）が許容上限（{MAX_PNG_DIM}x{MAX_PNG_DIM}）を超えています / PNG dimensions exceed {MAX_PNG_DIM}x{MAX_PNG_DIM}"
            )
    else:
        for magic in EXEC_MAGICS:
            if raw.startswith(magic):
                reject_errors.append(f"`{safe_msg_val(rel_path)}`: テキスト系拡張子に実行ファイルまたはアーカイブのヘッダが含まれています / Executable or archive magic bytes detected")
                return size
        if b"\x00" in raw:
            reject_errors.append(f"`{safe_msg_val(rel_path)}`: テキストファイルに NUL バイトが含まれています / NUL byte detected in text file")
            return size
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            fix_errors.append(f"`{safe_msg_val(rel_path)}`: UTF-8 テキストとしてデコードできません / File must be valid UTF-8 text")
            return size
        if ext == ".svg" and DANGEROUS_SVG_RE.search(text):
            reject_errors.append(
                f"`{safe_msg_val(rel_path)}`: SVG 内にスクリプトまたはイベントハンドラ属性が含まれています / Active scripts or event handlers are forbidden in SVG"
            )
        elif ext == ".wrl" and DANGEROUS_WRL_RE.search(text):
            reject_errors.append(
                f"`{safe_msg_val(rel_path)}`: VRML (.wrl) 内に Script ノードまたは外部 URL 参照が含まれています / Script nodes and external URLs are forbidden in VRML"
            )
        elif ext == ".md" and DANGEROUS_MD_RE.search(text):
            reject_errors.append(
                f"`{safe_msg_val(rel_path)}`: Markdown 内に `<script>` または危険なスキームが含まれています / Active scripts or iframes are forbidden in Markdown"
            )
    return size


def validate_author_and_license(
    rel_toml: str,
    data: dict[str, Any],
    pr_author: str,
    is_maintainer: bool,
    fix_errors: list[str],
) -> tuple[str, str]:
    author, lic = extract_author_license(data)
    if not author:
        fix_errors.append(f"`{rel_toml}`: 作者名 `author` を記載してください（例: `author = \"{pr_author or 'your-github-id'}\"`） / Missing required `author` field")
    elif not SAFE_AUTHOR_RE.match(author):
        fix_errors.append(f"`{rel_toml}`: `author`（`{safe_msg_val(author)}`）は有効な GitHub ユーザー名形式にしてください / Invalid GitHub username format in `author`")
    elif pr_author and not is_maintainer and author.lower() != pr_author.lower():
        fix_errors.append(
            f"`{rel_toml}`: `author`（`{safe_msg_val(author)}`）は PR 作成者の GitHub ID（`{safe_msg_val(pr_author)}`）と一致させてください（なりすまし防止） / `author` must match the PR author's GitHub username"
        )

    if lic not in ALLOWED_LICENSES:
        fix_errors.append(
            f"`{rel_toml}`: 許可されたライセンス識別子 `license` を記載してください（現在: `{safe_msg_val(lic) or '(未設定)'}` / 許可: {', '.join(sorted(ALLOWED_LICENSES))}） / Invalid or missing SPDX `license`"
        )
    return author, lic


def validate_board_toml(
    folder_rel: str,
    folder_abs: Path,
    pr_author: str,
    is_maintainer: bool,
    fix_errors: list[str],
    warnings: list[str],
) -> dict[str, Any] | None:
    toml_path = folder_abs / "board.toml"
    rel_toml = f"{folder_rel}/board.toml"
    if not toml_path.is_file():
        fix_errors.append(f"`{folder_rel}`: 必須ファイル `board.toml` が見つかりません")
        return None
    try:
        data = tomllib.loads(toml_path.read_text(encoding="utf-8"))
    except Exception as e:
        fix_errors.append(f"`{rel_toml}`: TOML 構文エラー: {e}")
        return None

    sv = data.get("schema_version", 1)
    if sv != 1:
        fix_errors.append(f"`{rel_toml}`: `schema_version` は `1` である必要があります（現在: `{sv}`）")

    expected_id = folder_rel.split("/")[2]
    bid = str(data.get("id") or "").strip()
    if not bid:
        fix_errors.append(f"`{rel_toml}`: 必須項目 `id` が空です")
    elif bid != expected_id:
        fix_errors.append(f"`{rel_toml}`: `id`（`{bid}`）はフォルダ名（`{expected_id}`）と一致させてください")

    validate_safe_meta_text(rel_toml, "name", data.get("name"), 80, True, fix_errors)
    validate_safe_meta_text(rel_toml, "description", data.get("description"), 300, False, fix_errors)
    validate_safe_meta_text(rel_toml, "manufacturer", data.get("manufacturer"), 64, False, fix_errors)
    validate_safe_meta_text(rel_toml, "part_number", data.get("part_number"), 64, False, fix_errors)
    validate_i18n_map(rel_toml, "name_i18n", data.get("name_i18n"), 80, fix_errors)
    validate_i18n_map(rel_toml, "description_i18n", data.get("description_i18n"), 300, fix_errors)
    validate_author_and_license(rel_toml, data, pr_author, is_maintainer, fix_errors)

    btype = data.get("board_type", "double_sided_pth")
    if btype not in ALLOWED_BOARD_TYPES:
        fix_errors.append(f"`{rel_toml}`: 不正な `board_type` です: `{btype}`")

    for k in ("pitch_x_um", "pitch_y_um"):
        v = data.get(k, 2540)
        if not is_int(v) or not (500 <= v <= 20000):
            fix_errors.append(f"`{rel_toml}`: `{k}` は 500〜20000 の整数 (µm) で指定してください")

    if "board_color" in data and not is_rgba(data["board_color"]):
        fix_errors.append(f"`{rel_toml}`: `board_color` は `[R, G, B, A]`（0〜255の整数4要素）で指定してください")

    outline = data.get("outline")
    outline_bounds: tuple[int, int, int, int] | None = None
    if not isinstance(outline, dict):
        fix_errors.append(f"`{rel_toml}`: `[outline]` セクションが必須です")
    else:
        shape = outline.get("shape")
        if shape == "rect":
            w = outline.get("width_um")
            h = outline.get("height_um")
            cr = outline.get("corner_radius_um", 0)
            if not (is_int(w) and 2000 <= w <= 1_000_000 and is_int(h) and 2000 <= h <= 1_000_000):
                fix_errors.append(f"`{rel_toml}`: `outline.width_um` / `height_um` は 2000〜1000000 (µm) の整数が必要です")
            else:
                outline_bounds = (0, 0, w, h)
            if not (is_int(cr) and 0 <= cr <= 100_000):
                fix_errors.append(f"`{rel_toml}`: `outline.corner_radius_um` が不正です")
        elif shape == "circle":
            d = outline.get("diameter_um")
            c = outline.get("center")
            if not (is_coord(c) and is_int(d) and 2000 <= d <= 1_000_000):
                fix_errors.append(f"`{rel_toml}`: 円形 `outline` には `center` と妥当な `diameter_um` が必要です")
            else:
                r = d // 2
                outline_bounds = (c["x"] - r, c["y"] - r, c["x"] + r, c["y"] + r)
        elif shape == "polygon":
            pts = outline.get("points")
            if not (isinstance(pts, list) and len(pts) >= 3 and all(is_coord(p) for p in pts)):
                fix_errors.append(f"`{rel_toml}`: 多角形 `outline` には 3 点以上の `points` が必要です")
            else:
                outline_bounds = (
                    min(p["x"] for p in pts),
                    min(p["y"] for p in pts),
                    max(p["x"] for p in pts),
                    max(p["y"] for p in pts),
                )
        else:
            fix_errors.append(f"`{rel_toml}`: `outline.shape` は `rect`, `circle`, `polygon` のいずれかにしてください")

    hole_grids = data.get("hole_grids", [])
    holes = data.get("holes", [])
    if not isinstance(hole_grids, list) or not isinstance(holes, list):
        fix_errors.append(f"`{rel_toml}`: `hole_grids` / `holes` は配列で指定してください")
    elif len(hole_grids) == 0 and len(holes) == 0:
        fix_errors.append(f"`{rel_toml}`: `[[hole_grids]]` または `[[holes]]` を1つ以上定義してください")
    else:
        for gi, g in enumerate(hole_grids):
            if not isinstance(g, dict):
                fix_errors.append(f"`{rel_toml}`: `hole_grids[{gi}]` がテーブルではありません")
                continue
            for ck in ("origin_x_um", "origin_y_um"):
                if not is_int(g.get(ck)):
                    fix_errors.append(f"`{rel_toml}`: `hole_grids[{gi}].{ck}` は整数 (µm) が必須です")
            cols = g.get("cols", 0)
            rows = g.get("rows", 0)
            if not (is_int(cols) and 1 <= cols <= 200 and is_int(rows) and 1 <= rows <= 200):
                fix_errors.append(f"`{rel_toml}`: `hole_grids[{gi}]` の `cols`/`rows` は 1〜200 の整数にしてください")
            for pk in ("pitch_x_um", "pitch_y_um"):
                pv = g.get(pk, 2540)
                if not (is_int(pv) and 500 <= pv <= 20000):
                    fix_errors.append(f"`{rel_toml}`: `hole_grids[{gi}].{pk}` が不正です")
            hd = g.get("hole_diameter_um", 900)
            pd = g.get("pad_diameter_um", 1800)
            if not (is_int(hd) and 100 <= hd <= 10000 and is_int(pd) and pd >= hd and pd <= 15000):
                fix_errors.append(f"`{rel_toml}`: `hole_grids[{gi}]` のドリル径・ランド径が不正です")
            if "clip_to_outline" in g and not isinstance(g["clip_to_outline"], bool):
                fix_errors.append(f"`{rel_toml}`: `hole_grids[{gi}].clip_to_outline` は真偽値で指定してください")
            if "clip_margin_um" in g and not (is_int(g["clip_margin_um"]) and 0 <= g["clip_margin_um"] <= 50000):
                fix_errors.append(f"`{rel_toml}`: `hole_grids[{gi}].clip_margin_um` が不正です")

        for hi, h in enumerate(holes):
            if not isinstance(h, dict) or not is_coord(h.get("pos")):
                fix_errors.append(f"`{rel_toml}`: `holes[{hi}]` に有効な `pos` がありません")
                continue
            hd = h.get("hole_diameter_um", 900)
            pd = h.get("pad_diameter_um", 1800)
            if not (is_int(hd) and 100 <= hd <= 10000 and is_int(pd) and pd >= hd and pd <= 15000):
                fix_errors.append(f"`{rel_toml}`: `holes[{hi}]` のドリル径・ランド径が不正です")
            if "label" in h and not isinstance(h["label"], str):
                fix_errors.append(f"`{rel_toml}`: `holes[{hi}].label` は文字列で指定してください")

    # mounting_holes validation
    mholes = data.get("mounting_holes", [])
    if not isinstance(mholes, list):
        fix_errors.append(f"`{rel_toml}`: `mounting_holes` は配列で指定してください")
    else:
        for mi, mh in enumerate(mholes):
            if not isinstance(mh, dict) or not is_coord(mh.get("pos")):
                fix_errors.append(f"`{rel_toml}`: `mounting_holes[{mi}]` に有効な `pos` がありません")
                continue
            md = mh.get("diameter_um")
            if not (is_int(md) and 1000 <= md <= 30000):
                fix_errors.append(f"`{rel_toml}`: `mounting_holes[{mi}].diameter_um` は 1000〜30000 (µm) の整数が必要です")
            elif outline_bounds is not None:
                bx0, by0, bx1, by1 = outline_bounds
                px, py = mh["pos"]["x"], mh["pos"]["y"]
                if not (bx0 <= px <= bx1 and by0 <= py <= by1):
                    warnings.append(f"`{rel_toml}`: `mounting_holes[{mi}]` が基板外形 `outline` の外にあります")

    # prewires validation
    prewires = data.get("prewires", [])
    if not isinstance(prewires, list):
        fix_errors.append(f"`{rel_toml}`: `prewires` は配列で指定してください")
    else:
        for pwi, pw in enumerate(prewires):
            if not isinstance(pw, dict):
                fix_errors.append(f"`{rel_toml}`: `prewires[{pwi}]` がテーブルではありません")
                continue
            side = pw.get("side", "bottom")
            if side not in ALLOWED_SIDES:
                fix_errors.append(f"`{rel_toml}`: `prewires[{pwi}].side` は `top` または `bottom` にしてください（現在: `{side}`）")
            pts = pw.get("points")
            if not (isinstance(pts, list) and len(pts) >= 2 and all(is_coord(p) for p in pts)):
                fix_errors.append(f"`{rel_toml}`: `prewires[{pwi}].points` は 2 点以上の座標配列が必要です")
            wu = pw.get("width_um", 800)
            if not (is_int(wu) and 100 <= wu <= 10000):
                fix_errors.append(f"`{rel_toml}`: `prewires[{pwi}].width_um` は 100〜10000 (µm) の整数にしてください")
            if "label" in pw and pw["label"] is not None and not isinstance(pw["label"], str):
                fix_errors.append(f"`{rel_toml}`: `prewires[{pwi}].label` は文字列で指定してください")

    if not data.get("description"):
        warnings.append(f"`{rel_toml}`: `description` が未入力です（記載するとカタログで分かりやすくなります）")

    return data


def validate_component_toml(
    folder_rel: str,
    folder_abs: Path,
    pr_author: str,
    is_maintainer: bool,
    fix_errors: list[str],
    warnings: list[str],
) -> dict[str, Any] | None:
    toml_path = folder_abs / "component.toml"
    rel_toml = f"{folder_rel}/component.toml"
    if not toml_path.is_file():
        fix_errors.append(f"`{folder_rel}`: 必須ファイル `component.toml` が見つかりません")
        return None
    try:
        data = tomllib.loads(toml_path.read_text(encoding="utf-8"))
    except Exception as e:
        fix_errors.append(f"`{rel_toml}`: TOML 構文エラー: {e}")
        return None

    sv = data.get("schema_version", 1)
    if sv != 1:
        fix_errors.append(f"`{rel_toml}`: `schema_version` は `1` である必要があります（現在: `{sv}`）")

    parts = folder_rel.split("/")
    expected_id = f"{parts[1]}/{parts[2]}"
    cid = str(data.get("id") or "").strip()
    if not cid:
        fix_errors.append(f"`{rel_toml}`: 必須項目 `id` が空です")
    elif cid != expected_id:
        fix_errors.append(
            f"`{rel_toml}`: `id`（`{cid}`）はフォルダ構成 `<category>/<component_id>`（`{expected_id}`）と一致させてください"
        )

    validate_safe_meta_text(rel_toml, "name", data.get("name"), 80, True, fix_errors)
    validate_safe_meta_text(rel_toml, "description", data.get("description"), 300, False, fix_errors)
    validate_safe_meta_text(rel_toml, "default_value", data.get("default_value"), 64, False, fix_errors)
    validate_i18n_map(rel_toml, "name_i18n", data.get("name_i18n"), 80, fix_errors)
    validate_i18n_map(rel_toml, "description_i18n", data.get("description_i18n"), 300, fix_errors)

    category = validate_safe_meta_text(rel_toml, "category", data.get("category"), 48, True, fix_errors)
    if category and category not in RECOMMENDED_CATEGORIES:
        warnings.append(
            f"`{rel_toml}`: `category = \"{category}\"` は標準英語カテゴリ外です（標準カテゴリを使うと 8 言語へ自動翻訳されます: {', '.join(sorted(RECOMMENDED_CATEGORIES))}）"
        )

    ref_prefix = str(data.get("ref_prefix") or "U").strip()
    if not SAFE_REF_PREFIX_RE.match(ref_prefix):
        fix_errors.append(f"`{rel_toml}`: `ref_prefix`（`{ref_prefix}`）は英字始まりの 1〜8 文字にしてください")

    validate_author_and_license(rel_toml, data, pr_author, is_maintainer, fix_errors)

    for list_field in ("kicad_footprints", "kicad_symbols"):
        if list_field in data:
            lv = data[list_field]
            if not isinstance(lv, list) or not all(isinstance(x, str) and len(x) <= 160 for x in lv):
                fix_errors.append(f"`{rel_toml}`: `{list_field}` は文字列の配列で指定してください")

    if "polarity_band_color" in data and data["polarity_band_color"] is not None:
        if not is_rgba(data["polarity_band_color"]):
            fix_errors.append(f"`{rel_toml}`: `polarity_band_color` は `[R, G, B, A]` で指定してください")

    if "body_bounds" in data and data["body_bounds"] is not None:
        bb = data["body_bounds"]
        if not (
            isinstance(bb, dict)
            and all(is_int(bb.get(k)) for k in ("min_x", "min_y", "max_x", "max_y"))
            and bb["min_x"] <= bb["max_x"]
            and bb["min_y"] <= bb["max_y"]
        ):
            fix_errors.append(f"`{rel_toml}`: `body_bounds` は `{{ min_x, min_y, max_x, max_y }}`（整数・min <= max）で指定してください")

    parametric = data.get("parametric")
    variable_span = bool(data.get("variable_span", False))
    pins = data.get("pins", [])

    if parametric is not None:
        if not isinstance(parametric, dict):
            fix_errors.append(f"`{rel_toml}`: `[parametric]` がテーブルではありません")
        else:
            pkind = parametric.get("kind")
            if pkind not in ("pin_header", "pin_socket"):
                fix_errors.append(f"`{rel_toml}`: `parametric.kind` は `pin_header` または `pin_socket` にしてください")
            dr = parametric.get("default_rows", 1)
            dc = parametric.get("default_cols", 4)
            pp = parametric.get("pitch_um", 2540)
            if not (is_int(dr) and 1 <= dr <= 2):
                fix_errors.append(f"`{rel_toml}`: `parametric.default_rows` は 1 または 2 にしてください")
            if not (is_int(dc) and 1 <= dc <= 40):
                fix_errors.append(f"`{rel_toml}`: `parametric.default_cols` は 1〜40 にしてください")
            if not (is_int(pp) and 1000 <= pp <= 10000):
                fix_errors.append(f"`{rel_toml}`: `parametric.pitch_um` は 1000〜10000 (µm) にしてください")
            if "allow_dual_row" in parametric and not isinstance(parametric["allow_dual_row"], bool):
                fix_errors.append(f"`{rel_toml}`: `parametric.allow_dual_row` は真偽値にしてください")
    else:
        if not isinstance(pins, list) or len(pins) == 0:
            fix_errors.append(f"`{rel_toml}`: `[[pins]]` を 1 本以上定義してください（または `[parametric]` を指定）")
        else:
            seen_nums: set[str] = set()
            valid_pin_coords: list[tuple[str, int, int]] = []
            for pi, pin in enumerate(pins):
                if not isinstance(pin, dict):
                    fix_errors.append(f"`{rel_toml}`: `pins[{pi}]` がテーブルではありません")
                    continue
                num = str(pin.get("number") or "").strip()
                if not num:
                    fix_errors.append(f"`{rel_toml}`: `pins[{pi}].number` が空です")
                elif num in seen_nums:
                    fix_errors.append(f"`{rel_toml}`: ピン番号 `{num}` が重複しています")
                else:
                    seen_nums.add(num)
                if "name" in pin and not isinstance(pin["name"], str):
                    fix_errors.append(f"`{rel_toml}`: `pins[{pi}].name` は文字列で指定してください")
                if not is_coord(pin.get("pos")):
                    fix_errors.append(f"`{rel_toml}`: `pins[{pi}].pos` が不正です（`{{ x = ..., y = ... }}`）")
                else:
                    px, py = pin["pos"]["x"], pin["pos"]["y"]
                    for prev_num, ox, oy in valid_pin_coords:
                        if math.hypot(px - ox, py - oy) < 100.0:
                            fix_errors.append(
                                f"`{rel_toml}`: ピン `{prev_num}` と `{num}` が同一座標 `({px}, {py})` に重複しています"
                            )
                    valid_pin_coords.append((num, px, py))
                drill = pin.get("drill_um", 800)
                pad = pin.get("pad_um", 1500)
                if not (is_int(drill) and 0 <= drill <= 10000):
                    fix_errors.append(f"`{rel_toml}`: `pins[{pi}].drill_um` が不正です")
                if not (is_int(pad) and 0 <= pad <= 15000):
                    fix_errors.append(f"`{rel_toml}`: `pins[{pi}].pad_um` が不正です")

            # Off-grid warning for multi-pin fixed parts (2.54mm / 1.27mm / 2.00mm)
            if len(valid_pin_coords) >= 2 and not variable_span:
                _, x0, y0 = valid_pin_coords[0]
                def fits_pitch(pitch: int) -> bool:
                    return all(
                        min((x - x0) % pitch, pitch - ((x - x0) % pitch)) <= 120
                        and min((y - y0) % pitch, pitch - ((y - y0) % pitch)) <= 120
                        for _, x, y in valid_pin_coords
                    )
                if not (fits_pitch(2540) or fits_pitch(1270) or fits_pitch(2000)):
                    warnings.append(
                        f"`{rel_toml}`: ピン相対座標が標準ピッチ（2.54mm / 1.27mm / 2.00mm）格子に乗っていません．ユニバーサル基板への実装ピッチに誤りがないかご確認ください．"
                    )

        if variable_span:
            if not isinstance(pins, list) or len(pins) != 2:
                fix_errors.append(f"`{rel_toml}`: `variable_span = true` の部品は `[[pins]]` をちょうど 2 本にしてください")
            ms = data.get("min_span_um", 2540)
            ds = data.get("default_span_um", 10160)
            if not (is_int(ms) and 1000 <= ms <= 100000 and is_int(ds) and ds >= ms):
                fix_errors.append(f"`{rel_toml}`: `min_span_um` / `default_span_um` の値が不正です")
            if "span_body_color" in data and not is_rgba(data["span_body_color"]):
                fix_errors.append(f"`{rel_toml}`: `span_body_color` は `[R, G, B, A]` で指定してください")

    graphics = data.get("graphics", [])
    if not isinstance(graphics, list):
        fix_errors.append(f"`{rel_toml}`: `graphics` は配列で指定してください")
    else:
        for gi, g in enumerate(graphics):
            if not isinstance(g, dict):
                fix_errors.append(f"`{rel_toml}`: `graphics[{gi}]` がテーブルではありません")
                continue
            gk = g.get("kind")
            if gk not in ALLOWED_GRAPHIC_KINDS:
                fix_errors.append(f"`{rel_toml}`: `graphics[{gi}].kind` が不正です: `{gk}`")
                continue
            if gk == "rect":
                if not (is_coord(g.get("min")) and is_coord(g.get("max"))):
                    fix_errors.append(f"`{rel_toml}`: `graphics[{gi}]` (rect) には `min` / `max` が必要です")
                else:
                    mn, mx = g["min"], g["max"]
                    if mn["x"] > mx["x"] or mn["y"] > mx["y"]:
                        fix_errors.append(f"`{rel_toml}`: `graphics[{gi}]` (rect) の `min` が `max` より大きくなっています")
                    elif (mx["x"] - mn["x"]) > 500_000 or (mx["y"] - mn["y"]) > 500_000:
                        fix_errors.append(f"`{rel_toml}`: `graphics[{gi}]` (rect) のサイズが上限（500 mm）を超えています")
            elif gk == "circle":
                r = g.get("radius_um")
                if not (is_coord(g.get("center")) and is_int(r) and 10 <= r <= 250_000):
                    fix_errors.append(f"`{rel_toml}`: `graphics[{gi}]` (circle) には `center` と正の `radius_um`（<= 250mm）が必要です")
            elif gk == "line":
                if not (is_coord(g.get("start")) and is_coord(g.get("end")) and is_rgba(g.get("stroke"))):
                    fix_errors.append(f"`{rel_toml}`: `graphics[{gi}]` (line) には `start` / `end` / `stroke` が必要です")
            elif gk == "polyline":
                pts = g.get("points")
                if not (isinstance(pts, list) and len(pts) >= 2 and all(is_coord(p) for p in pts) and is_rgba(g.get("stroke"))):
                    fix_errors.append(f"`{rel_toml}`: `graphics[{gi}]` (polyline) には 2 点以上の `points` と `stroke` が必要です")
            elif gk == "text":
                sz = g.get("size_um", 1200)
                if not (is_coord(g.get("pos")) and isinstance(g.get("text"), str) and is_rgba(g.get("color")) and is_int(sz) and 200 <= sz <= 50000):
                    fix_errors.append(f"`{rel_toml}`: `graphics[{gi}]` (text) の `pos` / `text` / `color` / `size_um` が不正です")
            for ck in ("fill", "stroke", "color"):
                if ck in g and g[ck] is not None and not is_rgba(g[ck]):
                    fix_errors.append(f"`{rel_toml}`: `graphics[{gi}].{ck}` は `[R, G, B, A]` で指定してください")

    top_img = data.get("top_image_path")
    if top_img is not None:
        if not isinstance(top_img, str) or ".." in top_img or top_img.startswith(("/", "\\")):
            fix_errors.append(f"`{rel_toml}`: `top_image_path` はフォルダ内の安全な相対パスにしてください")
        else:
            img_path = (folder_abs / top_img).resolve()
            if not img_path.is_relative_to(folder_abs.resolve()):
                fix_errors.append(f"`{rel_toml}`: `top_image_path` がフォルダ外を参照しています")
            elif not img_path.is_file():
                fix_errors.append(f"`{rel_toml}`: `top_image_path` で指定された画像 `{safe_msg_val(top_img)}` がフォルダ内に存在しません")
            elif img_path.suffix.lower() != ".png":
                fix_errors.append(f"`{rel_toml}`: `top_image_path` は `.png` ファイルを指定してください")

    if not data.get("description"):
        warnings.append(f"`{rel_toml}`: `description` が未入力です（記載するとカタログで分かりやすくなります）")

    return data


# =============================================================================
# Optional Official NihiPerfCAD CLI Cross-Check
# =============================================================================

def run_official_cli_check(
    cli_bin: Path,
    folder_paths: list[Path],
    repo_root: Path,
    fix_errors: list[str],
    warnings: list[str],
) -> bool:
    if not folder_paths or not cli_bin.is_file():
        return False
    # Check whether this binary supports `validate-library`
    probe = subprocess.run(
        [str(cli_bin), "--help"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=15,
    )
    if "validate-library" not in (probe.stdout + probe.stderr):
        warnings.append("公式 `nihiperfcad-cli` の現行リリースが `validate-library` 未対応のため，本体バイナリ実機照合をスキップしました．")
        return False

    p = subprocess.run(
        [str(cli_bin), "validate-library", *[str(fp) for fp in folder_paths]],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
    )
    try:
        rep = json.loads(p.stdout)
    except Exception:
        fix_errors.append(
            f"[NihiPerfCAD本体検証] `nihiperfcad-cli validate-library` が予期せず失敗しました (exit={p.returncode}): {p.stderr.strip()[:300]}"
        )
        return True

    for item in rep.get("checked", []):
        if not item.get("ok", False):
            rel = item.get("path", "")
            try:
                rel = Path(rel).resolve().relative_to(repo_root.resolve()).as_posix()
            except Exception:
                pass
            for err in item.get("errors", []):
                fix_errors.append(f"[NihiPerfCAD本体検証] `{rel}`: {err}")
    return True


# =============================================================================
# Existing Index & Duplicate Detection
# =============================================================================

def scan_existing_libraries(repo_root: Path, exclude_folders: set[str]) -> dict[str, Any]:
    index: dict[str, Any] = {
        "board_ids": {},
        "board_names": {},
        "board_geom": {},
        "comp_ids": {},
        "comp_names": {},
        "comp_geom": {},
    }
    board_dir = repo_root / "board"
    if board_dir.is_dir():
        for cat in sorted(board_dir.iterdir()):
            if not cat.is_dir():
                continue
            for child in sorted(cat.iterdir()):
                if not child.is_dir():
                    continue
                rel = f"board/{cat.name}/{child.name}"
                if rel in exclude_folders:
                    continue
                tp = child / "board.toml"
                if not tp.is_file():
                    continue
                try:
                    d = tomllib.loads(tp.read_text(encoding="utf-8"))
                except Exception:
                    continue
                bid = str(d.get("id") or "").strip().lower()
                bname = str(d.get("name") or "").strip().lower()
                gh = board_geometry_hash(d)
                if bid:
                    index["board_ids"][bid] = rel
                if bname:
                    index["board_names"][bname] = rel
                if gh:
                    index["board_geom"].setdefault(gh, []).append(rel)

    comp_dir = repo_root / "component"
    if comp_dir.is_dir():
        for cat in sorted(comp_dir.iterdir()):
            if not cat.is_dir():
                continue
            for child in sorted(cat.iterdir()):
                if not child.is_dir():
                    continue
                rel = f"component/{cat.name}/{child.name}"
                if rel in exclude_folders:
                    continue
                tp = child / "component.toml"
                if not tp.is_file():
                    continue
                try:
                    d = tomllib.loads(tp.read_text(encoding="utf-8"))
                except Exception:
                    continue
                cid = str(d.get("id") or "").strip().lower()
                cname = (str(d.get("category") or "").strip().lower(), str(d.get("name") or "").strip().lower())
                gh = component_geometry_hash(d)
                if cid:
                    index["comp_ids"][cid] = rel
                if cname[1]:
                    index["comp_names"][cname] = rel
                if gh:
                    index["comp_geom"].setdefault(gh, []).append(rel)
    return index


def get_base_file_toml(repo_root: Path, base_ref: str, rel_path: str) -> dict[str, Any] | None:
    p = subprocess.run(
        ["git", "-C", str(repo_root), "show", f"{base_ref}:{rel_path}"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if p.returncode != 0:
        return None
    try:
        return tomllib.loads(p.stdout)
    except Exception:
        return None


# =============================================================================
# Main Validation Entry
# =============================================================================

def validate_pr(
    repo_root: Path,
    base_ref: str,
    head_ref: str,
    pr_number: int,
    pr_author: str,
    head_sha: str,
    maintainers: set[str],
    cli_bin: Path | None = None,
) -> dict[str, Any]:
    reject_errors: list[str] = []
    fix_errors: list[str] = []
    warnings: list[str] = []
    validated_items: list[dict[str, str]] = []

    is_maintainer = pr_author.lower() in maintainers
    git_modes = get_git_tree_modes(repo_root, head_ref)

    diff_out = run_git(repo_root, ["diff", "--name-status", "--no-renames", f"{base_ref}..{head_ref}"])
    changed_entries: list[tuple[str, str]] = []
    for line in diff_out.splitlines():
        line = line.strip()
        if not line:
            continue
        parts = line.split("\t", 1)
        if len(parts) == 2:
            changed_entries.append((parts[0].strip(), parts[1].strip()))

    if not changed_entries:
        fix_errors.append("変更ファイルがありません / No changed files detected in this PR.")

    touched_folders: dict[str, tuple[str, list[tuple[str, str]]]] = {}
    for status, rel_path in changed_entries:
        # Check git mode even before path validation (blocks submodules/symlinks anywhere)
        if status != "D" and rel_path in git_modes and git_modes[rel_path] != "100644" and not is_maintainer:
            reject_errors.append(
                f"`{safe_msg_val(rel_path)}`: 許可されない Git ファイルモード `{git_modes[rel_path]}` が検出されました（実行権限・シンボリックリンク・サブモジュール禁止） / Disallowed Git file mode `{git_modes[rel_path]}`"
            )
            continue

        parsed = parse_library_path(rel_path)
        if parsed is None:
            norm = rel_path.replace("\\", "/")
            if norm.startswith(("board/", "component/")):
                if not is_maintainer:
                    fix_errors.append(
                        f"`{safe_msg_val(rel_path)}`: パス階層またはフォルダ名が不正です．`board/<category>/<board_id>/` または `component/<category>/<component_id>/`（英小文字・数字・`_`・`-` のみ）に配置してください / Invalid folder path or slug"
                    )
            elif not is_maintainer:
                reject_errors.append(
                    f"`{safe_msg_val(rel_path)}`: 許可されたパス（`board/<category>/<board_id>/` または `component/<category>/<component_id>/`）以外の変更は禁止されています / Modifying files outside allowed library folders is forbidden"
                )
            continue
        kind, cat_slug, folder_rel, _inner = parsed
        if kind == "board" and cat_slug not in ALLOWED_BOARD_CATEGORIES:
            fix_errors.append(
                f"`{rel_path}`: 基板カテゴリ `{cat_slug}` は許可されていません（許可: {', '.join(sorted(ALLOWED_BOARD_CATEGORIES))}） / Unknown board category"
            )
            continue
        if kind == "component" and cat_slug not in ALLOWED_COMPONENT_CATEGORIES:
            fix_errors.append(
                f"`{rel_path}`: 部品カテゴリ `{cat_slug}` は許可されていません（許可: {', '.join(sorted(ALLOWED_COMPONENT_CATEGORIES))}） / Unknown component category"
            )
            continue
        touched_folders.setdefault(folder_rel, (kind, []))[1].append((status, rel_path))

    if is_maintainer and not touched_folders and changed_entries:
        return {
            "pr_number": pr_number,
            "head_sha": head_sha,
            "pr_author": pr_author,
            "decision": "skip_maintainer_infra",
            "reject_errors": [],
            "fix_errors": [],
            "warnings": ["メンテナーによるインフラ・ドキュメント変更のため自動マージをスキップしました．"],
            "validated_items": [],
            "official_cli_checked": False,
        }

    if len(touched_folders) > MAX_FOLDERS_PER_PR and not is_maintainer:
        fix_errors.append(
            f"1 つの PR で追加・変更できるライブラリフォルダは最大 {MAX_FOLDERS_PER_PR} 件までです（現在: {len(touched_folders)} 件）"
        )

    for folder_rel, (kind, files) in sorted(touched_folders.items()):
        toml_rel = f"{folder_rel}/{'board.toml' if kind == 'board' else 'component.toml'}"
        base_toml = get_base_file_toml(repo_root, base_ref, toml_rel)
        if base_toml is not None and not is_maintainer:
            base_author, _ = extract_author_license(base_toml)
            if not base_author or base_author.lower() != pr_author.lower():
                reject_errors.append(
                    f"`{folder_rel}`: 既存の他者ライブラリ（author: `{safe_msg_val(base_author) or '不明'}`）の改変・削除は禁止されています / Cannot modify or delete another author's library"
                )
                continue
            if any(st == "D" and rp == toml_rel for st, rp in files):
                reject_errors.append(f"`{folder_rel}`: 既存ライブラリの削除は PR からは行えません（削除要請 Issue をご利用ください） / Deleting libraries via PR is not allowed; please open a removal issue")
                continue

    total_bytes = 0
    existing_index = scan_existing_libraries(repo_root, set(touched_folders.keys()))
    official = load_official_snapshot()
    seen_pr_board_ids: set[str] = set()
    seen_pr_comp_ids: set[str] = set()
    cli_check_dirs: list[Path] = []

    for folder_rel, (kind, _files) in sorted(touched_folders.items()):
        folder_abs = repo_root / folder_rel
        if not folder_abs.is_dir():
            fix_errors.append(f"`{folder_rel}`: フォルダが存在しません")
            continue

        all_files = sorted(p for p in folder_abs.rglob("*") if p.is_file() or p.is_symlink())
        if len(all_files) > MAX_FILES_PER_FOLDER:
            fix_errors.append(
                f"`{folder_rel}`: 1 フォルダあたりのファイル数が上限（{MAX_FILES_PER_FOLDER}）を超えています（{len(all_files)} 件）"
            )

        for fp in all_files:
            rel_f = fp.relative_to(repo_root).as_posix()
            inner_rel = fp.relative_to(folder_abs).as_posix()
            total_bytes += check_file_safety(repo_root, rel_f, inner_rel, git_modes, reject_errors, fix_errors)

        cli_check_dirs.append(folder_abs)

        if kind == "board":
            data = validate_board_toml(folder_rel, folder_abs, pr_author, is_maintainer, fix_errors, warnings)
            if data is not None:
                bid = str(data.get("id") or "").strip()
                bname = str(data.get("name") or "").strip()
                author, lic = extract_author_license(data)
                if bid.lower() in official["board_ids"]:
                    fix_errors.append(
                        f"`{folder_rel}`: 基板 ID `{bid}` は NihiPerfCAD 本体の公式標準ライブラリにすでに収録されています"
                    )
                if bid.lower() in existing_index["board_ids"]:
                    fix_errors.append(
                        f"`{folder_rel}`: 基板 ID `{bid}` は既存ライブラリ `{existing_index['board_ids'][bid.lower()]}` と重複しています"
                    )
                if bid.lower() in seen_pr_board_ids:
                    fix_errors.append(f"`{folder_rel}`: 同一 PR 内で基板 ID `{bid}` が重複しています")
                seen_pr_board_ids.add(bid.lower())
                if bname.lower() in existing_index["board_names"]:
                    fix_errors.append(
                        f"`{folder_rel}`: 基板名 `{bname}` は既存ライブラリ `{existing_index['board_names'][bname.lower()]}` と重複しています"
                    )
                gh = board_geometry_hash(data)
                if gh and gh in official["board_geom"]:
                    warnings.append(
                        f"`{folder_rel}`: 本体公式基板（{', '.join(official['board_geom'][gh])}）と外形・穴グリッドが一致しています．重複投稿でないかご確認ください．"
                    )
                if gh and gh in existing_index["board_geom"]:
                    warnings.append(
                        f"`{folder_rel}`: 既存コミュニティ基板（{', '.join(existing_index['board_geom'][gh])}）と外形・穴グリッドが一致しています．重複投稿でないかご確認ください．"
                    )
                validated_items.append(
                    {"kind": "board", "folder": folder_rel, "id": bid, "name": bname, "author": author, "license": lic}
                )
        else:
            data = validate_component_toml(folder_rel, folder_abs, pr_author, is_maintainer, fix_errors, warnings)
            if data is not None:
                cid = str(data.get("id") or "").strip()
                cname = str(data.get("name") or "").strip()
                ccat = str(data.get("category") or "").strip()
                author, lic = extract_author_license(data)
                if cid.lower() in official["component_ids"]:
                    fix_errors.append(
                        f"`{folder_rel}`: 部品 ID `{cid}` は NihiPerfCAD 本体の公式標準ライブラリにすでに収録されています"
                    )
                if cid.lower() in existing_index["comp_ids"]:
                    fix_errors.append(
                        f"`{folder_rel}`: 部品 ID `{cid}` は既存ライブラリ `{existing_index['comp_ids'][cid.lower()]}` と重複しています"
                    )
                if cid.lower() in seen_pr_comp_ids:
                    fix_errors.append(f"`{folder_rel}`: 同一 PR 内で部品 ID `{cid}` が重複しています")
                seen_pr_comp_ids.add(cid.lower())
                name_key = (ccat.lower(), cname.lower())
                if name_key in existing_index["comp_names"]:
                    fix_errors.append(
                        f"`{folder_rel}`: 部品名 `{cname}` は同一カテゴリ内の既存ライブラリ `{existing_index['comp_names'][name_key]}` と重複しています"
                    )
                gh = component_geometry_hash(data)
                if gh and gh in official["component_geom"]:
                    warnings.append(
                        f"`{folder_rel}`: 本体公式部品（{', '.join(official['component_geom'][gh])}）とピン配置・外形が一致しています．同一パッケージの型番違い重複でないかご確認ください（実装姿勢や固有ピンアサインが異なる場合は問題ありません）．"
                    )
                if gh and gh in existing_index["comp_geom"]:
                    warnings.append(
                        f"`{folder_rel}`: 既存コミュニティ部品（{', '.join(existing_index['comp_geom'][gh])}）とピン配置・外形形状が一致しています．同一パッケージの型番違い重複でないかご確認ください．"
                    )
                validated_items.append(
                    {"kind": "component", "folder": folder_rel, "id": cid, "name": cname, "author": author, "license": lic}
                )

    if total_bytes > MAX_PR_TOTAL_BYTES:
        fix_errors.append(
            f"PR 全体のファイルサイズ合計が上限（{MAX_PR_TOTAL_BYTES // (1024 * 1024)} MB）を超えています（{total_bytes / (1024 * 1024):.2f} MB）"
        )

    official_cli_checked = False
    if cli_bin is not None and not reject_errors and cli_check_dirs:
        official_cli_checked = run_official_cli_check(cli_bin, cli_check_dirs, repo_root, fix_errors, warnings)

    if reject_errors:
        decision = "reject_close"
    elif fix_errors:
        decision = "request_changes"
    else:
        decision = "approve"

    return {
        "pr_number": pr_number,
        "head_sha": head_sha,
        "pr_author": pr_author,
        "decision": decision,
        "reject_errors": reject_errors,
        "fix_errors": fix_errors,
        "warnings": warnings,
        "validated_items": validated_items,
        "official_cli_checked": official_cli_checked,
    }


def validate_all_in_repo(repo_root: Path, cli_bin: Path | None = None) -> int:
    reject_errors: list[str] = []
    fix_errors: list[str] = []
    warnings: list[str] = []
    count = 0
    cli_dirs: list[Path] = []

    for kind, base_dir in [("board", repo_root / "board"), ("component", repo_root / "component")]:
        if not base_dir.is_dir():
            continue
        allowed_cats = ALLOWED_BOARD_CATEGORIES if kind == "board" else ALLOWED_COMPONENT_CATEGORIES
        folders = []
        for cat in sorted(base_dir.iterdir()):
            if not cat.is_dir():
                continue
            if cat.name not in allowed_cats:
                fix_errors.append(f"`{kind}/{cat.name}`: 許可されていないカテゴリフォルダです")
                continue
            for item in sorted(cat.iterdir()):
                if item.is_dir():
                    folders.append(item)
        for folder_abs in folders:
            folder_rel = folder_abs.relative_to(repo_root).as_posix()
            for fp in sorted(p for p in folder_abs.rglob("*") if p.is_file() or p.is_symlink()):
                check_file_safety(
                    repo_root,
                    fp.relative_to(repo_root).as_posix(),
                    fp.relative_to(folder_abs).as_posix(),
                    None,
                    reject_errors,
                    fix_errors,
                )
            if kind == "board":
                validate_board_toml(folder_rel, folder_abs, "", True, fix_errors, warnings)
            else:
                validate_component_toml(folder_rel, folder_abs, "", True, fix_errors, warnings)
            cli_dirs.append(folder_abs)
            count += 1

    if cli_bin is not None and not reject_errors and cli_dirs:
        run_official_cli_check(cli_bin, cli_dirs, repo_root, fix_errors, warnings)

    print(f"Checked {count} library folder(s): reject={len(reject_errors)}, errors={len(fix_errors)}, warnings={len(warnings)}")
    for e in reject_errors:
        print("  [REJECT]", e)
    for e in fix_errors:
        print("  [ERROR]", e)
    for w in warnings:
        print("  [WARN]", w)
    return 1 if (reject_errors or fix_errors) else 0


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="Validate NihiPerfCAD Community Library PR")
    ap.add_argument("--repo-root", type=Path, required=True)
    ap.add_argument("--check-all", action="store_true", help="Validate all existing library folders in repo")
    ap.add_argument("--base-ref", default="origin/main")
    ap.add_argument("--head-ref", default="HEAD")
    ap.add_argument("--pr-number", type=int, default=0)
    ap.add_argument("--pr-author", default="")
    ap.add_argument("--head-sha", default="")
    ap.add_argument("--maintainers", default="nihinihikun")
    ap.add_argument("--cli-bin", type=Path, default=None, help="Optional official nihiperfcad-cli binary for real-parser + 2D/3D check")
    ap.add_argument("--output", type=Path, default=None)
    args = ap.parse_args()

    if args.check_all:
        return validate_all_in_repo(args.repo_root.resolve(), cli_bin=args.cli_bin)

    maintainers = {m.strip().lower() for m in args.maintainers.split(",") if m.strip()}
    result = validate_pr(
        repo_root=args.repo_root.resolve(),
        base_ref=args.base_ref,
        head_ref=args.head_ref,
        pr_number=args.pr_number,
        pr_author=args.pr_author,
        head_sha=args.head_sha,
        maintainers=maintainers,
        cli_bin=args.cli_bin,
    )

    out_json = json.dumps(result, ensure_ascii=False, indent=2)
    print(out_json)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(out_json, encoding="utf-8")

    return 0 if result["decision"] in ("approve", "skip_maintainer_infra") else 1


if __name__ == "__main__":
    sys.exit(main())
