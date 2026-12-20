# DataTable

CIの一覧など、多くの行を比べて操作する表。

- ヘッダー行：面 `layer-accent-01`、文字 `heading-compact-01`。行：面 `layer-01`、高さ `size-lg`、区切りは `border-subtle-01` の下線だけ。
- セルは折り返さない（`white-space: nowrap`）。入りきらなければ表を横スクロール。
- 先頭にチェックボックス列。選ぶと上の帯が `interactive` の一括操作バーに変わり、選択中の行は `layer-accent-01`。
- 名前の列は詳細へのリンク。IPやホスト名は `code-02`。状態は StatusIndicator、環境は Tag。
- 下にページネーション（表示件数／件数／ページ／前後）。
- 実装（React）：`@carbon/react` の `DataTable`、`TableBatchActions`、`Pagination`。
- 実装（Jinja2 / htmx）：`cds--data-table-container` / `cds--data-table` / `cds--batch-actions` / `cds--pagination`。
