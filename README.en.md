# NihiPerfCAD Community Library

🌐 **Languages**: [日本語](README.md) | **English** | [简体中文](README.zh-CN.md)

Community-contributed (third-party) perfboard and electronic component library repository for **[NihiPerfCAD](https://github.com/nihinihikun/NihiPerfCAD)** — a KiCad-style cross-platform universal perfboard CAD editor.

- **Web Catalog & 1-Click Individual ZIP Downloads**: https://nihinihikun.github.io/NihiPerfCAD-Community-Library/ *(automatically live after the repository is made public; supports EN / JA / 简体中文)*
- **Main Application Repository**: https://github.com/nihinihikun/NihiPerfCAD
- **Machine-Readable Catalog JSON**: `https://nihinihikun.github.io/NihiPerfCAD-Community-Library/catalog.json`

---

## 1. How to Use (Download Only What You Need)

This repository does **not** track global `component_list.txt` / `board_list.txt` files, so you can pick and download **individual libraries one by one** without cluttering your local palette.

1. Open the **[Web Catalog](https://nihinihikun.github.io/NihiPerfCAD-Community-Library/)**, search by category or keyword, and click **⬇ ZIP** on the part or board you want.
2. Extract the ZIP and copy its folder into your local NihiPerfCAD `library/` directory (each ZIP also includes a `HOW_TO_INSTALL.txt` guide):
   - **Component**: `library/component/<category>/<component_id>/`
   - **Board**: `library/board/<board_id>/`
3. Append one relative path line to your local index file (use the catalog's **Copy Path** button):
   - Component: append `component/<category>/<component_id>` to `library/component_list.txt`
   - Board: append `board/<board_id>` to `library/board_list.txt`
4. In NihiPerfCAD, select **Library → Reload** to load the new part or board immediately.

---

## 2. How to Contribute (Fully Automated Review & Merge)

Contributions from makers around the world are welcome! Please follow **[CONTRIBUTING.en.md](CONTRIBUTING.en.md)** to submit a Pull Request.

- **Anti-Duplication Policy**: Avoid adding duplicate part-number variants of generic packages already covered by standard or existing libraries (e.g., `IRF510` vs `IRF520` in the same TO-220 package — just change the `Value` field in NihiPerfCAD). We warmly welcome **distinct physical packages, mounting orientations (vertical vs right-angle/laid-down), modules/dev boards/sensors with unique pinouts, and custom/commercial perfboards**.
- **Workflow**:
  1. Fork this repository, add your library folder under one of the predefined category folders (`board/<category>/<board_id>/` or `component/<category>/<component_id>/`), and open a Pull Request. *(Do **not** commit `.zip` files — GitHub Actions builds them automatically after merge.)*
  2. GitHub Actions automatically validates paths, file types, security, TOML schema, license, author matching, physical pin sanity, duplicates, and (when available) real parsing + 2D/3D generation via `nihiperfcad-cli`.
  3. Passing PRs are **automatically Approved and Squash-Merged**, and your individual ZIP + SVG preview appear on the Web Catalog within a few minutes.

---

## 3. Category Structure

```text
NihiPerfCAD-Community-Library/
├── board/
│   ├── akizuki/            # Akizuki Denshi perfboards (sizes/layouts not in built-in library)
│   ├── sunhayato/          # Sunhayato universal perfboards
│   ├── commercial/         # Other commercial perfboards (Adafruit, SparkFun, generic, etc.)
│   └── custom/             # Custom shapes / enclosure-specific boards
├── component/
│   ├── resistor/           # Resistors, trimpots, resistor networks
│   ├── capacitor/          # Capacitors
│   ├── diode/              # Diodes, LEDs, optocouplers
│   ├── inductor/           # Inductors, coils, crystals
│   ├── transistor/         # Transistors, MOSFETs, linear voltage regulators
│   ├── ic/                 # ICs, sockets, DIP breakout adapters
│   ├── connector/          # Connectors, pin headers, terminal blocks, jacks
│   ├── switch/             # Switches, relays, rotary encoders
│   ├── dcdc/               # DC-DC converters & power modules
│   ├── mcu_board/          # MCU boards & development boards
│   ├── sensor/             # Sensor breakout modules (temp/humidity, IMU, ToF, etc.)
│   ├── display/            # Displays (OLED, LCD, 7-segment, dot matrix)
│   ├── module/             # RF/Wi-Fi, motor drivers, audio, and other modules
│   └── other/              # Buzzers, battery holders, heatsinks, misc.
├── scripts/
│   ├── validate_pr.py            # Read-only automated PR validator
│   ├── build_catalog.py          # Individual ZIP, SVG preview & Web Catalog generator
│   └── official_catalog_ids.json # Snapshot of built-in NihiPerfCAD official library IDs
└── .github/workflows/
    ├── validate_pr.yml           # Stage 1: Untrusted PR validation (read-only)
    ├── auto_review.yml           # Stage 2: Automated review, approve/merge or reject
    └── build_catalog.yml         # Stage 3: Individual ZIPs & GitHub Pages deployment
```

---

## 4. Reporting Issues, Removal Policy & Disclaimer

- Libraries in this repository are contributed and maintained by their respective authors. Always verify physical dimensions, pinouts, and 3D clearance against official datasheets before soldering or manufacturing.
- If you find copyright/license violations, malicious files, or serious pinout errors, please open a **Report Library Issue or Removal** issue. Maintainers may remove or correct problematic entries without prior notice.
- Repository infrastructure and scripts are licensed under the [MIT License](LICENSE). Each library is distributed under the open license specified in its `board.toml` / `component.toml`.
