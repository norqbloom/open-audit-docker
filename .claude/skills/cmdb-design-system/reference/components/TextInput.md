# TextInput

1行の文字を入れる入力欄。ログイン、アカウントの登録、項目の編集に使う。

- ラベルは上に `label-01` / `text-secondary`、間は `spacing-03`。欄は高さ `size-md`（40px）、面 `field-01`、下端だけ 1px の `border-strong-01`、角丸なし。
- 補足（入力のルール）は下に `label-01` / `text-secondary`。
- エラーは欄を 2px の `support-error` で囲み、右端に警告アイコン、下に `text-error` でエラー文を出す。補足の代わりにエラー文を出す。
- フォーカスは 2px の `focus` の枠。
- 日付・数値も同じ見た目（`type="date"`・`type="number"`）。等幅で見せたい値（IP・ホスト名）の編集でも欄の文字は `body-compact-01` のままでよい。
- 1つのフォームは幅 480px まで。項目の間は `spacing-06`。

## 実装（`@carbon/web-components`）

画面には直接書かず、`_cds.html` のマクロを呼ぶ。引数は今のマクロと同じなので、呼び出し側はほぼそのまま使える。

ただし**デバイス一覧（`devices_list.html`）は、まだ新しいマクロに替えない**。一覧の JavaScript が、チェックボックスの `change` や通知の `cds--` クラスに頼っているため。今の `_cds.html` を `_cds_legacy.html` として残し、一覧だけがそれを読み込む。一覧を移行するときに削除する。

一覧では、古いマクロを**別の名前**で読み込む：`{% import "_cds_legacy.html" as cds_legacy %}` とし、`cds_legacy.checkbox(...)` のように呼ぶ。`base.html` が新しい `_cds.html` を `cds` の名前で読み込んでいるため、一覧でも `cds` で読み込むと、`{% block %}` の中では `base.html` 側（新しいマクロ）が使われてしまう（Jinja2 3 で確認。一括編集の確認の通知が出なくなった）。

> **リポジトリでの補足（正本に未反映）:** デバイス一覧と詳細も移行したので、`_cds_legacy.html` は削除した。マクロに `size`（`md` または `sm`）と `hide_label` の引数を足した。一覧の列ごとの検索は `size='sm', hide_label=True`、詳細の項目編集は `hide_label=True` で呼ぶ。入力の誤りは部品の `invalid` と `invalid-text`（JavaScript では `invalid`・`invalidText`）で欄の下に出す。

新しいマクロに集約しておけば、次期 v3 でフォーム部品の仕組みが変わるときも、直すのはここだけで済む。

```jinja
{% macro text_input(name, label, value='', type='text', helper='', id='', attrs='') -%}
<cds-text-input id="{{ id or 'f-' ~ name }}" name="{{ name }}" type="{{ type }}" value="{{ value }}"
  label="{{ label }}" helper-text="{{ helper }}" invalid-text="{{ label }}を入力してください。" size="md" {{ attrs|safe }}></cds-text-input>
{%- endmacro %}
```

### フォームの送信

`cds-button` を押しても、`cds-text-input` で Enter を押しても、そのままではフォームは送信されない（2.70.0 で確認）。`cmdb.js` に次の処理を1か所だけ置く。日本語変換を確定する Enter では送信しない。

```js
// ---- Forms: cds-button / cds-text-input do not submit the surrounding <form> by themselves ----
function submitForm(form, button) {
  if (!form.noValidate) {
    const fields = [...form.querySelectorAll("cds-text-input")];
    const invalid = fields.filter((field) => !field.disabled && !field.checkValidity());
    if (invalid.length) {
      invalid[0].focus();
      return;
    }
  }
  // A native button carries the name/value of the pressed button and fires the submit event.
  const submitter = document.createElement("button");
  submitter.type = "submit";
  submitter.hidden = true;
  if (button.getAttribute("name")) {
    submitter.name = button.getAttribute("name");
    submitter.value = button.getAttribute("value") || "";
  }
  form.append(submitter);
  form.requestSubmit(submitter);
  submitter.remove();
}

document.addEventListener("click", (e) => {
  const button = e.target.closest('cds-button[type="submit"]');
  if (!button || button.disabled || e.defaultPrevented) return;
  const form = button.closest("form");
  if (form) submitForm(form, button);
});

document.addEventListener("keydown", (e) => {
  // isComposing: Enter that only confirms Japanese input must not submit.
  if (e.key !== "Enter" || e.isComposing || e.defaultPrevented) return;
  if (e.composedPath()[0].tagName !== "INPUT") return;
  const field = e.target.closest("cds-text-input");
  const form = field && field.closest("form");
  const button = form && form.querySelector('cds-button[type="submit"]');
  if (button && !button.disabled) submitForm(form, button);
});
```

### 入力チェック

- `required` は、上の処理が送信前に確かめる。空なら `invalid-text` を表示し、その欄へ移動する。`<form novalidate>` を付けたフォーム（ログイン）では確かめない。
- `minlength` とメールアドレスの形式は、ブラウザ側では確かめられない。**サーバー側のチェックを正とし**、結果は InlineNotification で出す。`helper` に条件（「10 文字以上」など）を書く。
- `required-validity-message` は画面に表示されないので使わない。文言は `invalid-text` に書く。
- 値を JavaScript で読むときは、`document.querySelector("#f-username").value` のように部品から読む。中の `<input>` を探さない（例外は下の「大文字の自動変換・スペルチェック」だけ）。

### 大文字の自動変換・スペルチェック

`cds-text-input` は `autocapitalize` と `spellcheck` を中の `<input>` に渡さない（2.70.0 で確認。`autocomplete` と `autofocus` は渡す）。そのままでは、スマホでユーザー名の先頭が大文字になる。ユーザー名やメールアドレスの欄では、`attrs` に `autocapitalize="none" spellcheck="false"` を書き、`cmdb.js` に次の処理を1か所だけ置いて中の `<input>` に写す。画面ごとには書かない。

```js
// cds-text-input does not pass autocapitalize / spellcheck to its inner <input> (2.70.0).
customElements.whenDefined("cds-text-input").then(() => {
  document.querySelectorAll("cds-text-input[autocapitalize], cds-text-input[spellcheck]").forEach(async (field) => {
    await field.updateComplete;
    const input = field.shadowRoot && field.shadowRoot.querySelector("input");
    if (!input) return;
    ["autocapitalize", "spellcheck"].forEach((name) => {
      if (field.hasAttribute(name)) input.setAttribute(name, field.getAttribute(name));
    });
  });
});
```

### パスワード

表示を切り替えるボタンを付けるときは、`attrs` に次を足す。

```text
show-password-visibility-toggle showpasswordlabel="パスワードを表示" hidepasswordlabel="パスワードを隠す"
```

まだ移行していない画面（デバイス一覧・詳細など）は、移行が終わるまで従来の書き方を残す：`@carbon/styles` の `text-input`（`cds--text-input-wrapper`・`cds--label`・`cds--text-input`・`cds--form__helper-text`、エラーは `cds--text-input--invalid`・`cds--form-requirement`）。

## 確認項目

- [ ] マウス、Enter、Space のどれでも送信できる
- [ ] 日本語変換を確定する Enter で送信されない
- [ ] CSRF の値、選択欄、チェックボックス、押したボタンの `name` がサーバーに届く
- [ ] 必須の欄が空のとき、文言が出てその欄へ移動する
- [ ] 実際のブラウザで、保存したパスワードの自動入力が効く（利用者が使うブラウザとパスワード管理ソフトで確かめる）
- [ ] スマホで、ユーザー名の先頭が勝手に大文字にならない
