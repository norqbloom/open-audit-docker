# Checkbox

オン・オフを選ぶチェックボックス。表の行の選択、表示する列の選択、アカウントの「有効」に使う。

- 16px の四角。オンは `text-primary` の塗りに白いチェック、オフは 1px の `text-primary` の枠。文字は `body-compact-01`、間は `spacing-03`。
- 表の「すべて選択」は、一部だけ選ばれているとき横線（途中の状態）にする。
- 表の行のチェックボックスは文字を出さず、読み上げ用に「〇〇 を選択」と付ける。
- 押せない状態（自分自身のアカウントの「有効」など）は全体を薄くし、理由がわかる文言にする。

## 実装（`@carbon/web-components`）

`_cds.html` のマクロを呼ぶ。ラベルを隠すときは `hide_label=True` を渡す（読み上げ用の名前は残る）。オンのときだけ値が送られる。

```jinja
{% macro checkbox(name, label, checked=False, value='1', id='', attrs='', hide_label=False) -%}
<cds-checkbox id="{{ id or 'f-' ~ name }}"{% if hide_label %} hide-label{% endif %} name="{{ name }}" value="{{ value }}"{% if checked %} checked{% endif %} {{ attrs|safe }}>{{ label }}</cds-checkbox>
{%- endmacro %}
```

JavaScript で変化を受け取るときは、`change` ではなく `cds-checkbox-changed` を使う。

> **リポジトリでの補足（正本に未反映）:** 一覧の表の行のチェックボックスも `<cds-checkbox class="row-select" hide-label>〇〇 を選択</cds-checkbox>` で書いた（DataTables の描画で作る）。「すべて選択」の途中の状態は `indeterminate` プロパティで出す。部品の中の `<input>` にも同じ `id` が付くので、テストで `#select-all` を数えると2つになる（`cds-checkbox#select-all` と書く）。

まだ移行していない画面（デバイス一覧・詳細など）は、移行が終わるまで従来の書き方を残す：`@carbon/styles` の `checkbox`（`cds--checkbox-wrapper`・`cds--checkbox`・`cds--checkbox-label`・`cds--checkbox-label-text`）。表では `cds--table-column-checkbox`。
