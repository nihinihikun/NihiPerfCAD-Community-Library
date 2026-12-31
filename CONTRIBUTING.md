# 投稿ガイドライン / Contributing Guidelines

**NihiPerfCAD Community Library** への基板・部品ライブラリの投稿を歓迎します．  
本リポジトリでは **GitHub Actions による完全自動審査・自動マージ** を行っており，ルールを満たした PR は管理者レビュー待ちなしで自動的にマージされ，数分以内に個別 ZIP ＆ Web カタログへ公開されます．

> **English summary**: Fork this repository, add your folder under `board/<board_id>/` or `component/<category>/<component_id>/` (with `author` and an allowed SPDX `license` in the TOML), and open a Pull Request. Do **not** include `.zip` files or modify `*_list.txt`—individual ZIPs and the web catalog are generated automatically after merge.

---

## 1. 投稿の基本ルール

### 許可される変更範囲
- **1 PR ＝ 新規ライブラリフォルダの追加**（最大 5 フォルダまで），または **自分が過去に投稿したフォルダ（`author` が自分の GitHub ID と一致）の修正** のみ許可されます．
- 以下の変更が含まれる PR は **自動でリジェクト・クローズ** されます：
  - `board/<board_id>/` および `component/<category>/<component_id>/` 以外のファイル（`.github/`, `scripts/`, `README.md`, `LICENSE`, `*_list.txt` 等）の変更
  - 他の投稿者が作成した既存ライブラリの改変・削除
  - フォルダ名・カテゴリ名に英小文字・数字・`_`・`-` 以外を使用（正規表現: `^[a-z0-9][a-z0-9_-]{1,63}$`）

### 許可されるファイル種別とサイズ上限
- **許可拡張子（ホワイトリスト）**: `.toml`, `.png`, `.svg`, `.wrl`, `.step`, `.stp`, `.kicad_mod`, `.md`
  - `.zip`（マージ後に自動生成するため不要）や実行ファイル・スクリプト（`.exe`, `.dll`, `.bat`, `.ps1`, `.sh`, `.py`, `.js` 等），シンボリックリンク，スクリプト入り SVG は禁止です．
- **サイズ・ファイル数上限**:
  - 1 ファイルあたり **2 MB 以下**
  - 1 PR 合計 **10 MB 以下**
  - 1 フォルダあたり **20 ファイル以下**

### ライセンス・作者名の記載（必須）
`component.toml` / `board.toml` に必ず `author`（GitHub ユーザー名）と再配布可能なオープンライセンス `license` を記載してください．

- **許可される `license` 識別子**: `MIT`, `CC0-1.0`, `CC-BY-4.0`, `CC-BY-SA-4.0`, `Apache-2.0`, `BSD-2-Clause`, `BSD-3-Clause`

---

## 2. TOML テンプレート

詳しい項目仕様は本体の [HOW_TO_CREATE.md](https://github.com/nihinihikun/NihiPerfCAD/blob/main/library/HOW_TO_CREATE.md) も参照してください（`NihiPerfCAD-LibEditor` で作成した TOML に `author` と `license` を足すだけでも投稿できます）．

### 部品ライブラリ例：`component/<category>/<component_id>/component.toml`

- `id` は必ず `<category>/<component_id>` と一致させてください．
- `category` は以下の標準英語カテゴリを使用すると NihiPerfCAD の 8 言語へ自動翻訳されます：  
  `Resistors`, `Capacitors`, `Diodes & LEDs`, `Inductors`, `Transistors & FETs`, `ICs & Sockets`, `Connectors & Headers`, `Switches & Relays`, `Power & DC-DC`, `Modules & Dev Boards`, `Custom`, `Other`

```toml
schema_version = 1
id = "module/sample_sensor_4p"
name = "Sample I2C Sensor Module (4P)"
category = "Modules & Dev Boards"
ref_prefix = "U"
default_value = "SAMPLE_I2C"
description = "4-pin 2.54mm pitch I2C breakout module."
author = "your-github-username"
license = "MIT"
variable_span = false

[name_i18n]
ja = "サンプル I2C センサーモジュール (4P)"

[[pins]]
number = "1"
name = "VCC"
pos = { x = 0, y = 0 }
drill_um = 900
pad_um = 1700

[[pins]]
number = "2"
name = "GND"
pos = { x = 2540, y = 0 }
drill_um = 900
pad_um = 1700

[[pins]]
number = "3"
name = "SCL"
pos = { x = 5080, y = 0 }
drill_um = 900
pad_um = 1700

[[pins]]
number = "4"
name = "SDA"
pos = { x = 7620, y = 0 }
drill_um = 900
pad_um = 1700

[[graphics]]
kind = "rect"
min = { x = -1600, y = -1800 }
max = { x = 9220, y = 10500 }
fill = [30, 64, 175, 255]
stroke = [191, 219, 254, 255]
stroke_width_um = 220
corner_radius_um = 300
```

### 基板ライブラリ例：`board/<board_id>/board.toml`

- `id` は必ずフォルダ名 `<board_id>` と一致させてください．

```toml
schema_version = 1
id = "sample_mini_10x8"
name = "Sample Mini Perfboard (10x8)"
manufacturer = "Custom"
part_number = "MINI-10x8"
description = "Compact 10x8 hole double-sided PTH perfboard (2.54mm pitch)."
author = "your-github-username"
license = "MIT"
board_type = "double_sided_pth"
pitch_x_um = 2540
pitch_y_um = 2540
board_color = [30, 107, 69, 255]

[name_i18n]
ja = "サンプル小型ユニバーサル基板 (10x8)"

[outline]
shape = "rect"
width_um = 30480
height_um = 25400
corner_radius_um = 1000

[[hole_grids]]
origin_x_um = 3810
origin_y_um = 3810
cols = 10
rows = 8
pitch_x_um = 2540
pitch_y_um = 2540
hole_diameter_um = 900
pad_diameter_um = 1800
```

---

## 3. PR 作成前の手元検証（任意・推奨）

Python 3.11 以上があれば，手元で CI とまったく同じ検証を実行できます：

```bash
python3 scripts/validate_pr.py --repo-root . --check-all
```

---

## 4. 自動審査の流れ

1. PR を作成すると `Validate Library PR` が自動実行されます．
2. 続けて `Auto Review & Merge Library PR` が結果に応じて以下のいずれかを実行します：
   - **合格**: 自動で Approve ＆ Squash Merge され，その後 `Build Individual ZIPs & Web Catalog` が個別 ZIP と Web カタログを更新します．
   - **不備あり（フォーマット・ライセンス・重複等）**: 修正箇所をコメントし `needs-fix` ラベルを付与します．同じブランチへ修正コミットを push すれば自動で再検証されます．
   - **禁止事項違反（禁止拡張子・範囲外ファイル改変等）**: 理由をコメントし `rejected` ラベルを付与して自動クローズします．

---

## 5. 権利侵害・不適切投稿への対処ポリシー

- 第三者の著作権・商標権・ライセンスに違反するデータ，悪意あるデータ，または重大な誤りを含むライブラリについては，問題報告 Issue を受領次第，管理者の判断で予告なく削除・修正を行うことがあります．
- 投稿者は，提出するすべてのファイルについて指定したオープンライセンスで公開・再配布する正当な権利を有することを表明するものとします．
