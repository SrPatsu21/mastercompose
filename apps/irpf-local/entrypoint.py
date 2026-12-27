#!/usr/bin/env python3
"""Publish the loopback-only irpf-local UI on the container address.

The application refuses every bind except 127.0.0.1 and rejects any Host
header that is not loopback. This process listens on 0.0.0.0:8765 and forwards
the bytes unchanged, so Nginx can reach it and send Host: 127.0.0.1.
"""

from __future__ import annotations

import signal
import socket
import subprocess
import sys
import threading
import time

UPSTREAM = ("127.0.0.1", 8766)
LISTEN = ("0.0.0.0", 8765)


def pipe(source: socket.socket, destination: socket.socket) -> None:
    try:
        while True:
            data = source.recv(65536)
            if not data:
                break
            destination.sendall(data)
    except OSError:
        pass
    finally:
        for sock, how in ((source, socket.SHUT_RD), (destination, socket.SHUT_WR)):
            try:
                sock.shutdown(how)
            except OSError:
                pass


def handle(client: socket.socket) -> None:
    try:
        upstream = socket.create_connection(UPSTREAM, timeout=10)
    except OSError:
        client.close()
        return
    threading.Thread(target=pipe, args=(client, upstream), daemon=True).start()
    pipe(upstream, client)
    client.close()
    upstream.close()


def wait_until_listening(proc: subprocess.Popen[bytes]) -> None:
    for _ in range(100):
        if proc.poll() is not None:
            raise SystemExit(proc.returncode or 1)
        try:
            with socket.create_connection(UPSTREAM, timeout=0.2):
                return
        except OSError:
            time.sleep(0.1)
    proc.terminate()
    print("irpf-local did not open 127.0.0.1:8766", file=sys.stderr)
    raise SystemExit(1)


def main() -> None:
    proc = subprocess.Popen(
        [
            "irpf-local",
            "ui",
            "--host",
            "127.0.0.1",
            "--port",
            str(UPSTREAM[1]),
            "--no-open",
        ]
    )

    def stop(_signum: int, _frame: object) -> None:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
        raise SystemExit(0)

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    wait_until_listening(proc)

    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(LISTEN)
    server.listen(64)
    server.settimeout(1.0)

    while proc.poll() is None:
        try:
            client, _addr = server.accept()
        except socket.timeout:
            continue
        threading.Thread(target=handle, args=(client,), daemon=True).start()

    raise SystemExit(proc.returncode or 0)


if __name__ == "__main__":
    main()
