# 贡献指南（简体中文）

🌐 **语言 / Languages**: [日本語](CONTRIBUTING.md) | [English](CONTRIBUTING.en.md) | **简体中文**

欢迎向 **NihiPerfCAD Community Library** 贡献洞洞板与电子元件库！  
本仓库使用 **GitHub Actions 全自动审核与合并**：只要 PR 通过全部校验，无需等待人工审核即可自动 Approve 并 Squash Merge，几分钟内生成独立 ZIP 并上线至在线目录。

> **说明**：维护者主要使用日语与英语，简体中文文档可能存在翻译不够自然之处；如遇细节差异，请以 [日本語](CONTRIBUTING.md) 或 [English](CONTRIBUTING.en.md) 版本为准。

---

## 1. 投稿原则（避免重复通用封装）

为了保持目录清晰易搜，**请避免提交与现有官方或社区库封装、姿态、引脚完全相同的通用元件型号变体**。

- **请避免提交**：
  - 与现有标准库或社区库**外形封装、安装方向、引脚定义基本一致的同封装不同型号**（例如同样立式 TO-220 的 `IRF510` 与 `IRF520` —— 在软件中放置通用 TO-220 后直接修改 `Value` 即可；或同为通用 DIP-8 双运放的 `TL072` 与 `NJM4580`）。
- **非常欢迎提交**：
  - **不同外形封装或尺寸的元件**（如全绝缘 TO-220F、TO-247、特殊尺寸电解电容、继电器等）。
  - **不同安装姿态**（如立式 vs 卧式、直插 vs 弯针排母/连接器、带散热片封装等）。
  - **带专用引脚定义的模块、传感器、显示模块、开发板或专用 IC**（如 BME280、OLED/LCD、DC-DC 模块、单片机开发板等）。
  - **官方未收录的市售或自定义洞洞板**。

---

## 2. 预定义分类目录（共 18 个）

请务必将每个库作为独立子文件夹放在以下预定义分类目录中（擅自新建分类目录或拼写错误会被 CI 拦截）。

### 元件库：`component/<category>/<component_id>/`（14 类）
| 目录 | 适用范围 | `component.toml` 推荐 `category` |
| :--- | :--- | :--- |
| `component/resistor/` | 电阻、可调电阻、排阻 | `Resistors` |
| `component/capacitor/` | 电容 | `Capacitors` |
| `component/diode/` | 二极管、LED、光耦 | `Diodes & LEDs` |
| `component/inductor/` | 电感、线圈、晶振 | `Inductors` |
| `component/transistor/` | 三极管、MOSFET、三端稳压器 | `Transistors & FETs` |
| `component/ic/` | IC、插座、DIP 转接板 | `ICs & Sockets` |
| `component/connector/` | 连接器、排针排母、接线端子、插座 | `Connectors & Headers` |
| `component/switch/` | 开关、继电器、旋转编码器 | `Switches & Relays` |
| `component/dcdc/` | DC-DC 转换器与电源模块 | `Power & DC-DC` |
| `component/mcu_board/` | 单片机开发板 | `Modules & Dev Boards` |
| `component/sensor/` | 传感器模块（温湿度、IMU、测距等） | `Modules & Dev Boards` |
| `component/display/` | 显示器（OLED、LCD、数码管、点阵） | `Modules & Dev Boards` |
| `component/module/` | 通信、电机驱动、音频及其他模块 | `Modules & Dev Boards` |
| `component/other/` | 蜂鸣器、电池盒、散热片等其他元件 | `Other` |

### 电路板库：`board/<category>/<board_id>/`（4 类）
| 目录 | 适用范围 |
| :--- | :--- |
| `board/akizuki/` | 秋月电子系洞洞板（官方标准库未收录规格） |
| `board/sunhayato/` | Sunhayato 万能板 |
| `board/commercial/` | 其他市售通用洞洞板（Adafruit、SparkFun 等） |
| `board/custom/` | 自定义外形 / 专用外壳洞洞板 |

---

## 3. 基本规则与安全限制

### 允许的 PR 修改范围
- **单个 PR 最多新增 5 个库文件夹**，或更新您本人此前提交的文件夹（`author` 需与您的 GitHub 用户名一致）。
- 包含以下内容的 PR 将被**自动拒绝并关闭**：
  - 修改 `board/<category>/<board_id>/` 与 `component/<category>/<component_id>/` 以外的任意文件（如 `.github/`、`scripts/`、`README*.md`、`LICENSE`、`*_list.txt` 等）。
  - 修改或删除其他贡献者已有的库文件夹。
  - 文件夹名不符合 `^[a-z0-9][a-z0-9_-]{1,63}$`（仅允许小写英文字母、数字、`_`、`-`）。

### 允许的文件类型、命名与大小限制
- **允许的扩展名（白名单）**：`.toml`、`.png`、`.svg`、`.wrl`、`.step`、`.stp`、`.kicad_mod`、`.md`
  - **禁止**：`.zip`（合并后自动生成）、可执行文件/脚本（`.exe`、`.dll`、`.bat`、`.ps1`、`.sh`、`.py`、`.js` 等）、Git 可执行权限（`100755`）、符号链接、子模块、含脚本的 SVG / VRML（`Script {` 或外部 URL）及含 `<script>` 的 Markdown。
- **文件名、层级与图片尺寸**：
  - 文件名/子目录名仅允许安全 ASCII 字符（英文字母、数字、`.`、`_`、`-`），禁止隐藏文件（`.` 开头）及 Windows 保留设备名（`CON`、`NUL`、`AUX`、`COM1` 等），库文件夹内最多 2 层子目录。
  - `.png` 图片分辨率**不得超过 2048 × 2048 px**。
- **大小与数量限制**：单文件 ≤ **2 MB**，单个 PR 总计 ≤ **10 MB**，单文件夹 ≤ **20 个文件**。

### 必填元数据（`author` 与 `license`）
每个 `component.toml` / `board.toml` 必须填写：
- `author`：**必须与 PR 提交者的 GitHub 用户名一致**（防止冒充）。
- `license`：允许的开源协议标识符之一：`MIT`, `CC0-1.0`, `CC-BY-4.0`, `CC-BY-SA-4.0`, `Apache-2.0`, `BSD-2-Clause`, `BSD-3-Clause`。

---

## 4. TOML 模板示例

您也可以使用 `NihiPerfCAD-LibEditor` 可视化创建 TOML 后再补充 `author` 和 `license`。完整字段说明请参阅主仓库的 [HOW_TO_CREATE.md](https://github.com/nihinihikun/NihiPerfCAD/blob/main/library/HOW_TO_CREATE.md)。

> **建议**：主字段 `name` 和 `description` 建议使用**英文**以便全球用户搜索，并可在 `[name_i18n]` / `[description_i18n]` 中补充 `zh-CN`、`ja` 等多语言名称。

### 元件示例：`component/sensor/sample_bme280_4p/component.toml`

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

### 电路板示例：`board/custom/sample_mini_10x8/board.toml`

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

## 5. 本地预校验（可选，推荐）

安装 Python 3.11+ 后，可在提交 PR 前在本地运行与 CI 完全一致的校验：

```bash
python3 scripts/validate_pr.py --repo-root . --check-all
```

---

## 6. 自动审核流程与版权声明

1. 提交或更新 PR 后，会自动运行 `Validate Library PR`。
2. 随后 `Auto Review & Merge Library PR` 根据结果自动执行 **Approve + Squash Merge**，或留言指出需修改项（打上 `needs-fix` 标签），或对违规安全项自动关闭（打上 `rejected` 标签）。
3. 提交者须确保对所提交文件拥有以所声明开源协议公开及再分发的合法权利；若涉及侵权或严重错误，管理员有权在不事先通知的情况下移除或修正。
