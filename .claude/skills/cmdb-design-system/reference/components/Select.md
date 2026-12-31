# Select

決まった選択肢から1つを選ぶドロップダウン。権限、環境・状態の編集、一覧の絞り込みに使う。

- 見た目は TextInput と同じ（ラベル `label-01`、欄は `size-md`・`field-01`・下端 `border-strong-01`）。右端に 16px の下向き矢印。
- 絞り込みでは先頭に「すべて」を置き、選んだらすぐ反映する（決定ボタンを置かない）。
- 値をなくせる項目は先頭に「(なし)」を置く。今の値が選択肢にないときは「…（選択肢にない値）」として残し、勝手に変えない。
- ページ送りの中の件数・ページ番号は、ラベルを左に並べるインライン型（枠の線なし、面なし）。

## 実装（`@carbon/web-components`）

`_cds.html` のマクロを呼ぶ。`required` は送信前に確かめられないため、先頭に空の項目を置く場合はサーバー側で確かめる。送信の処理は TextInput の「フォームの送信」にある。

```jinja
{% macro select(name, label, options, selected='', helper='', id='', inline=False, attrs='', empty_label='') -%}
<cds-select id="{{ id or 'f-' ~ name }}"{% if inline %} inline{% endif %} name="{{ name }}" label-text="{{ label }}" helper-text="{{ helper }}" value="{{ selected }}" {{ attrs|safe }}>
  {% if empty_label %}<cds-select-item value="">{{ empty_label }}</cds-select-item>{% endif %}
  {% for value, text in options %}
  <cds-select-item value="{{ value }}"{% if value|string == selected|string %} selected{% endif %}>{{ text }}</cds-select-item>
  {% endfor %}
</cds-select>
{%- endmacro %}
```

> **リポジトリでの補足（正本に未反映）:**
> - `cds-select` は、値が空の項目（`empty_label` の「すべて」、カスタムフィールドの「(なし)」）を選ばれた状態で表示できない（2.70.0 で確認）。値が空だと、`placeholder` を付けていないのに存在しないプレースホルダーの項目を選ぼうとして、欄が空白に見える。`open-audit-cmdb/carbon/web-components.js` で `CDSSelect.prototype.updated` を包み、値が空なら空の項目を選ぶように直している（同梱の JS に入る）。
> - JavaScript で `cds-select` を作るときは、`el.setAttribute("id", …)` で `id` を付ける。`cds-select` には中の `<select>` 用の `id` プロパティがあり、`el.id = …` では属性にならない。
> - 変化は `change` ではなく `cds-select-selected` で受け取る。`optgroup` は `<cds-select-item-group label="…">` で書く。

まだ移行していない画面は、移行が終わるまで従来の書き方を残す：`@carbon/styles` の `select`（`cds--select`・`cds--select-input__wrapper`・`cds--select-input`・`cds--select__arrow`、インライン型は `cds--select--inline`）。
