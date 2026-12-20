# Tabs

同じ対象の情報を切り替える線タブ（Line tabs）。CI詳細の「概要／属性／関連…」や、一覧のCIクラス切り替えに使う。

- 高さ `size-lg`。下に `border-subtle-01` の2px線、選択中は `interactive` の2px下線＋太字。
- 件数があるものは「関連（6）」のように括弧で添える。
- 実装（React）：`@carbon/react` の `Tabs`、`TabList`、`Tab`。
- 実装（Jinja2 / htmx）：`cds--tabs` / `cds--tabs__nav-item` / `cds--tabs__nav-item--selected`。
