# Button

操作を実行するボタン。Primary（青の塗り）・Secondary（濃いグレー）・Tertiary（青の枠線）・Ghost（文字のみ）の4種類。

- 高さは `size-lg`（48px）が標準。表のツールバーや狭い場所は `size-md`／`size-sm`。
- 文字は左寄せ、右側に 64px の余白（Carbon の決まり）。角丸なし。
- Primary は1画面に1つ。並べるときは「Tertiary ／ Primary」の順で右端に置き、間は 1px。
- アイコンだけのボタン（表の鉛筆・リンク、ページ送りの前後）は Ghost の正方形にし、何をするボタンかを読み上げ用に必ず書く。取り消せない削除は Danger（赤の塗り）。

## 実装（`@carbon/web-components`）

`<cds-button>` を使う。`class="cds--btn"` の手書きはしない。

| 用途 | 書き方 |
|---|---|
| 主な操作 | `<cds-button>編集</cds-button>` |
| 補助の操作 | `<cds-button kind="tertiary">Open-AudIT で開く</cds-button>` |
| 控えめな操作 | `<cds-button kind="ghost">キャンセル</cds-button>` |
| 削除 | `<cds-button kind="danger">削除</cds-button>` |
| 小さいボタン | `size="md"`（40px）、`size="sm"`（32px）。省略すると 48px |
| 押せない状態 | `disabled` |
| 別の画面へ移動 | `<cds-button href="/account" link-role="link" kind="ghost">アカウント設定</cds-button>`（`link-role` がないと「ボタン」と読み上げられる） |
| フォームの送信 | `<cds-button type="submit">保存</cds-button>`（下の「フォームの送信」が必要） |

### アイコン

SVG に `slot="icon"` を付けて、ボタンの中に置く。アイコンだけのボタンには、必ず `tooltip-text` を付ける（読み上げ用の名前にもなる）。ただし `href` を付けたリンクでは `tooltip-text` が効かないため、SVG に `role="img"` と `aria-label` を付ける。

```html
<cds-button>編集 <svg slot="icon" width="16" height="16" aria-hidden="true">…</svg></cds-button>

<cds-button kind="ghost" size="sm" tooltip-text="名前を編集">
  <svg slot="icon" width="16" height="16" aria-hidden="true">…</svg>
</cds-button>
```

テンプレートでは `icon()` を使う。`slot` と `label` を渡せるように、`main.py` の `icon()` を次のように広げる（`from markupsafe import escape` が必要）。

```python
def icon(name: str, cls: str = "", size: int = 16, slot: str = "", label: str = "") -> Markup:
    access = f'role="img" aria-label="{escape(label)}"' if label else 'aria-hidden="true"'
    slot_attr = f'slot="{escape(slot)}" ' if slot else ""
    svg = _icon_svg(name).replace(
        "<svg ", f'<svg focusable="false" {access} {slot_attr}width="{size}" height="{size}" fill="currentColor" '
                f'class="cmdb-icon {cls}" ', 1)
    return Markup(svg)
```

例：`<cds-button>編集 {{ icon('edit', slot='icon') }}</cds-button>`

### フォームの送信

`<cds-button type="submit">` は、押しても外側の `<form>` を送信しない（2.70.0 で確認）。`cmdb.js` に置く共通処理で送信する。コードは TextInput の「フォームの送信」にある。画面ごとには書かない。

- `name` と `value` も送れる。例：`<cds-button type="submit" name="remove" value="1" kind="ghost">パスワードを外す</cds-button>`
- フォームに送信ボタンが複数あるとき、Enter では**最初のボタン**が押された扱いになる。主な操作を先に置く。

### 見た目の調整

部品の中には `cmdb.css` のスタイルが届かない。色や大きさは `kind` と `size` で選び、独自の CSS で上書きしない。ボタンの外側の配置（並び、間隔）だけを `cmdb.css` に書く。

まだ移行していない画面（デバイス一覧・詳細など）は、移行が終わるまで従来の書き方を残す：`@carbon/styles` の `button`（`cds--btn cds--btn--primary|secondary|tertiary|ghost|danger`、大きさ `cds--btn--sm|md`、アイコンだけは `cds--btn--icon-only`、アイコンは `cds--btn__icon`）。

## 確認項目

- [ ] 移行した画面に `class="cds--btn"` が残っていない
- [ ] アイコンだけのボタンに `tooltip-text`、リンクなら SVG に `aria-label` がある
- [ ] 送信ボタンを、マウスとキーボード（Enter、Space）の両方で押して送信できる
- [ ] Primary が1画面に1つだけ
