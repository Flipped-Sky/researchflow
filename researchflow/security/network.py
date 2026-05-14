"""Minimal SSRF guard for web fetch."""

from __future__ import annotations

import ipaddress
import socket
from urllib.parse import urlparse


def validate_url_target(url: str) -> tuple[bool, str]:
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"}:
        return False, "Only http/https URLs are allowed"
    if not parsed.hostname:
        return False, "URL is missing hostname"
    try:
        infos = socket.getaddrinfo(parsed.hostname, None)
    except OSError as exc:
        return False, f"Could not resolve host: {exc}"
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_multicast:
            return False, f"Blocked private or local address: {ip}"
    return True, ""
