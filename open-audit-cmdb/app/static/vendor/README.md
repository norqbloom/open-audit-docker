# 同梱しているほかのライブラリ

CMDB の画面が CDN なしで動くように、次のファイルを同梱しています。

| ライブラリ | バージョン | ライセンス | ファイル |
|---|---|---|---|
| Carbon Design System のスタイル（@carbon/styles、g10 テーマ、使う部品だけ） | 1.122.0 | Apache-2.0 | `carbon/`（`../../../carbon/carbon.scss` から作る） |
| Carbon のアイコン（使う SVG だけ。@carbon/icons から） | 11.94.0 | Apache-2.0 | `../icons/carbon/` |
| Carbon の Web Components（@carbon/web-components：ui-shell、skip-to-content、button、text-input、select、checkbox、notification、breadcrumb、tag、link、tabs、search、pagination、popover、modal。esbuild でまとめたもので、Lit 3（BSD-3-Clause）、@lit/context（BSD-3-Clause）、lodash-es（MIT）、@floating-ui（MIT）、tslib（0BSD）、@carbon/icons・icon-helpers・utilities（Apache-2.0）を含む） | 2.70.0 | Apache-2.0 | `carbon/carbon-web-components.min.js`（`../../../carbon/web-components.js` から作る。含まれるパッケージのライセンス表示はファイルの最後にある） |
| DataTables（本体だけ。ページ送り・並べ替え・検索の仕組みで、見た目は含まない） | 2.3.8 | MIT | `datatables/` |
| jQuery（DataTables のブラウザ版が使う） | 3.7.1 | MIT | `jquery/` |
| IBM Plex Sans JP（太さ 400・600。@fontsource/ibm-plex-sans-jp から） | 5.3.2 | SIL OFL 1.1 | `ibm-plex/` |
| IBM Plex Sans・IBM Plex Mono（英字。@fontsource/ibm-plex-sans 5.3.1・ibm-plex-mono 5.3.2 から） | 5.3.x | SIL OFL 1.1 | `ibm-plex/` |

各フォルダに、配布元のライセンスファイルがあります。

`ibm-plex/ibm-plex.css` は fontsource の CSS から作っています。woff2 のファイルだけを残しているので、ブラウザはページで使う文字の範囲（unicode-range）のファイルだけを読み込みます。英字だけの IBM Plex Sans・Mono は、ファイルの最後で宣言しています。

## 更新のしかた

- `npm pack <パッケージ名>@<バージョン>` で取り出して展開し、同じファイルを上書きします。
- Carbon の CSS と Web Components は、取り出さずに作り直します。手順は `../../../carbon/README.md` にあります（バージョンは `../../../carbon/package.json` と `package-lock.json` で固定しています）。
