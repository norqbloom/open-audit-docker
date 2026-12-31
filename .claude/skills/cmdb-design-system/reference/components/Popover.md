# Popover

ボタンの近くに開く小さな面。表の「表の設定」（表示する列の選択）に使う。

- 開くボタンは Ghost のボタン（文字＋アイコン）。面は `layer-01`、角丸なし、影を付ける。開いたボタンの右端にそろえて下に開く。
- 中身は小さな見出し（`label-01`）、Checkbox の並び、最後に「標準に戻す」の Ghost ボタン（`size-sm`）。高さは画面の 60% までで、超えたら中だけスクロール。
- 変更はすぐ反映し、ブラウザに保存する（決定ボタンを置かない）。
- 面の外を押す、または Esc で閉じる。Esc のときは開いたボタンへフォーカスを戻す。

## 実装（`@carbon/web-components`）

`<cds-popover>` の中に、開くボタンと `<cds-popover-content>` を置く。`class="cds--popover-container"` の手書きはしない。

```html
<cds-popover id="columns-popover" align="bottom-right" drop-shadow>
  <cds-button kind="ghost" data-popover-toggle aria-expanded="false" aria-controls="columns-menu">表の設定 {{ icon('settings--adjust', slot='icon') }}</cds-button>
  <cds-popover-content id="columns-menu" role="dialog" aria-label="表示する列">
    <div class="cmdb-popover__body">…</div>
  </cds-popover-content>
</cds-popover>
```

- 開閉は `open` 属性。ボタンを押したら `popover.open = !popover.open` とし、ボタンの `aria-expanded` も合わせる（`cmdb.js` の共通処理が、`data-popover-toggle` を付けたボタンで行う）。
- `align="bottom-right"` では、面の右端はボタンの右端より少し内側（約 40px）にそろう（部品の標準。`autoalign` を付けると位置がずれるので付けない）。
- 面の外を押したとき・Esc のときは、部品が自分で閉じて `cds-popover-closed` を出す。このイベントで `aria-expanded="false"` に戻し、Esc のときは開いたボタンへフォーカスを戻す。
- 吹き出しの小さな三角（caret）は付けない。属性では消せないので、`cmdb.js` で `popover.caret = false` を代入する。
- 中身の余白・高さの上限（画面の 60%、超えたら中だけスクロール）は、中に置いた `div` に `cmdb.css` で付ける（部品の中の見た目は変えない）。

まだ移行していない画面は、移行が終わるまで従来の書き方を残す：`@carbon/styles` の `popover`（`cds--popover-container cds--popover--bottom-end cds--popover--drop-shadow`、開いた状態は `cds--popover--open`、中身は `cds--popover-content`）。React なら `Popover`。

## 確認項目

- [ ] ボタンで開閉でき、ボタンの右端にそろえて下に開く
- [ ] 面の外を押す・Esc で閉じ、Esc のときは開いたボタンにフォーカスが戻る
- [ ] 中のチェックボックスの変更がすぐ表に反映される
- [ ] 列が多くても画面からはみ出さず、中だけスクロールする
