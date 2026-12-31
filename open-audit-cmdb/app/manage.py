"""Account administration from the command line (first admin, lost passwords).

  docker compose exec open-audit-cmdb python -m app.manage create-user admin --role admin
  docker compose exec open-audit-cmdb python -m app.manage set-password admin
  docker compose exec open-audit-cmdb python -m app.manage list-users
  docker compose exec open-audit-cmdb python -m app.manage set-active someone --disable

Passwords are asked interactively (docker compose exec allocates a terminal); pipe one in with
--password-stdin for scripts.
"""

from __future__ import annotations

import argparse
import getpass
import sys

from app import auth


def _read_password(args) -> str | None:
    if getattr(args, "no_password", False):
        return None
    if args.password_stdin:
        return sys.stdin.readline().rstrip("\n")
    first = getpass.getpass("パスワード: ")
    second = getpass.getpass("パスワード（確認）: ")
    if first != second:
        sys.exit("パスワードが一致しません。")
    return first


def _find(username: str) -> auth.User:
    for user in auth.list_users():
        if user.username.lower() == username.lower():
            return user
    sys.exit(f"アカウントが見つかりません: {username}")


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(prog="python -m app.manage", description="CMDB アカウント管理")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("create-user", help="アカウントを作成する")
    p.add_argument("username")
    p.add_argument("--role", choices=sorted(auth.ROLES), default="viewer")
    p.add_argument("--email", help="Google ログインに使うメールアドレス")
    p.add_argument("--display-name", default="")
    p.add_argument("--no-password", action="store_true", help="パスワードを設定しない（Google ログインのみ）")
    p.add_argument("--password-stdin", action="store_true")

    p = sub.add_parser("set-password", help="パスワードを設定し直す（全セッションをログアウト）")
    p.add_argument("username")
    p.add_argument("--password-stdin", action="store_true")

    p = sub.add_parser("set-active", help="アカウントを有効・無効にする")
    p.add_argument("username")
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument("--enable", action="store_true")
    group.add_argument("--disable", action="store_true")

    sub.add_parser("list-users", help="アカウントの一覧")

    args = parser.parse_args(argv)
    auth.init_db()
    try:
        if args.command == "create-user":
            user = auth.create_user(args.username, args.role, args.display_name, args.email, _read_password(args))
            print(f"作成しました: {user.username}（{user.role_label}）")
        elif args.command == "set-password":
            user = _find(args.username)
            auth.set_password(user.id, _read_password(args))
            print(f"パスワードを設定しました: {user.username}")
        elif args.command == "set-active":
            user = _find(args.username)
            auth.update_user(user.id, display_name=user.display_name, email=user.email, role=user.role,
                             active=bool(args.enable), acting_user_id=0)
            print(f"{'有効' if args.enable else '無効'}にしました: {user.username}")
        elif args.command == "list-users":
            for u in auth.list_users():
                login = "+".join(x for x, on in (("password", u.has_password), ("google", u.email)) if on)
                print(f"{u.username}\t{u.role}\t{'active' if u.active else 'disabled'}\t{u.email or '-'}\t{login}\t"
                      f"last={u.last_login_at or '-'}")
    except auth.AccountError as exc:
        sys.exit(str(exc))


if __name__ == "__main__":
    main()
