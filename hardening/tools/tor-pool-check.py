#!/usr/bin/env python3
"""torswarm havuzunu doğrular: port yayını yok, her Tor örneği gerçekten Tor'dan çıkıyor.

Yalnızca Python standart kütüphanesi ve docker CLI gerekir. Kontroller havuz konteynerinin içinden
`docker exec ... curl` ile yapılır; ana makinede hiçbir port açılması gerekmez.

Çıkış kodları:
  0  her şey geçti
  1  güvenlik hatası (yayınlanmış port, privileged, Tor dışı çıkış). Yeniden denemek düzeltmez.
  3  geçici hata (Tor henüz hazır değil, kötü çıkış düğümü, ağ yok). Biraz sonra yeniden dene.

Örnek:
  python tor-pool-check.py --container torswarm_standalone
  python tor-pool-check.py --container kovan-pc-torswarm-1 --socks-ports 9000-9004
"""

from __future__ import annotations

import argparse
import ipaddress
import json
import secrets
import subprocess
import sys
import urllib.request

CHECK_URL = "https://check.torproject.org/api/ip"
EXIT_OK, EXIT_SECURITY, EXIT_TRANSIENT = 0, 1, 3


class Transient(RuntimeError):
    pass


class Violation(RuntimeError):
    pass


def docker(*args: str, timeout: int = 60) -> str:
    try:
        proc = subprocess.run(["docker", *args], capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=timeout, check=False)
    except subprocess.TimeoutExpired:
        raise Transient("docker komutu zaman aşımına uğradı") from None
    if proc.returncode != 0:
        raise Transient(f"docker {args[0]} çıkış kodu {proc.returncode}")
    return proc.stdout.strip()


def home_ip() -> ipaddress.IPv4Address | ipaddress.IPv6Address:
    """The host's own public IP, fetched without any proxy, to prove Tor exits differ from it."""
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(CHECK_URL, timeout=20) as response:
            info = json.load(response)
    except (OSError, ValueError) as error:
        raise Transient(f"ev IP'si alınamadı: {type(error).__name__}") from None
    if info.get("IsTor") is not False:
        raise Violation("ana makinenin kendi bağlantısı Tor görünüyor; karşılaştırma yapılamaz")
    return ipaddress.ip_address(info["IP"])


def check_container(container: str) -> str:
    fields = "{{json .State.Running}}|{{json .HostConfig.PortBindings}}|{{json .HostConfig.PublishAllPorts}}|" \
             "{{json .HostConfig.Privileged}}"
    running, bindings, publish_all, privileged = map(json.loads, docker("inspect", "--format", fields,
                                                                        container).split("|"))
    if not running:
        raise Transient("havuz konteyneri çalışmıyor")
    if bindings or publish_all:
        raise Violation(f"port yayınlanmış: {sorted(bindings or {})}")
    if privileged:
        raise Violation("konteyner privileged çalışıyor")
    return "çalışıyor; yayınlanmış port yok, privileged değil"


def via_tor(container: str, proxy: str, home: ipaddress.IPv4Address | ipaddress.IPv6Address) -> str:
    # Fresh SOCKS credentials -> a fresh circuit (IsolateSOCKSAuth). A single bad exit relay fails
    # the TLS handshake (curl exit 35), and curl's own --retry does not cover that.
    last = "bilinmiyor"
    for attempt in range(3):
        target = proxy.replace("://", f"://kit-{secrets.token_hex(4)}-{attempt}:x@", 1) \
            if proxy.startswith("socks5h://") else proxy
        try:
            payload = json.loads(docker("exec", container, "curl", "-fsS", "--max-time", "30", "--noproxy", "",
                                        "--proxy", target, CHECK_URL, timeout=45))
        except (Transient, ValueError) as error:
            last = str(error)
            continue
        address = ipaddress.ip_address(payload["IP"])
        if payload.get("IsTor") is not True or address == home or not address.is_global:
            raise Violation("çıkış Tor değil veya ev IP'si ile aynı")
        return f"Tor doğrulandı ({attempt + 1}. deneme)"
    raise Transient(f"3 farklı devrede de başarısız: {last}")


def parse_ports(value: str) -> list[int]:
    start, _, end = value.partition("-")
    return list(range(int(start), int(end or start) + 1))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--container", default="torswarm_standalone")
    parser.add_argument("--http-port", type=int, default=16379, help="HAProxy/privoxy HTTP proxy portu")
    parser.add_argument("--socks-ports", default="9000-9004", help="Tor örneklerinin SOCKS portları")
    args = parser.parse_args()

    checks = [("Konteyner", lambda: check_container(args.container))]
    home = None
    worst = EXIT_OK
    for label, call in checks:
        try:
            print(f"PASS {label} — {call()}")
        except Violation as error:
            print(f"FAIL {label} — güvenlik: {error}")
            return EXIT_SECURITY
        except Transient as error:
            print(f"FAIL {label} — {error}")
            return EXIT_TRANSIENT
    try:
        home = home_ip()
    except Violation as error:
        print(f"FAIL Ev IP'si — güvenlik: {error}")
        return EXIT_SECURITY
    except Transient as error:
        print(f"FAIL Ev IP'si — {error}")
        return EXIT_TRANSIENT

    probes = [("HTTP proxy (HAProxy)", f"http://127.0.0.1:{args.http_port}")]
    probes += [(f"Tor örneği :{port}", f"socks5h://127.0.0.1:{port}") for port in parse_ports(args.socks_ports)]
    for label, proxy in probes:
        try:
            print(f"PASS {label} — {via_tor(args.container, proxy, home)}")
        except Violation as error:
            print(f"FAIL {label} — güvenlik: {error}")
            return EXIT_SECURITY
        except Transient as error:
            print(f"FAIL {label} — {error}")
            worst = EXIT_TRANSIENT
    print("Havuz doğrulaması geçti." if worst == EXIT_OK else "Geçici hata; biraz sonra yeniden dene.")
    return worst


if __name__ == "__main__":
    sys.exit(main())
