# Breadcrumb

今いる画面の位置を示し、上の階層へ戻るためのリンク列。ページタイトルのすぐ上に置く。

- 文字は `body-compact-01`。上の階層は `link-primary` のリンク、最後（今いる画面）はリンクにせず `text-primary`。
- 区切りは「/」、前後に `spacing-03`。末尾には区切りを付けない。
- 一覧のトップ画面では、分類名（「インベントリ」「管理」）だけを出してよい。
- 実装：`@carbon/styles` の `breadcrumb`（`cds--breadcrumb`・`cds--breadcrumb-item`・`cds--breadcrumb-item--current`、`cds--breadcrumb--no-trailing-slash`）。React なら `Breadcrumb`。
