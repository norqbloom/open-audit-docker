# Search

文字を入れて表を絞り込む検索欄。表のツールバーの左端に、ツールバーと同じ高さで置く。

- 高さ `size-lg`（48px）、面は置き場所に合わせる（ツールバー上では `layer-01`）、左に 16px の虫眼鏡アイコン（`icon-secondary`）。
- 置き換え文字（placeholder）で何を探せるかを書く（「名前・IP・FQDN で検索」）。ラベルは画面には出さず、読み上げ用に付ける。
- 入力したら 0.35 秒ほど待ってから検索する。文字があるときだけ右端に消去ボタン（×）を出す。
- 列ごとの検索は、表の見出しの下の行に小さな TextInput（高さ `size-sm`）を並べる。
- 実装：`@carbon/styles` の `search`（`cds--search`・`cds--search--lg`・`cds--search-input`・`cds--search-close`、ツールバーでは `cds--toolbar-search-container-persistent`）。React なら `TableToolbarSearch`。
