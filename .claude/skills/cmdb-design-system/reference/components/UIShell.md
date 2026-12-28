# UIShell

画面の骨格。上のヘッダー帯、左のサイドナビ、本文エリアの3つでできている。

- ヘッダー帯：高さ `size-lg`（48px）、面 `ui-shell-header`、文字とアイコン `ui-shell-header-text`、下端 `ui-shell-header-border`。左に製品名（接頭辞「CMDB」は細字、続く名前は太字）、右にログイン中の名前と権限（`body-compact-01`）と 48px 角のアイコンボタン（アカウント設定・ログアウト）。
- サイドナビ：幅 `size-side-nav`（256px）、面は Carbon の標準（`background`）。項目は `heading-compact-01` / `text-secondary`、選択中は面 `layer-accent-01`＋左に 3px の `interactive`＋文字 `text-primary`。グループの境目は `border-subtle-01` の線。外部サイトへのリンクには「開く」アイコンを添える。
- 管理者だけの項目（アカウント管理）は、権限のない人には出さない。
- 本文エリア：面 `background`、余白は上と左右 `spacing-07`、下 `spacing-09`。
- 画面幅 1056px 未満ではサイドナビを隠し、ヘッダー左の 48px のメニューボタンで開く。

## 実装（`@carbon/web-components`）

`base.html` だけに書く。ログイン前は、メニューボタン、メニュー、右側の操作を出さない。

```html
<cds-header class="cds--g100" aria-label="CMDB">
  <cds-skip-to-content href="#main-content">本文へ移動</cds-skip-to-content>
  {% if current_user %}
  <cds-header-menu-button button-label-inactive="メニューを開く" button-label-active="メニューを閉じる"></cds-header-menu-button>
  {% endif %}
  <cds-header-name href="/devices" prefix="CMDB">Open-AudIT 連携</cds-header-name>
  {% if current_user %}
  <div class="cds--header__global">
    <span class="cmdb-header__user">{{ current_user.label }}（{{ current_user.role_label }}）</span>
    <cds-button kind="ghost" href="/account" link-role="link">{{ icon('user--avatar', size=20, slot='icon', label='アカウント設定') }}</cds-button>
    <form method="post" action="/logout" class="cmdb-header__form">
      <input type="hidden" name="csrf" value="{{ csrf_token(request) }}">
      <cds-button type="submit" kind="ghost" tooltip-text="ログアウト" tooltip-position="bottom">{{ icon('logout', size=20, slot='icon') }}</cds-button>
    </form>
  </div>
  {% endif %}
</cds-header>

{% if current_user %}
<cds-side-nav id="side-nav" aria-label="メニュー">
  <cds-side-nav-items>
    <cds-side-nav-link href="/devices"{% if request.url.path.startswith('/devices') %} active aria-current="page"{% endif %}>デバイス</cds-side-nav-link>
    {% if current_user.is_admin %}
    <cds-side-nav-divider></cds-side-nav-divider>
    <cds-side-nav-link href="/admin/users"{% if request.url.path.startswith('/admin/users') %} active aria-current="page"{% endif %}>アカウント管理</cds-side-nav-link>
    {% endif %}
    {% if oa_base_url %}
    <cds-side-nav-divider></cds-side-nav-divider>
    <cds-side-nav-link href="{{ oa_base_url }}/" target="_blank" rel="noopener">Open-AudIT を開く {{ icon('launch') }}</cds-side-nav-link>
    {% endif %}
  </cds-side-nav-items>
</cds-side-nav>
{% endif %}
```

- `<cds-side-nav>` は `<cds-header>` の**外**に置く。中に入れると、メニューまで暗い色になる。
- メニューの開閉は公式部品が行う。`cmdb.js` の開閉処理と、`cmdb.css` の `.cmdb-side-nav`、`.cmdb-menu-toggle` は削除する。本文を右へずらす指定（`.cmdb-content`）は残す。
- 右上の操作に `<cds-header-global-action>` は使わない。パネルを開くための部品で、Enter と Space でフォームを送信できない（2.70.0 で確認）。`<cds-button kind="ghost">` を使う。
- `.cds--header__global` は配置のためだけに残す。このクラスのために `carbon.scss` の `ui-shell` も残す。

### 読み込み中の表示

部品の準備ができるまで、文字だけが崩れて見えることがある。`cmdb.css` に次を足す。

```css
cds-header:not(:defined), cds-side-nav:not(:defined) { visibility: hidden; }
```

## 確認項目

- [ ] 幅 1056px 以上でメニューが常に見え、メニューボタンが出ない
- [ ] スマホ幅でメニューを開閉でき、外側を押すと閉じる
- [ ] ログアウトを、マウス、Enter、Space で実行できる
- [ ] ログイン前の画面に、メニューと右側の操作が出ない
