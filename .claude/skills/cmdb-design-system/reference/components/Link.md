# Link

ほかの画面へ移動するための文字のリンク。デバイス名から詳細へ、ユーザー名から変更画面へ、「変更履歴をすべて見る」など。

- 文字は `link-primary`、ホバーで `link-primary-hover` と下線。フォーカスは 2px の `focus` の枠。
- 文の中や表のセルで、移動先がわかる文字にする（「こちら」にしない）。
- 操作を実行するもの（保存、削除、開閉）はリンクにせず Button にする。ボタンの見た目で画面を移動するときは Button の `href`。
- パンくずの中のリンクは Breadcrumb の部品が作るので、ここでは書かない。
- 外部サイト（Open-AudIT など）へ移動するリンクは、新しいタブで開き、「開く」アイコンを添える。

## 実装（`@carbon/web-components`）

`<cds-link href="…">` を使う。`class="cds--link"` の手書きはしない。

```html
<cds-link href="/devices/10">win2012-db01</cds-link>
<cds-link href="/admin/users/3" class="cmdb-mono">tanaka</cds-link>
```

- 表のセルを JavaScript（DataTables の描画）で作るときも同じ。文字と URL は必ず `escapeHtml`・`encodeURIComponent` してから入れる。
- 等幅で見せたいとき（ユーザー名など）は `class="cmdb-mono"` を付ける。書体は部品の中に引き継がれる。
- 外部サイトは `target="_blank" rel="noopener"` を付ける。
- 部品の中には `cmdb.css` のスタイルが届かない。色や下線は変えない。

まだ移行していない画面は、移行が終わるまで従来の書き方を残す：`@carbon/styles` の `link`（`<a class="cds--link">`）。React なら `Link`。

## 確認項目

- [ ] 色・ホバーの下線・フォーカスの枠が、`@carbon/styles` の書き方と同じに見える
- [ ] Tab でリンクに移動でき、Enter で移動する
- [ ] 表のセルの中でも、行の高さや文字の位置が変わらない
- [ ] 名前に `<` や `&` が入っていても、そのまま文字として出る
