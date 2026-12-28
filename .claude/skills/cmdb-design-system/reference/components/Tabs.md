# Tabs

同じ対象の情報を切り替える線タブ（Line tabs）。デバイス詳細の「概要／ハードウェア／ソフトウェア／設定／変更履歴」に使う。

- 高さ `size-lg`。下に `border-subtle-01` の2px線、選択中は `interactive` の2px下線＋太字。
- 数があるものは名前の後ろに `text-secondary` で添える（「ハードウェア 11」）。データのないタブは押せない状態にする。
- 左右の矢印キー・Home・End で移動する。開いているタブは URL の `#hardware` などで表し、直接開けるようにする。
- 実装：`@carbon/styles` の `tabs`（`cds--tabs`・`cds--tab--list`・`cds--tabs__nav-item`・`cds--tabs__nav-item--selected`）に `role="tablist"`・`role="tab"`・`aria-selected` を付け、切り替えは小さな JS で行う。React なら `Tabs`・`TabList`・`Tab`。
