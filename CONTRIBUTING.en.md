# Contributing Guidelines (English)

🌐 **Languages**: [日本語](CONTRIBUTING.md) | **English** | [简体中文](CONTRIBUTING.zh-CN.md)

Thank you for contributing perfboard and component libraries to **NihiPerfCAD Community Library**!  
This repository uses **fully automated validation and auto-merging via GitHub Actions**: once your Pull Request passes all checks, it is automatically approved, squash-merged, packaged into an individual `.zip`, and published to the Web Catalog within a few minutes.

---

## 1. What Should (and Shouldn't) Be Submitted

To keep the catalog clean and easy to search for perfboard makers, **please avoid submitting duplicate part-number variants of generic packages**.

- **Please avoid (Duplicate generic variants)**:
  - Parts whose **package outline, mounting orientation, and pinout are essentially identical** to an existing standard or community library entry:
    - Example: adding both `IRF510` and `IRF520` when both use the standard vertical TO-220 (G-D-S) footprint (just edit the `Value` field in NihiPerfCAD after placing the generic TO-220 part).
    - Example: adding both `TL072` and `NJM4580` when both are generic DIP-8 dual op-amps.
- **Warmly welcomed**:
  - **Different package shapes or dimensions** (e.g., TO-220F insulated, TO-247, specialized electrolytic sizes, boxy relays, etc.).
  - **Different mounting orientations** (e.g., vertical vs laid-down horizontal, straight vs right-angle connectors, heatsink-mounted footprints).
  - **Modules, breakout boards, dev boards, displays, sensors, or ICs with unique pin names / pinouts** (e.g., BME280 modules, OLED/LCD modules, DC-DC boards, MCU boards, dedicated ICs).
  - **Commercial or custom universal perfboards** not already bundled with NihiPerfCAD.

*Note: Submitting an ID already present in the official NihiPerfCAD standard library fails validation; matching geometry/pin footprints triggers a duplicate-check warning comment.*

---

## 2. Predefined Category Folders

Place each library in its own folder directly inside one of the **18 predefined category folders** below (creating new top-level categories or typos will be flagged by CI).

### Component Libraries: `component/<category>/<component_id>/` (14 Categories)
| Folder | Scope | Recommended `category` in `component.toml` |
| :--- | :--- | :--- |
| `component/resistor/` | Resistors, trimpots, resistor networks | `Resistors` |
| `component/capacitor/` | Capacitors | `Capacitors` |
| `component/diode/` | Diodes, LEDs, optocouplers | `Diodes & LEDs` |
| `component/inductor/` | Inductors, coils, crystals | `Inductors` |
| `component/transistor/` | Transistors, MOSFETs, linear voltage regulators | `Transistors & FETs` |
| `component/ic/` | ICs, sockets, DIP breakout adapters | `ICs & Sockets` |
| `component/connector/` | Connectors, pin headers, terminal blocks, jacks | `Connectors & Headers` |
| `component/switch/` | Switches, relays, rotary encoders | `Switches & Relays` |
| `component/dcdc/` | DC-DC converters & power modules | `Power & DC-DC` |
| `component/mcu_board/` | MCU boards & development boards | `Modules & Dev Boards` |
| `component/sensor/` | Sensor breakout modules (temp/humidity, IMU, ToF, etc.) | `Modules & Dev Boards` |
| `component/display/` | Displays (OLED, LCD, 7-segment, dot matrix) | `Modules & Dev Boards` |
| `component/module/` | RF/Wi-Fi, motor drivers, audio, and other modules | `Modules & Dev Boards` |
| `component/other/` | Buzzers, battery holders, heatsinks, misc. | `Other` |

### Board Libraries: `board/<category>/<board_id>/` (4 Categories)
| Folder | Scope |
| :--- | :--- |
| `board/akizuki/` | Akizuki Denshi perfboards (sizes/layouts not in built-in library) |
| `board/sunhayato/` | Sunhayato universal perfboards |
| `board/commercial/` | Other commercial perfboards (Adafruit, SparkFun, generic, etc.) |
| `board/custom/` | Custom shapes / enclosure-specific boards |

---

## 3. Rules & Security Limits

### Allowed Changes per PR
- **1 PR = up to 5 new library folders**, or updates to folders you previously authored (`author` matches your GitHub username).
- PRs containing any of the following are **automatically rejected and closed**:
  - Changes outside `board/<category>/<board_id>/` and `component/<category>/<component_id>/` (e.g. `.github/`, `scripts/`, `README*.md`, `LICENSE`, `*_list.txt`).
  - Modifying or deleting another contributor's existing library folder.
  - Folder names not matching `^[a-z0-9][a-z0-9_-]{1,63}$` (lowercase ASCII letters, digits, `_`, `-` only).

### Allowed File Types, Names & Size Limits
- **Allowed extensions (whitelist)**: `.toml`, `.png`, `.svg`, `.wrl`, `.step`, `.stp`, `.kicad_mod`, `.md`
  - **Forbidden**: `.zip` (auto-generated after merge), executables/scripts (`.exe`, `.dll`, `.bat`, `.ps1`, `.sh`, `.py`, `.js`, etc.), Git executable mode (`100755`), symlinks (`120000`), submodules (`160000`), SVG with `<script>`/event handlers, VRML with `Script {` or external URLs, and Markdown with `<script>`/`<iframe>`.
- **File names, depth & PNG resolution**:
  - File/subfolder names must use safe ASCII characters (`A-Z`, `a-z`, `0-9`, `.`, `_`, `-`), no leading dot, no Windows reserved device names (`CON`, `NUL`, `AUX`, `COM1`, etc.), and at most 2 levels deep inside the library folder.
  - `.png` images must be **at most 2048 × 2048 px**.
- **Size & count limits**:
  - Max **2 MB** per file
  - Max **10 MB** total per PR
  - Max **20 files** per library folder

### Required Metadata (`author` & `license`)
Every `component.toml` / `board.toml` must specify:
- `author`: **Must match your GitHub username** (anti-spoofing check).
- `license`: One of the allowed redistributable SPDX identifiers:
  `MIT`, `CC0-1.0`, `CC-BY-4.0`, `CC-BY-SA-4.0`, `Apache-2.0`, `BSD-2-Clause`, `BSD-3-Clause`

---

## 4. TOML Templates

You can also create TOML files visually using `NihiPerfCAD-LibEditor` and simply add `author` and `license`. See the main repo's [HOW_TO_CREATE.md](https://github.com/nihinihikun/NihiPerfCAD/blob/main/library/HOW_TO_CREATE.md) for the full field reference.

> **Tip**: Write the primary `name` and `description` in **English** so international users can search easily, and optionally add localized titles under `[name_i18n]` / `[description_i18n]` (e.g., `ja`, `zh-CN`).

### Component Example: `component/sensor/sample_bme280_4p/component.toml`

- `id` **must** match `<category>/<component_id>`.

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
zh-CN = "BME280 温湿度气压传感器模块 (4P)"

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

### Board Example: `board/custom/sample_mini_10x8/board.toml`

- `id` **must** match the folder name `<board_id>`.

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
zh-CN = "示例小型洞洞板 (10x8)"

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

## 5. Local Pre-Check (Optional & Recommended)

With Python 3.11+, you can run the exact same validator locally before opening a PR:

```bash
python3 scripts/validate_pr.py --repo-root . --check-all
```

If you have `nihiperfcad-cli` (v0.2.3+) installed, you can also run the full Rust parser + 2D/3D verification:

```bash
nihiperfcad-cli validate-library component/sensor/sample_bme280_4p
```

---

## 6. Automated Review Flow

1. Opening or updating a PR triggers `Validate Library PR` (read-only).
2. `Auto Review & Merge Library PR` reads the validation result and acts automatically:
   - **Pass**: Automatically posts an **Approve** review and **Squash-Merges** the PR, then `Build Individual ZIPs & Web Catalog` publishes your ZIP and preview.
   - **Fixable issues (schema, category, license, duplicate ID, etc.)**: Posts detailed bilingual feedback and adds the `needs-fix` label. Push fixes to the same branch to re-run validation automatically.
   - **Policy/security violations (forbidden extensions, modifying files outside allowed paths, etc.)**: Posts the reason, adds the `rejected` label, and closes the PR automatically.

---

## 7. Copyright & Removal Policy

- By submitting a PR, you affirm that you have the right to distribute all included files under the declared open license.
- Maintainers reserve the right to remove or edit libraries that infringe third-party rights, violate licenses, contain malicious payloads, or have severe physical/pinout errors.
