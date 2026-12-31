# NihiPerfCAD Community Library

ユニバーサル基板 CAD アプリ **[NihiPerfCAD](https://github.com/nihinihikun/NihiPerfCAD)** のための，コミュニティ投稿（サードパーティ製）基板・部品ライブラリリポジトリです．

- **Web カタログ＆1 クリック個別 ZIP ダウンロード**: https://nihinihikun.github.io/NihiPerfCAD-Community-Library/ （Public 公開後に自動稼働）
- **アプリ本体**: https://github.com/nihinihikun/NihiPerfCAD
- **機械可読カタログ JSON**: `https://nihinihikun.github.io/NihiPerfCAD-Community-Library/catalog.json`

> **English**: Community-contributed perfboard (`board/`) and component (`component/`) library repository for **[NihiPerfCAD](https://github.com/nihinihikun/NihiPerfCAD)**. Pull Requests are automatically validated and merged via GitHub Actions, and individual `.zip` downloads with SVG previews are published to the web catalog.

---

## 1. 利用方法（欲しいライブラリを 1 個ずつダウンロードして使う）

本リポジトリでは，`component_list.txt` / `board_list.txt` をリポジトリ側では管理せず，ユーザーが **欲しい部品・基板だけを 1 個ずつ選んで導入できる** 構成にしています．

1. **[Web カタログ](https://nihinihikun.github.io/NihiPerfCAD-Community-Library/)** を開き，欲しい部品や基板を検索して **「⬇ ZIP」** ボタンから個別 ZIP をダウンロードします．
2. ZIP を展開し，中のフォルダを NihiPerfCAD のローカル `library/` 配下へコピーします（ZIP 内の `HOW_TO_INSTALL.txt` にも手順が記載されています）：
   - **部品の場合**: `library/component/<category>/<component_id>/`
   - **基板の場合**: `library/board/<board_id>/`
3. ローカルのリストファイル末尾に相対パスを 1 行追記します（カタログの「パスコピー」ボタンでそのままコピーできます）：
   - 部品: `library/component_list.txt` へ `component/<category>/<component_id>` を追記
   - 基板: `library/board_list.txt` へ `board/<board_id>` を追記
4. NihiPerfCAD でメニュー **「ライブラリ → 再読み込み」** を実行するとパレットへ即座に反映されます．

---

## 2. ライブラリを投稿する方法（自動審査・自動マージ）

自作の基板・部品ライブラリをみんなと共有したい方は，**[CONTRIBUTING.md](CONTRIBUTING.md)** の手順に沿って Pull Request（PR）を送ってください．

1. このリポジトリを Fork し，`board/<board_id>/` または `component/<category>/<component_id>/` にフォルダを追加して PR を作成します（ZIP ファイルの作成は不要です．マージ後に GitHub Actions が自動生成します）．
2. GitHub Actions が以下を **完全自動で検証** します：
   - パス・権限チェック（他人のライブラリや設定ファイルの改変禁止）
   - ファイル拡張子ホワイトリスト・バイナリ偽装・XSS・サイズ上限チェック
   - `board.toml` / `component.toml` の構文・スキーマ・ピン・外形妥当性チェック
   - `author` / オープンライセンス表記および ID・名前・形状の重複チェック
3. すべて合格すると **自動で Approve → Squash Merge** され，数分以内に個別 ZIP と Web カタログへ自動公開されます．

---

## 3. ディレクトリ構成

```text
NihiPerfCAD-Community-Library/
├── board/
│   └── <board_id>/
│       └── board.toml
├── component/
│   └── <category>/
│       └── <component_id>/
│           └── component.toml
├── scripts/
│   ├── validate_pr.py      # PR自動検証スクリプト（読み取り専用）
│   └── build_catalog.py    # 個別ZIP・SVGプレビュー・Webカタログ自動生成
└── .github/workflows/
    ├── validate_pr.yml     # 第1段: PR自動検証
    ├── auto_review.yml     # 第2段: 自動コメント・Approve・Merge / Reject
    └── build_catalog.yml   # 個別ZIP & GitHub Pages カタログ公開
```

---

## 4. 問題報告・削除ポリシー・免責

- 本リポジトリに投稿されたライブラリは各投稿者の責任で公開されており，寸法・ピン配置・3D 形状の正確性については使用前に必ずデータシート等でご確認ください．
- 権利侵害・ライセンス違反・悪質なデータ・重大な誤りを含むライブラリを発見された場合は，**Issues の「ライブラリの問題報告・削除要請」** からお知らせください．管理者判断にて速やかに削除・修正対応を行います．
- リポジトリ基盤・スクリプトのライセンスは [MIT License](LICENSE)，各ライブラリはそれぞれの `board.toml` / `component.toml` に記載されたオープンライセンスに従います．
