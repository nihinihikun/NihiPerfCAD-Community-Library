# 投稿ガイドライン / Contributing Guidelines

**NihiPerfCAD Community Library** への基板・部品ライブラリの投稿を歓迎します．  
本リポジトリでは **GitHub Actions による完全自動審査・自動マージ** を行っており，ルールを満たした PR は管理者レビュー待ちなしで自動的にマージされ，数分以内に個別 ZIP ＆ Web カタログへ公開されます．

> **English summary**: Fork this repository, add your folder under one of the predefined category directories (`board/<board_category>/<board_id>/` or `component/<component_category>/<component_id>/`) with `author` and an allowed SPDX `license` in the TOML, and open a Pull Request. Avoid adding duplicate part-number variants of generic packages already covered by standard/existing libraries (e.g. IRF510 vs IRF520 in the same TO-220 package). Do **not** commit `.zip` files or `*_list.txt`.

---

## 1. 何を投稿すべきか（重複・型番違いに関する方針）

ユニバーサル基板 CAD としての検索性・品質を保つため，**実質同じ汎用パッケージの型番違いによる重複追加は避けてください**．

- **投稿を控えてほしい例（NG）**:
  - 既存の標準・コミュニティライブラリと **パッケージ外形・実装姿勢・ピン配置＆ピン配列が実質同じ汎用部品の型番違い**
    - 例：同じ TO-220（G-D-S）の `IRF510` と `IRF520`（配置後にアプリの `Value` 欄で型番を書き換えて使用してください）
    - 例：同じ汎用 DIP-8 オペアンプの `TL072` と `NJM4580` など
- **投稿を歓迎する例（OK）**:
  - **パッケージ形状・サイズが違うもの**（例：TO-220 vs TO-220F 絶縁型 vs TO-247，特殊サイズ電解コンデンサ，角型リレー等）
  - **実装姿勢が違うもの**（例：縦置き vs 横倒し，垂直コネクタ vs L 字横型，放熱器付き等）
  - **固有のピンアサイン・ピン名に価値がある部品・モジュール・開発ボード**（例：センサーモジュール，OLED/LCD 表示器，通信モジュール，DC-DC モジュール，マイコンボード，ピン配列が異なる専用 IC 等）
  - **標準未収録の市販・カスタムユニバーサル基板**

※ NihiPerfCAD 本体の公式標準ライブラリに収録済みの ID と重複する投稿は自動チェックでエラーとなり，形状・ピン配置が一致する投稿には重複確認の警告コメントが付きます．

---

## 2. 固定カテゴリフォルダ一覧

必ず以下の **事前定義されたカテゴリフォルダ** の配下に 1 ライブラリ＝1 フォルダで配置してください（新規カテゴリの勝手な作成やスペルミスは自動チェックで差し戻されます）．

### 部品ライブラリ：`component/<category>/<component_id>/`（14 カテゴリ）
| フォルダ | 対象 | `component.toml` の推奨 `category` |
| :--- | :--- | :--- |
| `component/resistor/` | 抵抗・半固定抵抗・抵抗アレイ | `Resistors` |
| `component/capacitor/` | コンデンサ | `Capacitors` |
| `component/diode/` | ダイオード・LED・フォトカプラ | `Diodes & LEDs` |
| `component/inductor/` | インダクタ・コイル・水晶振動子 | `Inductors` |
| `component/transistor/` | トランジスタ・MOSFET・三端子レギュレータ | `Transistors & FETs` |
| `component/ic/` | IC・ソケット・DIP 変換基板 | `ICs & Sockets` |
| `component/connector/` | コネクタ・ピンヘッダ・端子台・ジャック | `Connectors & Headers` |
| `component/switch/` | スイッチ・リレー・ロータリーエンコーダ | `Switches & Relays` |
| `component/dcdc/` | DC-DC コンバータ・電源モジュール | `Power & DC-DC` |
| `component/mcu_board/` | マイコンボード・開発ボード | `Modules & Dev Boards` |
| `component/sensor/` | センサーモジュール（温湿度・IMU・測距等） | `Modules & Dev Boards` |
| `component/display/` | 表示器（OLED・LCD・7 セグ・ドットマトリクス） | `Modules & Dev Boards` |
| `component/module/` | 通信・モータードライバ・オーディオ・その他モジュール | `Modules & Dev Boards` |
| `component/other/` | その他（ブザー・電池ホルダ・ヒートシンク等） | `Other` |

### 基板ライブラリ：`board/<category>/<board_id>/`（4 カテゴリ）
| フォルダ | 対象 |
| :--- | :--- |
| `board/akizuki/` | 秋月電子系（標準未収録のサイズ・特殊基板） |
| `board/sunhayato/` | サンハヤト系ユニバーサル基板 |
| `board/commercial/` | その他市販品（エレキット・SparkFun・Adafruit・市販汎用等） |
| `board/custom/` | オリジナル形状・特定ケース向け基板 |

---

## 3. 投稿の基本ルール・制限

### 許可される変更範囲
- **1 PR ＝ 新規ライブラリフォルダの追加**（最大 5 フォルダまで），または **自分が過去に投稿したフォルダ（`author` が自分の GitHub ID と一致）の修正** のみ許可されます．
- 以下の変更が含まれる PR は **自動でリジェクト・クローズ** されます：
  - `board/<category>/<board_id>/` および `component/<category>/<component_id>/` 以外のファイル（`.github/`, `scripts/`, `README.md`, `LICENSE`, `*_list.txt` 等）の変更
  - 他の投稿者が作成した既存ライブラリの改変・削除
  - フォルダ名に英小文字・数字・`_`・`-` 以外を使用（正規表現: `^[a-z0-9][a-z0-9_-]{1,63}$`）

### 許可されるファイル種別とサイズ上限
- **許可拡張子（ホワイトリスト）**: `.toml`, `.png`, `.svg`, `.wrl`, `.step`, `.stp`, `.kicad_mod`, `.md`
  - `.zip`（マージ後に自動生成するため不要），実行ファイル・スクリプト（`.exe`, `.dll`, `.bat`, `.ps1`, `.sh`, `.py`, `.js` 等），Git 実行権限（`100755`）・シンボリックリンク・サブモジュール，スクリプト入り SVG / VRML（`Script {`・外部 URL）は禁止です．
- **ファイル名・階層・画像解像度ルール**:
  - ファイル名・サブフォルダ名は安全な ASCII 文字（英数字・`.`・`_`・`-`）のみとし，隠しファイル（`.` 始まり）や Windows 予約名（`CON`, `NUL`, `AUX`, `COM1` 等），深すぎるサブ階層（ライブラリ直下から最大 2 階層まで）は禁止です．
  - `.png` 画像の解像度は **最大 2048×2048 px** までです．
- **サイズ・ファイル数上限**:
  - 1 ファイルあたり **2 MB 以下**
  - 1 PR 合計 **10 MB 以下**
  - 1 フォルダあたり **20 ファイル以下**

### ライセンス・作者名の記載（必須）
`component.toml` / `board.toml` に必ず `author`（**PR 作成者ご自身の GitHub ユーザー名と一致**させること）と再配布可能なオープンライセンス `license` を記載してください（なりすまし防止のため，一般投稿では `author` と PR 作成者 ID が一致しない場合エラーとなります）．

- **許可される `license` 識別子**: `MIT`, `CC0-1.0`, `CC-BY-4.0`, `CC-BY-SA-4.0`, `Apache-2.0`, `BSD-2-Clause`, `BSD-3-Clause`

---

## 4. TOML テンプレート

詳しい項目仕様は本体の [HOW_TO_CREATE.md](https://github.com/nihinihikun/NihiPerfCAD/blob/main/library/HOW_TO_CREATE.md) も参照してください（`NihiPerfCAD-LibEditor` で作成した TOML に `author` と `license` を足すだけでも投稿できます）．

### 部品ライブラリ例：`component/sensor/sample_bme280_4p/component.toml`

- `id` は必ず `<category>/<component_id>` と一致させてください．

```toml
schema_version = 1
id = "sensor/sample_bme280_4p"
name = "BME280 I2C Breakout (4P)"
category = "Modules & Dev Boards"
ref_prefix = "U"
default_value = "BME280"
description = "4-pin 2.54mm pitch BME280 temperature/humidity/pressure I2C module."
author = "your-github-username"
license = "MIT"
variable_span = false

[name_i18n]
ja = "BME280 温湿度気圧センサーモジュール (4P)"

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

### 基板ライブラリ例：`board/custom/sample_mini_10x8/board.toml`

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

## 5. PR 作成前の手元検証（任意・推奨）

Python 3.11 以上があれば，手元で CI とまったく同じ検証を実行できます：

```bash
python3 scripts/validate_pr.py --repo-root . --check-all
```

---

## 6. 自動審査の流れ

1. PR を作成すると `Validate Library PR` が自動実行されます．
2. 続けて `Auto Review & Merge Library PR` が結果に応じて以下のいずれかを実行します：
   - **合格**: 自動で Approve ＆ Squash Merge され，その後 `Build Individual ZIPs & Web Catalog` が個別 ZIP と Web カタログを更新します．
   - **不備あり（フォーマット・カテゴリ・ライセンス・重複等）**: 修正箇所をコメントし `needs-fix` ラベルを付与します．同じブランチへ修正コミットを push すれば自動で再検証されます．
   - **禁止事項違反（禁止拡張子・範囲外ファイル改変等）**: 理由をコメントし `rejected` ラベルを付与して自動クローズします．

---

## 7. 権利侵害・不適切投稿への対処ポリシー

- 第三者の著作権・商標権・ライセンスに違反するデータ，悪意あるデータ，または重大な誤りを含むライブラリについては，問題報告 Issue を受領次第，管理者の判断で予告なく削除・修正を行うことがあります．
- 投稿者は，提出するすべてのファイルについて指定したオープンライセンスで公開・再配布する正当な権利を有することを表明するものとします．
