# Search

文字を入れて表を絞り込む検索欄。表のツールバーの左端に、ツールバーと同じ高さで置く。

- 高さ `size-lg`（48px）、面は置き場所に合わせる（ツールバー上では `layer-01`）、左に 16px の虫眼鏡アイコン（`icon-secondary`）。
- 置き換え文字（placeholder）で何を探せるかを書く（「名前・IP・FQDN で検索」）。ラベルは画面には出さず、読み上げ用に付ける。
- 入力したら 0.35 秒ほど待ってから検索する。文字があるときだけ右端に消去ボタン（×）を出す。
- 列ごとの検索は、表の見出しの下の行に小さな TextInput（高さ `size-sm`）を並べる。

## 実装（`@carbon/web-components`）

`<cds-search>` を使う。`class="cds--search"` の手書きはしない。

```html
<cds-search id="table-search" size="lg" label-text="名前・IP・FQDN で検索" placeholder="名前・IP・FQDN で検索"
  close-button-label-text="検索を消去" value="{{ q }}" autocomplete="off"></cds-search>
```

- 入力も消去（×）も `cds-search-input`（`event.detail.value`）で届く。0.35 秒待ってから検索する処理は画面の JavaScript に書く。
- 値を読むときは `search.value`。ラベルは画面に出ない（読み上げ用）。
- 見た目は Carbon の標準の検索欄で、下端に 1px の線が付く（`@carbon/styles` のツールバー用の書き方には線がない）。表のツールバーに置くと、検索欄の下だけに線が見える。
- 長い表（11 行以上）の検索欄も同じ書き方で、JavaScript で作る。

まだ移行していない画面は、移行が終わるまで従来の書き方を残す：`@carbon/styles` の `search`（`cds--search`・`cds--search--lg`・`cds--search-input`・`cds--search-close`、ツールバーでは `cds--toolbar-search-container-persistent`）。React なら `TableToolbarSearch`。

## 確認項目

- [ ] 入力して 0.35 秒ほどで表が絞り込まれる。日本語変換の途中では絞り込みが走っても表示が崩れない
- [ ] 文字があるときだけ × が出て、× で消すと元の表に戻る
- [ ] Tab で入れ、読み上げで「名前・IP・FQDN で検索」と出る
- [ ] URL の `?q=` で開いたとき、その文字が入った状態で表示される
