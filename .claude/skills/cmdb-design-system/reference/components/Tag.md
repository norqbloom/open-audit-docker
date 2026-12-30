# Tag

短い分類やラベルを示す丸い札。高さ24px、文字は `label-01`、角は `radius-tag`。

- 環境「本番」＝青、それ以外の環境（本番前・テスト・開発など）と機器のクラス＝グレー。
- 状態をタグで出すのは詳細画面の見出しだけ（緑＝稼働中）。表の中では StatusIndicator を使う。
- アカウントの権限は、管理者＝青、編集者・閲覧者＝グレー。
- 一覧で絞り込み中の条件は、閉じるボタン（×）付きのグレーのタグで出す。× を押すとその条件を外す。

## 実装（`@carbon/web-components`）

### 色付きのタグ

`<cds-tag type="…">` を使う。`class="cds--tag"` の手書きはしない。テンプレートでは `cds_tag(color, text)`・`status_tag(status)`・`environment_tag(env)`（`app/ui.py`）、JavaScript では `cmdb.environmentTag(value)`（`cmdb.js`）が作るので、画面には直接書かない。

```html
<cds-tag type="blue">本番</cds-tag>
<cds-tag type="gray">virtual server</cds-tag>
<cds-tag type="green">稼働中</cds-tag>
<cds-tag type="red">削除済み</cds-tag>
```

- 大きさは省略（標準の 24px）。文字は要素の中に書く（`title` 属性は使わない）。
- `app/ui.py` の `tag()` は文字を `escape` して入れる。JavaScript で作るときは `textContent` で入れ、`innerHTML` に値をそのまま入れない。

### 閉じるボタン付きのタグ（絞り込み中の条件）

`<cds-dismissible-tag>` を使う。文字は `text` 属性、× の読み上げ名とツールチップは `dismiss-tooltip-label` に書く。

```html
<cds-dismissible-tag type="gray" class="remove-filter" data-key="{{ f.key }}"
  text="{{ f.label }}: {{ f.value }}" dismiss-tooltip-label="{{ f.label }} の絞り込みを外す"></cds-dismissible-tag>
```

- × を押す（マウス、Tab で移動して Enter か Space）と `cds-dismissible-tag-closed` が届き、タグは消える。条件を外す処理（URL から外して読み込み直す）は、このイベントで行う。
- この部品はツールチップの部品も使うため、同梱の JS が大きくなる（圧縮後で約 15KB）。

まだ移行していない画面は、移行が終わるまで従来の書き方を残す：`@carbon/styles` の `tag`（`cds--tag cds--tag--blue|gray|green|red` の中に `cds--tag__label`）、絞り込み中の条件は `cds--tag--filter`。React なら `Tag`（`type="blue" | "gray" | "green" | "red"`）・`DismissibleTag`。

## 確認項目

- [ ] 色（青・グレー・緑・赤）と高さが、`@carbon/styles` の書き方と同じに見える
- [ ] × をマウス、Enter、Space のどれでも押せ、その条件だけが外れる
- [ ] × に Tab で移動でき、読み上げで「〇〇 の絞り込みを外す」と出る
- [ ] 値に `<` や `&` が入っていても、そのまま文字として出る
