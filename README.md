# NihiPerfCAD Community Library

🌐 **Languages**: **日本語** | [English](README.en.md) | [简体中文](README.zh-CN.md)

ユニバーサル基板 CAD アプリ **[NihiPerfCAD](https://github.com/nihinihikun/NihiPerfCAD)** のための，コミュニティ投稿（サードパーティ製）基板・部品ライブラリリポジトリです．

- **Web カタログ＆1 クリック個別 ZIP ダウンロード**: https://nihinihikun.github.io/NihiPerfCAD-Community-Library/ （Public 公開後に自動稼働・多言語対応）
- **アプリ本体**: https://github.com/nihinihikun/NihiPerfCAD
- **機械可読カタログ JSON**: `https://nihinihikun.github.io/NihiPerfCAD-Community-Library/catalog.json`

> **For International Contributors**: Read **[README.en.md](README.en.md)** and **[CONTRIBUTING.en.md](CONTRIBUTING.en.md)** (English) or **[README.zh-CN.md](README.zh-CN.md)** / **[CONTRIBUTING.zh-CN.md](CONTRIBUTING.zh-CN.md)** (简体中文). Pull Requests are automatically validated and merged via GitHub Actions!
>
> ※ 日本語・英語以外の言語ドキュメントには翻訳上の不自然な表現が含まれる場合があります．仕様の正本は日本語版・英語版を参照してください．

---

## 1. 利用方法（欲しいライブラリを 1 個ずつダウンロードして使う）

本リポジトリでは，`component_list.txt` / `board_list.txt` をリポジトリ側では管理せず，ユーザーが **欲しい部品・基板だけを 1 個ずつ選んで導入できる** 構成にしています．

1. **[Web カタログ](https://nihinihikun.github.io/NihiPerfCAD-Community-Library/)** を開き，欲しい部品や基板をカテゴリやキーワードで検索して **「⬇ ZIP」** ボタンから個別 ZIP をダウンロードします．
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

- **重複投稿に関する基本方針**: 既存の標準・コミュニティライブラリと同じ汎用パッケージの型番違い（例：同じ TO-220 の IRF510 と IRF520）の重複追加は避け，**パッケージ形状・実装姿勢（縦置き／横倒し等）・固有のピン配列が異なる部品・モジュール・基板** を投稿してください．
- **投稿手順**:
  1. このリポジトリを Fork し，所定のカテゴリフォルダ配下（`board/<category>/<board_id>/` または `component/<category>/<component_id>/`）にフォルダを追加して PR を作成します（ZIP ファイルの作成は不要です．マージ後に GitHub Actions が自動生成します）．
  2. GitHub Actions がパス・拡張子・セキュリティ・TOML スキーマ・ライセンス・公式＆既存ライブラリとの重複を **完全自動で検証** します．
  3. すべて合格すると **自動で Approve → Squash Merge** され，数分以内に個別 ZIP と Web カタログへ自動公開されます．

---

## 3. カテゴリ構成

```text
NihiPerfCAD-Community-Library/
├── board/
│   ├── akizuki/            # 秋月電子系（標準未収録のサイズ・特殊基板）
│   ├── sunhayato/          # サンハヤト系ユニバーサル基板
│   ├── commercial/         # その他市販品
│   └── custom/             # オリジナル形状・特定ケース向け基板
├── component/
│   ├── resistor/           # 抵抗・半固定抵抗・抵抗アレイ
│   ├── capacitor/          # コンデンサ
│   ├── diode/              # ダイオード・LED・フォトカプラ
│   ├── inductor/           # インダクタ・コイル・水晶振動子
│   ├── transistor/         # トランジスタ・MOSFET・三端子レギュレータ
│   ├── ic/                 # IC・ソケット・DIP 変換基板
│   ├── connector/          # コネクタ・ピンヘッダ・端子台・ジャック
│   ├── switch/             # スイッチ・リレー・ロータリーエンコーダ
│   ├── dcdc/               # DC-DC コンバータ・電源モジュール
│   ├── mcu_board/          # マイコンボード・開発ボード
│   ├── sensor/             # センサーモジュール
│   ├── display/            # 表示器（OLED・LCD・7 セグ等）
│   ├── module/             # 通信・モータードライバ・オーディオ・その他モジュール
│   └── other/              # その他（ブザー・電池ホルダ・ヒートシンク等）
├── scripts/
│   ├── validate_pr.py          # PR 自動検証スクリプト（読み取り専用）
│   ├── build_catalog.py        # 個別 ZIP・SVG プレビュー・Web カタログ自動生成
│   └── official_catalog_ids.json # 本体公式標準ライブラリの重複照合リスト
└── .github/workflows/
    ├── validate_pr.yml         # 第 1 段: PR 自動検証
    ├── auto_review.yml         # 第 2 段: 自動コメント・Approve・Merge / Reject
    └── build_catalog.yml       # 個別 ZIP & GitHub Pages カタログ公開
```

---

## 4. 問題報告・削除ポリシー・免責

- 本リポジトリに投稿されたライブラリは各投稿者の責任で公開されており，寸法・ピン配置・3D 形状の正確性については使用前に必ずデータシート等でご確認ください．
- 権利侵害・ライセンス違反・悪質なデータ・重大な誤りを含むライブラリを発見された場合は，**Issues の「ライブラリの問題報告・削除要請」** からお知らせください．管理者判断にて速やかに削除・修正対応を行います．
- リポジトリ基盤・スクリプトのライセンスは [MIT License](LICENSE)，各ライブラリはそれぞれの `board.toml` / `component.toml` に記載されたオープンライセンスに従います．
