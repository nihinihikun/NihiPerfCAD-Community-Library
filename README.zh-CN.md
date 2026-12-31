# NihiPerfCAD Community Library

🌐 **语言 / Languages**: [日本語](README.md) | [English](README.en.md) | **简体中文**

本仓库是洞洞板（万能板）CAD 软件 **[NihiPerfCAD](https://github.com/nihinihikun/NihiPerfCAD)** 的社区贡献（第三方）电路板与电子元件库仓库。

- **在线目录与一键单独下载 ZIP**：https://nihinihikun.github.io/NihiPerfCAD-Community-Library/ *(仓库公开后自动上线，支持中文 / English / 日本語切换)*
- **主程序仓库**：https://github.com/nihinihikun/NihiPerfCAD
- **机器可读目录 JSON**：`https://nihinihikun.github.io/NihiPerfCAD-Community-Library/catalog.json`

> **说明**：维护者主要使用日语与英语，简体中文文档可能存在翻译不够自然之处；如遇歧义，请以 [日本語](README.md) 或 [English](README.en.md) 文档为准。

---

## 1. 使用方法（按需逐个下载）

本仓库不在全局维护 `component_list.txt` / `board_list.txt`，您可以**只挑选需要的单个元件或洞洞板下载导入**，避免元件库杂乱。

1. 打开 **[在线目录](https://nihinihikun.github.io/NihiPerfCAD-Community-Library/)**，按分类或关键词搜索，点击所需元件/电路板上的 **⬇ ZIP** 按钮下载独立压缩包。
2. 解压 ZIP，将其中的文件夹复制到本地 NihiPerfCAD 的 `library/` 目录下（压缩包内也附带 `HOW_TO_INSTALL.txt` 安装说明）：
   - **元件**：`library/component/<category>/<component_id>/`
   - **电路板**：`library/board/<board_id>/`
3. 在本地索引文件末尾追加一行相对路径（可点击在线目录的 **复制路径** 按钮直接复制）：
   - 元件：在 `library/component_list.txt` 末尾追加 `component/<category>/<component_id>`
   - 电路板：在 `library/board_list.txt` 末尾追加 `board/<board_id>`
4. 在 NihiPerfCAD 中点击菜单 **“库 → 重新加载”** 即可立即使用。

---

## 2. 如何贡献元件/电路板库（全自动审核与合并）

欢迎全球电子爱好者通过 Pull Request 分享自制元件与洞洞板库！详细规则请参阅 **[CONTRIBUTING.zh-CN.md](CONTRIBUTING.zh-CN.md)**。

- **避免重复投稿原则**：请避免为已有通用封装重复提交仅型号不同的元件（例如同样 TO-220 封装的 `IRF510` 与 `IRF520`，在软件内修改 `Value` 即可）。我们非常欢迎提交**不同外形封装、不同安装姿态（立式/卧式等）、带专用引脚定义的传感器/模块/开发板，以及官方未收录的市售或自定义洞洞板**。
- **提交流程**：
  1. Fork 本仓库，在预定义分类目录下新增您的文件夹（`board/<category>/<board_id>/` 或 `component/<category>/<component_id>/`）并提交 PR（**无需提交 `.zip` 文件**，合并后由 GitHub Actions 自动生成）。
  2. GitHub Actions 将自动校验路径、扩展名、安全性、TOML 结构、开源协议、作者名一致性、引脚物理合理性、与官方/现有库重复检查，以及基于 `nihiperfcad-cli` 的实机解析与 2D/3D 生成校验。
  3. 全部通过后将**自动 Approve 并 Squash Merge**，几分钟内即可在线生成单独 ZIP 与 SVG 预览。

---

## 3. 分类目录结构

```text
NihiPerfCAD-Community-Library/
├── board/
│   ├── akizuki/            # 秋月电子系洞洞板（官方标准库未收录规格）
│   ├── sunhayato/          # Sunhayato 万能板
│   ├── commercial/         # 其他市售通用洞洞板（Adafruit、SparkFun 等）
│   └── custom/             # 自定义外形 / 专用外壳板
├── component/
│   ├── resistor/           # 电阻、可调电阻、排阻
│   ├── capacitor/          # 电容
│   ├── diode/              # 二极管、LED、光耦
│   ├── inductor/           # 电感、线圈、晶振
│   ├── transistor/         # 三极管、MOSFET、三端稳压器
│   ├── ic/                 # IC、插座、DIP 转接板
│   ├── connector/          # 连接器、排针排母、接线端子、插座
│   ├── switch/             # 开关、继电器、旋转编码器
│   ├── dcdc/               # DC-DC 转换器与电源模块
│   ├── mcu_board/          # 单片机开发板
│   ├── sensor/             # 传感器模块（温湿度、IMU、测距等）
│   ├── display/            # 显示模块（OLED、LCD、数码管、点阵）
│   ├── module/             # 通信、电机驱动、音频及其他功能模块
│   └── other/              # 蜂鸣器、电池盒、散热片等其他元件
├── scripts/
│   ├── validate_pr.py            # PR 自动校验脚本（只读）
│   ├── build_catalog.py          # 独立 ZIP、SVG 预览与在线目录生成器
│   └── official_catalog_ids.json # 主程序官方标准库查重快照
└── .github/workflows/
    ├── validate_pr.yml           # 第 1 阶段：PR 自动校验
    ├── auto_review.yml           # 第 2 阶段：自动评论、Approve/Merge 或关闭
    └── build_catalog.yml         # 第 3 阶段：生成独立 ZIP 并部署 GitHub Pages
```

---

## 4. 问题反馈、删除策略与免责声明

- 本仓库的库文件由各贡献者自行维护，焊接或制作前请务必对照官方数据手册核对尺寸、引脚排列与 3D 干涉情况。
- 若发现版权/协议侵权、恶意文件或严重引脚错误，请通过 Issues 的 **Report Library Issue or Removal** 提交反馈，管理员核实后将及时删除或修正。
- 仓库基础设施与脚本采用 [MIT License](LICENSE)，各元件/电路板库遵循其 `board.toml` / `component.toml` 中声明的开源协议。
