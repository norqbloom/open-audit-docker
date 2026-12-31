# Pagination

表の下に付けるページ送り。表示件数・件数・ページ番号・前後ボタンを1本の帯にまとめる。

- 高さ `size-lg`（48px）、面 `layer-01`、上端に `border-subtle-01` の線。文字は `body-compact-01`。
- 左：「表示件数:」と件数の選択（10 / 25 / 50 / 100 / 500）、区切り線、「1–25 件 / 120 件」。右：ページ番号の選択と「/ 5 ページ」、前・次の 48px 角のアイコンボタン。
- 最初のページでは「前」、最後のページでは「次」を無効（アイコンを `icon-secondary`）にする。
- 選んだ表示件数はブラウザに保存し、次に開いたときも使う。
- 表を横にスクロールしても、ページ送りは動かさない（表の外に置く）。

## 実装（`@carbon/web-components`）

`<cds-pagination>` を使う。表示件数の選択肢は中に `<cds-select-item>` で書く。`class="cds--pagination"` の手書きはしない。データの読み込み（DataTables など）はそのままにし、ページ送りの見た目と操作だけをこの部品にする。

```html
<cds-pagination page-size="25" page="1" total-items="120" items-per-page-text="表示件数:"
  backward-text="前のページ" forward-text="次のページ">
  <cds-select-item value="10">10</cds-select-item>
  <cds-select-item value="25">25</cds-select-item>
  <cds-select-item value="50">50</cds-select-item>
  <cds-select-item value="100">100</cds-select-item>
  <cds-select-item value="500">500</cds-select-item>
</cds-pagination>
```

- 件数とページの文（「1–25 件 / 120 件」「/ 5 ページ」）は属性では書けず、JavaScript の関数で日本語にする。`cmdb.js` の共通の関数 `cmdb.paginationText(el)` を、部品を作ったあとに1回呼ぶ（画面ごとに書かない）。表の下のページ送りは JavaScript で作るので、表示件数の選択肢・日本語の文・2つのイベントまでをまとめた `cmdb.createPagination(sizes, onPage, onSize)` を使う。

```js
function paginationText(el) {
  el.formatStatusWithDeterminateTotal = ({ start, end, count }) => `${start}–${end} 件 / ${count} 件`;
  el.formatSupplementalText = ({ count }) => `/ ${count} ページ`;
  el.formatLabelText = ({ count }) => `ページ（全 ${count} ページ）`;
}
```

- 前後のページへの移動とページ番号の選択は `cds-pagination-changed-current`（`event.detail.page`、1 から数える）、表示件数の変更は `cds-page-sizes-select-changed`（`event.detail.pageSize`）で受け取る。
- 表のデータを読み込み直したら、`totalItems`・`page`・`pageSize`（属性なら `total-items`・`page`・`page-size`）を書き換える。書き換えではイベントは出ない。
- 中の前後のボタンは `<cds-button>`、選択欄は `<cds-select>`（2.70.0 で確認）。
- 前後のボタンのアイコンは Carbon の標準（塗りつぶしの三角）になる。

まだ移行していない画面は、移行が終わるまで従来の書き方を残す：`@carbon/styles` の `pagination`（`cds--pagination`・`cds--pagination__left/right`・`cds--select--inline`・`cds--pagination__button--backward/forward`）。React なら `Pagination`。

## 確認項目

- [ ] 「表示件数:」「1–25 件 / 120 件」「/ 5 ページ」が日本語で出る
- [ ] 前後のボタン・ページ番号の選択・表示件数の選択で、表がそのページに切り替わる
- [ ] 最初のページで「前」、最後のページで「次」が押せない
- [ ] 選んだ表示件数が、次に開いたときも使われる
- [ ] 表を横にスクロールしても、ページ送りは動かない
