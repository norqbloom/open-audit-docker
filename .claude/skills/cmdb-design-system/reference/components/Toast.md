# Toast

操作の結果を、画面の右下に短い間だけ出す通知。保存した・失敗したを知らせる。

- 幅 360px 前後、右下から `spacing-05` 離して置く。左に 3px の線と 20px のアイコン、要点を太字で1行、右に閉じるボタン。影は付けてよい（重なる部品なので）。
- 種類：成功（面 `notification-success-bg`、線とアイコン `support-success`）、警告（`notification-warning-bg`・`support-warning`）、エラー（`notification-error-bg`・`support-error`）。
- 成功は 4 秒、エラーは 8 秒で消える。読み上げは成功が `status`、エラーが `alert`。
- その場で直す必要があるエラー（入力の誤り）は Toast だけにせず、入力欄の下にも出す。

## 実装（`@carbon/web-components`）

`_toast.html` は `<div id="cmdb-toast-region" class="cmdb-toast-region"></div>` だけにする。`cmdb.js` の `toast()` を次に置き換える。呼び出し方は今と同じ。自作のアイコンとタイマーは削除する。

```js
function toast(message, kind) {
  const region = document.getElementById("cmdb-toast-region");
  const type = kind === "error" ? "error" : kind === "warning" ? "warning-alt" : "success";
  const el = document.createElement("cds-toast-notification");
  el.setAttribute("kind", type);
  el.setAttribute("low-contrast", "");
  el.setAttribute("role", type === "error" ? "alert" : "status");
  el.setAttribute("aria-label", "通知を閉じる");
  el.setAttribute("timeout", type === "error" ? "8000" : "4000");
  const title = document.createElement("span");
  title.slot = "title";
  title.textContent = message;
  el.append(title);
  el.addEventListener("cds-notification-closed", () => el.remove());
  region.replaceChildren(el);
}
```

表示する文は `textContent` で入れる。`innerHTML` は使わない。

## 確認項目

- [ ] 成功と警告は4秒、エラーは8秒で消える。閉じるボタンでも消える
- [ ] 続けて保存しても重ならない
