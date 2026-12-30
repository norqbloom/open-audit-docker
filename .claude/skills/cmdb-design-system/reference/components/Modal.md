# Modal

画面の上に重ねて、今の作業を止めて確認や入力をしてもらう窓。CMDB では一括編集に使う。

- 後ろの画面は `overlay` で暗くする。窓は面 `layer-01`、角丸なし、幅は小 480px／標準 768px。
- 上：小さな見出し（`label-01` / `text-secondary`、対象の種類）、タイトル（`heading-03`）、右上に 48px の閉じるボタン。中：説明と入力欄。下：ボタンを窓の幅いっぱいに2つ並べる（左に Secondary「キャンセル」、右に Primary）。下のボタンは高さ 64px、文字は上寄せ。
- 取り消せない変更や複数のものをまとめて変える操作は、2段階にする。1回目の Primary で変更内容を警告の InlineNotification で見せ、ボタンを「確定して保存」に変える。入力を変えたら1段階目に戻す。
- 開いたらフォーカスを最初の入力欄へ、Esc で閉じる、閉じたら開いたボタンへフォーカスを戻す。窓の外へフォーカスを出さない。
- 一部が失敗したときは閉じずに、窓の中に失敗した対象と理由を出す。

## 実装（`@carbon/web-components`）

`<cds-modal>` を使う。ブラウザの `<dialog>` に `cds--modal-*` のクラス名を付けた手書きはしない。

```html
<cds-modal id="bulk-modal" size="sm" enable-dialog-element prevent-close-on-click-outside aria-label="項目を一括編集">
  <cds-modal-header>
    <cds-modal-close-button close-button-label="閉じる"></cds-modal-close-button>
    <cds-modal-label>デバイス</cds-modal-label>
    <cds-modal-heading>項目を一括編集</cds-modal-heading>
  </cds-modal-header>
  <cds-modal-body>
    <div class="cmdb-modal__body">
      <p>…説明…</p>
      <cds-select id="bulk-field" label-text="項目" data-modal-primary-focus>…</cds-select>
      …
    </div>
  </cds-modal-body>
  <cds-modal-footer>
    <cds-modal-footer-button kind="secondary" data-modal-close>キャンセル</cds-modal-footer-button>
    <cds-modal-footer-button kind="primary" id="bulk-apply">変更を保存</cds-modal-footer-button>
  </cds-modal-footer>
</cds-modal>
```

- 開閉は `modal.open = true / false`。閉じたときは `cds-modal-closed` が届く。
- `enable-dialog-element` を付ける。中でブラウザの `<dialog>` を使うので、後ろの画面は押せず、フォーカスの閉じ込めと Esc をブラウザに任せられる（Tab で最後の項目の次はブラウザのアドレスバーなどに移り、また窓に戻る。ブラウザ標準の動き）。
- `prevent-close-on-click-outside` を付け、窓の外を押しても閉じないようにする（入力を失わないため）。閉じるのは Esc・×・「キャンセル」。
- 開いたときに最初にフォーカスする欄には `data-modal-primary-focus` を付ける（付けないと Primary のボタンにフォーカスが行く）。閉じると、開いたボタンへフォーカスが戻る。
- 「キャンセル」は `data-modal-close` を付けた `cds-modal-footer-button`（部品が閉じる）。2段階の保存は、Primary の文字（「変更を保存」→「確定して保存」）を JavaScript で書き換える。
- 大きさは `size="sm"`（小）。中の欄の面は、Carbon の標準で窓の中ではグレー（`field-02`）になる。中の余白（説明と欄の間など）は、`cds-modal-body` の中に置いた `div` に `cmdb.css` で付ける。

まだ移行していない画面は、移行が終わるまで従来の書き方を残す：`@carbon/styles` の `modal`（`cds--modal-container`・`cds--modal-header`・`cds--modal-close`・`cds--modal-content`・`cds--modal-footer cds--btn-set`）をブラウザの `<dialog>`（`showModal()`）の中に置く。React なら `Modal`。

## 確認項目

- [ ] 開くと最初の欄にフォーカスが行き、Esc・×・「キャンセル」で閉じ、閉じると開いたボタンにフォーカスが戻る
- [ ] 窓の外を押しても閉じない。開いている間、後ろの画面は押せない
- [ ] Tab で窓の中の欄とボタンを順に回れる
- [ ] 2段階の保存（1回目で確認の通知、2回目で保存）と、一部が失敗したときに窓の中に理由が出ることが今までどおり

