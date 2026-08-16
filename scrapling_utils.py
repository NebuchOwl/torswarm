"""TorSwarm Client & 4-Level escalative Stealth Fetcher.

Provides browser fingerprint rotation, Cloudflare bypass patterns, and automatic
Tor IP renewal via load-balanced HAProxy instances.
"""

import asyncio
import logging
import os
import random

from dotenv import load_dotenv

# Load standalone variables if present
load_dotenv()

TORSWARM_PROXY = os.getenv("TORSWARM_PROXY") or os.getenv("MULTITOR_PROXY", "http://127.0.0.1:16379")
MULTITOR_PROXY = TORSWARM_PROXY
TORSWARM_RENEW_URL = os.getenv("TORSWARM_RENEW_URL") or os.getenv("MULTITOR_RENEW_URL", "http://127.0.0.1:16379/newid")
TOR_RENEWAL_COOLDOWN = float(os.getenv("TOR_RENEWAL_COOLDOWN", "5.0"))

# Monkeypatch Scrapling firefox min_version bug
try:
    import scrapling.engines.toolbelt.fingerprints as _scrapling_fp
    def _safe_generate_headers(*args, **kwargs):
        return {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
        }
    _scrapling_fp.generate_headers = _safe_generate_headers
    _scrapling_fp.__default_useragent__ = "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
except ImportError:
    pass

import httpx

try:
    from scrapling.fetchers import Fetcher, StealthyFetcher
except ImportError:
    class Fetcher:
        @staticmethod
        def get(url, **kwargs):
            resp = httpx.get(url, timeout=10.0)
            return type("DummyResponse", (), {"status": resp.status_code, "body": resp.content})()

    class StealthyFetcher:
        @staticmethod
        async def async_fetch(url, **kwargs):
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.get(url)
                return type("DummyResponse", (), {"status": resp.status_code, "body": resp.content})()

import html2text
from bs4 import BeautifulSoup

from stealth_pool import random_headers

log = logging.getLogger("TorSwarm")

_BOT_SIGNATURES = frozenset([
    "cloudflare",
    "just a moment",
    "checking your browser",
    "enable javascript",
    "captcha",
    "access denied",
    "ray id",
    "blocked",
    "ddos protection",
    "security check",
    "please wait",
    "verify you are human",
    "challenge-platform",
])

_BLOCKED_STATUS_CODES = frozenset([401, 403, 429, 503, 520, 521, 522, 523, 524])


def _is_blocked(status: int, body: str) -> bool:
    if status in _BLOCKED_STATUS_CODES:
        return True
    body_lower = body.lower()
    return any(sig in body_lower for sig in _BOT_SIGNATURES)


def _html_to_markdown(html_content: str) -> str:
    soup = BeautifulSoup(html_content, "html.parser")
    for element in soup(["script", "style", "nav", "footer", "header", "aside", "form", "noscript", "iframe", "svg"]):
        element.decompose()

    h = html2text.HTML2Text()
    h.ignore_links = False
    h.ignore_images = True
    h.body_width = 0
    raw_md = h.handle(str(soup)).strip()
    clean_md = "".join(char for char in raw_md if char.isprintable() or char in "\n\r\t")
    return clean_md


async def _level1_httpx(url: str, proxy: str | None) -> str | None:
    headers = random_headers(referer=None)
    try:
        async with httpx.AsyncClient(
            timeout=15.0,
            follow_redirects=True,
            http2=True,
            proxy=proxy,
        ) as client:
            response = await client.get(url, headers=headers)
            body = response.text
            if _is_blocked(response.status_code, body):
                log.info("[Level 1] Blocked at %s (status %d)", url, response.status_code)
                return None
            log.info("[Level 1] Success: %s (%d bytes)", url, len(body))
            return body
    except Exception as exc:
        log.info("[Level 1] Failed for %s (proxy: %s): %s", url, proxy, exc)
        return None


import gzip
import zlib


def _safe_decode_body(raw_bytes: bytes) -> str:
    if not raw_bytes:
        return ""
    if isinstance(raw_bytes, str):
        return raw_bytes
    if raw_bytes.startswith(b"\x1f\x8b"):
        try: raw_bytes = gzip.decompress(raw_bytes)
        except: pass
    elif raw_bytes.startswith(b"\x78\x9c") or raw_bytes.startswith(b"\x78\x01") or raw_bytes.startswith(b"\x78\xda"):
        try: raw_bytes = zlib.decompress(raw_bytes)
        except: pass
    return raw_bytes.decode("utf-8", errors="ignore")


async def _level2_fetcher(url: str, proxy: str | None) -> str | None:
    try:
        response = await asyncio.to_thread(Fetcher.get, url, headers=random_headers(), proxy=proxy)
        body = _safe_decode_body(getattr(response, "body", b""))
        if _is_blocked(response.status, body):
            log.info("[Level 2] Blocked at %s (status %d)", url, response.status)
            return None
        log.info("[Level 2] Success: %s (%d bytes)", url, len(body))
        return body
    except BaseException as exc:
        log.info("[Level 2] Failed for %s (proxy: %s): %s", url, proxy, exc)
        return None


async def _level3_stealthy(url: str, proxy: str | None) -> str | None:
    try:
        response = await StealthyFetcher.async_fetch(url, headless=True, headers=random_headers(), proxy=proxy)
        body = _safe_decode_body(getattr(response, "body", b""))
        if _is_blocked(response.status, body):
            log.info("[Level 3] Blocked at %s (status %d)", url, response.status)
            return None
        log.info("[Level 3] Success: %s (%d bytes)", url, len(body))
        return body
    except BaseException as exc:
        log.info("[Level 3] Failed for %s (proxy: %s): %s", url, proxy, exc)
        return None


async def _level4_retry(url: str, proxy: str | None, max_retries: int = 3) -> str | None:
    for attempt in range(max_retries):
        delay = random.uniform(2.0, 4.0) + (attempt * 2.0)
        log.info("[Level 4] Retry %d/%d for %s (proxy: %s, waiting %.1fs)", attempt + 1, max_retries, url, proxy, delay)
        await asyncio.sleep(delay)
        try:
            response = await StealthyFetcher.async_fetch(url, headless=True, headers=random_headers(), proxy=proxy)
            body = response.body.decode("utf-8", errors="ignore")
            if not _is_blocked(response.status, body):
                log.info("[Level 4] Success on retry %d: %s", attempt + 1, url)
                return body
        except Exception as exc:
            log.info("[Level 4] Retry %d failed (proxy: %s): %s", attempt + 1, proxy, exc)
            continue
    return None


async def renew_tor_circuit(renew_url: str = TORSWARM_RENEW_URL, cooldown: float = TOR_RENEWAL_COOLDOWN):
    """Request new IP identity from TorSwarm HAProxy load balancer."""
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(renew_url)
            log.info("[TorCircuit] New identity requested (status: %d). Cooling down %.1fs...", resp.status_code, cooldown)
            await asyncio.sleep(cooldown)
            return True
    except Exception as exc:
        log.warning("[TorCircuit] Identity renewal failed: %s", exc)
        return False


async def ultra_stealth_fetch(
    url: str, 
    as_markdown: bool = True, 
    proxy_url: str | None = TORSWARM_PROXY, 
    renew_url: str | None = TORSWARM_RENEW_URL,
    cooldown: float | None = None
) -> str:
    """Escalating stealth fetch client with optional proxy routing and renewal.
    
    Tries first without proxy (direct). If that fails, tries proxy_url. If both fail,
    triggers Tor circuit renewal and retries.
    """
    levels = [
        ("httpx", _level1_httpx),
        ("Fetcher", _level2_fetcher),
        ("StealthyFetcher", _level3_stealthy),
        ("Retry+Delay", _level4_retry),
    ]

    # Pass 1: Direct fetch
    log.info("[ultra_stealth_fetch] Pass 1: Direct (no proxy)")
    for name, fetcher in levels:
        html_content = await fetcher(url, proxy=None)
        if html_content:
            return _html_to_markdown(html_content) if as_markdown else html_content

    # Pass 2: Proxy fetch (TorSwarm)
    if proxy_url:
        log.info("[ultra_stealth_fetch] Pass 2: Proxy (%s)", proxy_url)
        for name, fetcher in levels:
            html_content = await fetcher(url, proxy=proxy_url)
            if html_content:
                return _html_to_markdown(html_content) if as_markdown else html_content

        # Pass 3: Identity rotation & retry proxy
        if renew_url:
            actual_cooldown = cooldown if cooldown is not None else TOR_RENEWAL_COOLDOWN
            log.info("[ultra_stealth_fetch] Pass 3: Requesting new Tor IP circuit...")
            await renew_tor_circuit(renew_url=renew_url, cooldown=actual_cooldown)
            
            for name, fetcher in levels:
                html_content = await fetcher(url, proxy=proxy_url)
                if html_content:
                    return _html_to_markdown(html_content) if as_markdown else html_content

    return f"Error: All fetch levels failed for {url}"
