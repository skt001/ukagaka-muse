#!/usr/bin/env python3
"""sstp_send.py - ゴーストへ短い発話を SSTP で送る。

導入時のテストと、日々の通知の送信を兼ねます。
形式の正は docs/direction.md です。本文は送る前にエスケープします。
バックスラッシュを二重にし、パーセントにエスケープを付けます。

使い方:
  python3 sstp_send.py --host <PCのアドレス> --test
  python3 sstp_send.py --host <PCのアドレス> --text "作業が終わりました"
  python3 sstp_send.py --dry-run --text "確認だけ"
  python3 sstp_send.py --host <PCのアドレス> --proxy http://127.0.0.1:8080 --test

Muse の実行環境から直接の TCP 接続ができない場合は、実行環境の
HTTP プロキシを経由する CONNECT トンネルで送ります。プロキシは
--proxy で明示できます。省略した場合は HTTPS_PROXY などの環境変数
から自動で選びます。直接つなぎたい場合は --no-proxy を付けます。
プロキシ側にアドレスごとの承認が必要な環境では、この PC の
アドレスとポートへの接続を承認してもらってから送ってください。

応答コードで結果を表示します。
  2xx            成功です
  停止するもの   応答なし、404、408、420、512、5xx。送り続けても届きません
  その回だけ     400、409、413。相手は生きています。次の通知は通常どおり送れます
終了コードは、成功が 0、停止するものが 3、その回だけのものが 4、その他が 1 です。
413 のときは、docs/direction.md の「413 のとき」に従い、
小さい方にエラーをそのまま出し、大きい方に要約を出す形で送り直してください。
"""

import argparse
import base64
import os
import re
import socket
import ssl
import sys
import urllib.parse

STOP_CODES = {404, 408, 420, 512}
SKIP_ONCE_CODES = {400, 409, 413}
TEST_TEXT = "接続テストです。バルーンと立ち絵の切り替わりを確認してください。"


def escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace("%", "\\%")


def build_script(text: str, body_surface: int = 5, sys_surface: int = 11) -> str:
    prefix = (
        "\\![set,balloontimeout,0]"
        f"\\0\\b[0]\\s[{body_surface}]"
        f"\\1\\b[0]\\s[{sys_surface}]\\0"
    )
    return prefix + escape(text) + "\\1\\s[10]\\e"


def build_request(host: str, script: str) -> bytes:
    lines = [
        "SEND SSTP/1.1",
        "Sender: ukagaka-muse sstp_send",
        "Charset: UTF-8",
        f"Host: {host}",
        "Option: notranslate",
        f"Script: {script}",
        "",
        "",
    ]
    return "\r\n".join(lines).encode("utf-8")


def classify(code):
    if code is None:
        return ("stop", "応答がありません。停止してください。相手が受け取れない状態です")
    if 200 <= code < 300:
        return ("ok", "届きました")
    if code in STOP_CODES or code >= 500:
        return ("stop", "停止してください。送り続けても届きません")
    if code in SKIP_ONCE_CODES:
        return ("skip", "この回は諦めてください。次の通知は通常どおり送れます")
    return ("other", "結果が分類できません。docs/test-and-troubleshoot.md の切り分け順を確認してください")


PROXY_ENV_NAMES = (
    "HTTPS_PROXY",
    "https_proxy",
    "ALL_PROXY",
    "all_proxy",
    "HTTP_PROXY",
    "http_proxy",
)


class ProxyConnectError(OSError):
    pass


def _host_matches_no_proxy(host: str, no_proxy: str) -> bool:
    host = host.lower()
    for entry in no_proxy.split(","):
        entry = entry.strip().lower()
        if not entry:
            continue
        if entry == "*":
            return True
        if ":" in entry:
            entry = entry.rsplit(":", 1)[0]
        entry = entry.lstrip(".")
        if host == entry or host.endswith("." + entry):
            return True
    return False


def resolve_proxy(host: str, explicit_proxy, no_proxy_flag: bool):
    if no_proxy_flag:
        return None
    if explicit_proxy:
        return explicit_proxy
    no_proxy = os.environ.get("NO_PROXY") or os.environ.get("no_proxy") or ""
    if no_proxy and _host_matches_no_proxy(host, no_proxy):
        return None
    for name in PROXY_ENV_NAMES:
        value = os.environ.get(name, "").strip()
        if not value:
            continue
        scheme = urllib.parse.urlparse(value).scheme.lower()
        if scheme in ("http", "https"):
            return _tailscale_proxy(value, host)
    return None


def _tailscale_proxy(proxy_url: str, host: str) -> str:
    # Muse の実行環境では、環境変数のプロキシのポートを 3130 に
    # 変えたものが Tailscale 用の経路になる。送り先が tailnet の
    # アドレス（100.64.0.0/10）のときだけ、その形に直す。
    parts = host.split(".")
    if len(parts) != 4 or not all(part.isdigit() for part in parts):
        return proxy_url
    if int(parts[0]) != 100 or not 64 <= int(parts[1]) <= 127:
        return proxy_url
    parsed = urllib.parse.urlparse(proxy_url)
    if not parsed.hostname:
        return proxy_url
    auth = ""
    if parsed.username:
        auth = urllib.parse.quote(parsed.username, safe="")
        if parsed.password:
            auth += ":" + urllib.parse.quote(parsed.password, safe="")
        auth += "@"
    return f"{parsed.scheme}://{auth}{parsed.hostname}:3130"


def _proxy_display(proxy_url: str) -> str:
    parsed = urllib.parse.urlparse(proxy_url)
    host = parsed.hostname or ""
    port = parsed.port or (443 if parsed.scheme == "https" else 80)
    return f"{host}:{port}"


def open_route(host: str, port: int, proxy_url, timeout: float):
    if not proxy_url:
        return socket.create_connection((host, port), timeout=timeout), b""
    parsed = urllib.parse.urlparse(proxy_url)
    if parsed.scheme not in ("http", "https"):
        raise ProxyConnectError(
            f"プロキシの形式に未対応です。HTTP プロキシの URL を指定してください: {proxy_url}"
        )
    proxy_host = parsed.hostname
    if not proxy_host:
        raise ProxyConnectError(f"プロキシのアドレスを読み取れません: {proxy_url}")
    proxy_port = parsed.port or (443 if parsed.scheme == "https" else 80)
    sock = socket.create_connection((proxy_host, proxy_port), timeout=timeout)
    try:
        if parsed.scheme == "https":
            sock = ssl.create_default_context().wrap_socket(
                sock, server_hostname=proxy_host
            )
        sock.settimeout(timeout)
        target = f"{host}:{port}"
        lines = [f"CONNECT {target} HTTP/1.1", f"Host: {target}"]
        if parsed.username:
            user = urllib.parse.unquote(parsed.username)
            password = urllib.parse.unquote(parsed.password or "")
            token = base64.b64encode(f"{user}:{password}".encode("utf-8")).decode()
            lines.append(f"Proxy-Authorization: Basic {token}")
        lines += ["", ""]
        sock.sendall("\r\n".join(lines).encode("utf-8"))
        buffer = b""
        while b"\r\n\r\n" not in buffer and b"\n\n" not in buffer:
            chunk = sock.recv(4096)
            if not chunk:
                break
            buffer += chunk
            if len(buffer) > 65536:
                break
        if b"\r\n\r\n" in buffer:
            head, leftover = buffer.split(b"\r\n\r\n", 1)
        elif b"\n\n" in buffer:
            head, leftover = buffer.split(b"\n\n", 1)
        else:
            head, leftover = buffer, b""
        first = head.decode("utf-8", errors="replace").splitlines()
        status_line = first[0] if first else ""
        m = re.search(r"(\d{3})", status_line)
        code = int(m.group(1)) if m else None
        if code != 200:
            raise ProxyConnectError(
                f"プロキシ経由の接続が拒否されました。応答は {status_line or 'なし'} です。"
                "このアドレスへの接続承認が要る環境では、承認を得てから送ってください"
            )
        return sock, leftover
    except BaseException:
        sock.close()
        raise


def main() -> int:
    ap = argparse.ArgumentParser(description="ゴーストへSSTPで発話を送る")
    ap.add_argument("--host", default="127.0.0.1", help="送り先のPCのアドレス。既定は 127.0.0.1")
    ap.add_argument("--port", type=int, default=9801, help="既定は 9801")
    ap.add_argument("--text", default="", help="本文。--test のときは固定のテスト文になります")
    ap.add_argument("--test", action="store_true", help="短いテスト発話を送ります")
    ap.add_argument("--body-surface", type=int, default=5, help="大きい側のサーフェス。既定は 5（微笑み）")
    ap.add_argument("--sys-surface", type=int, default=11, help="小さい側のサーフェス。既定は 11（ランプ点灯）")
    ap.add_argument("--timeout", type=float, default=10.0, help="応答を待つ秒数。既定は 10")
    ap.add_argument("--proxy", default="", help="HTTP プロキシの URL。省略時は環境変数から自動で選びます")
    ap.add_argument("--no-proxy", action="store_true", help="プロキシを経由せず、直接つなぎます")
    ap.add_argument("--dry-run", action="store_true", help="送らずに、組み立てたスクリプトだけを表示します")
    args = ap.parse_args()

    text = TEST_TEXT if args.test else args.text
    if not text:
        print("--text か --test を指定してください", file=sys.stderr)
        return 1
    script = build_script(text, args.body_surface, args.sys_surface)

    proxy_url = resolve_proxy(args.host, args.proxy or None, args.no_proxy)
    route = (
        f"プロキシ経由（{_proxy_display(proxy_url)}、CONNECT で {args.host}:{args.port} へ）"
        if proxy_url
        else "直接接続"
    )

    if args.dry_run:
        print("組み立てたスクリプト:")
        print(script)
        print(f"\n経路: {route}")
        print("送信はしていません。--dry-run を外すと送ります")
        return 0

    request = build_request(args.host, script)
    print(f"送信先: {args.host}:{args.port}")
    print(f"経路: {route}")
    try:
        sock, leftover = open_route(args.host, args.port, proxy_url, args.timeout)
        with sock:
            sock.sendall(request)
            data = leftover + sock.recv(4096)
    except OSError as e:
        kind, msg = classify(None)
        print(f"応答コード: なし（{e}）")
        print(f"判定: {kind} - {msg}")
        return 3

    first = data.decode("utf-8", errors="replace").splitlines()[0] if data else ""
    m = re.search(r"(\d{3})", first)
    code = int(m.group(1)) if m else None
    kind, msg = classify(code)
    print(f"応答: {first}")
    print(f"判定: {kind} - {msg}")
    if code == 413:
        print("413 の直し方は docs/direction.md の「413 のとき」にあります")
    return {"ok": 0, "stop": 3, "skip": 4, "other": 1}[kind]


if __name__ == "__main__":
    sys.exit(main())
