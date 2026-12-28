# Pagination

表の下に付けるページ送り。表示件数・件数・ページ番号・前後ボタンを1本の帯にまとめる。

- 高さ `size-lg`（48px）、面 `layer-01`、上端に `border-subtle-01` の線。文字は `body-compact-01`。
- 左：「表示件数:」と件数の選択（10 / 25 / 50 / 100 / 500）、区切り線、「1–25 件 / 120 件」。右：ページ番号の選択と「/ 5 ページ」、前・次の 48px 角のアイコンボタン。
- 最初のページでは「前」、最後のページでは「次」を無効（アイコンを `icon-secondary`）にする。
- 選んだ表示件数はブラウザに保存し、次に開いたときも使う。
- 表を横にスクロールしても、ページ送りは動かさない（表の外に置く）。
- 実装：`@carbon/styles` の `pagination`（`cds--pagination`・`cds--pagination__left/right`・`cds--select--inline`・`cds--pagination__button--backward/forward`）。データの読み込みを DataTables などに任せる場合も、見た目はこの部品を描く。React なら `Pagination`。
