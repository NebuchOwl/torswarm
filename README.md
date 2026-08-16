<p align="center">
  <img src="assets/torswarm-logo.svg" alt="TorSwarm Logo" width="850"/>
</p>

# 🐝 TorSwarm — Enterprise Tor Proxy Pool Mesh & Stealth Anti-Bot Engine `v3.0.0`

[![License: AGPL v3](https://img.shields.io/badge/License-AGPL_v3-blue.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-emerald.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-009688.svg)](https://fastapi.tiangolo.com/)
[![Docker Compose](https://img.shields.io/badge/Docker-Compose-2496ED.svg)](https://www.docker.com/)
[![Scrapling Core](https://img.shields.io/badge/Scrapling-Engine-f59e0b.svg)](https://github.com/D4Vinci/Scrapling)

> **TorSwarm** is an enterprise-grade, high-availability Tor proxy pool orchestration engine and real-time dashboard. It dynamically manages multiple isolated Tor SOCKS5 instances behind an HAProxy load balancer, automatically rotating IP identities, evading anti-bot defenses (Cloudflare/Akamai), and scaling the node pool dynamically based on network latency and traffic load.

---

## 📚 Table of Contents

- [🌟 Overview & Key Features](#-overview--key-features)
- [⚔️ Feature Comparison vs. Competitors](#️-feature-comparison-vs-competitors)
- [🏗️ System Architecture & Routing Topology](#️-system-architecture--routing-topology)
- [🚀 Quick Start (One-Command Launch)](#-quick-start-one-command-launch)
- [🛡️ Scrapling 4-Level Stealth Fetcher (Anti-Bot Bypass)](#-scrapling-4-level-stealth-fetcher-anti-bot-bypass)
- [📊 Control Dashboard & Telemetry](#-control-dashboard--telemetry)
- [⚡ Dynamic Latency Auto-Scaling Engine](#-dynamic-latency-auto-scaling-engine)
- [🔌 REST API & WebSocket Reference](#-rest-api--websocket-reference)
- [⚙️ Environment Variables & Configuration](#️-environment-variables--configuration)
- [🔒 Production Hardening & Security Guidelines](#-production-hardening--security-guidelines)
- [❓ Troubleshooting & FAQ](#-troubleshooting--faq)
- [📄 License](#-license)

---

## 🌟 Overview & Key Features

TorSwarm combines the high-speed load balancing of **HAProxy**, the anonymity of **Tor SOCKS5 proxy pools**, the real-time observability of **FastAPI/WebSockets**, and the advanced anti-bot evasion techniques of **Scrapling**.

### Key Highlights

- **🚀 Dynamic Multi-Node Proxy Mesh**: Run 5, 20, or 100+ isolated Tor SOCKS5 instances behind a single high-throughput HTTP/SOCKS endpoint (`127.0.0.1:16379`).
- **⚡ Automated Latency Auto-Scaling**: Expands or shrinks the container pool dynamically based on real-time latency (`>4000ms` scales up, `<800ms` scales down).
- **🛡️ 4-Level Stealth Fetcher (Scrapling Core)**: Built-in Python scraper with 50+ real browser fingerprint rotations, TLS pseudo-fingerprint header mimicry, and automated IP identity renewal on WAF blocks.
- **🎨 Obsidian Precision Control Dashboard**: Modern dark-mode (Honey Amber & Obsidian Slate) dashboard with collapsible sidebar, live latency charts (Chart.js), circuit status, and real-time WebSocket telemetry.cy charts (Chart.js), circuit status, and real-time WebSocket telemetry.
- **🌐 Interactive SVG Mesh Topology**: Real-time visual representation of active exit nodes, entry guards, and HAProxy routing circuits with animated data flows.
- **🔄 Instant Identity Renewal & History**: Trigger global or per-instance IP circuit rotation with complete logging of historical Exit IPs, country geolocation, and response times in SQLite.

---

## 🏗️ System Architecture & Routing Topology

```
                                 ┌─────────────────────────────────────┐
                                 │ Client Application / Scrapling Code │
                                 └──────────────────┬──────────────────┘
                                                    │ HTTP / SOCKS5
                                                    ▼
                                 ┌─────────────────────────────────────┐
                                 │   HAProxy Load Balancer (16379)     │
                                 │   Round-Robin / Least-Connections   │
                                 └──────────────────┬──────────────────┘
                                                    │
                 ┌──────────────────────────────────┼──────────────────────────────────┐
                 ▼                                  ▼                                  ▼
      ┌────────────────────┐             ┌────────────────────┐             ┌────────────────────┐
      │   Tor Instance 1   │             │   Tor Instance 2   │             │   Tor Instance N   │
      │  Privoxy / SOCKS   │             │  Privoxy / SOCKS   │             │  Privoxy / SOCKS   │
      └─────────┬──────────┘             └─────────┬──────────┘             └─────────┬──────────┘
                │                                  │                                  │
                └──────────────────────────────────┼──────────────────────────────────┘
                                                   ▼
                                 ┌─────────────────────────────────────┐
                                 │     Tor Network (3-Hop Circuits)    │
                                 │   Entry Guard -> Middle -> Exit     │
                                 └──────────────────┬──────────────────┘
                                                    │
                                                    ▼
                                 ┌─────────────────────────────────────┐
                                 │      FastAPI Control Engine         │
                                 │  WebSocket + SQLite Telemetry + UI  │
                                 └─────────────────────────────────────┘
```

---

## 🚀 Quick Start (One-Command Launch)

### Prerequisites

- [Docker Engine](https://docs.docker.com/engine/install/) `20.10+`
- [Docker Compose](https://docs.docker.com/compose/install/) `v2.0+`

### 1. Clone & Launch

```bash
git clone https://github.com/your-username/torswarm.git
cd torswarm

# Build and start dashboard & proxy cluster
docker compose up -d --build
```

### 2. Access the Dashboard & Endpoints

- 🎨 **Control Dashboard**: `http://localhost:8000`
- 🌐 **HTTP/SOCKS5 Proxy**: `http://127.0.0.1:16379`
- 🔄 **Instant IP Rotation Endpoint**: `http://127.0.0.1:16379/newid`

---

## 🛡️ Scrapling 4-Level Stealth Fetcher (Anti-Bot Bypass)

TorSwarm includes a python helper module (`scrapling_utils.py`) built on top of [Scrapling](https://github.com/D4Vinci/Scrapling) for scraping protected targets.

### Escalation Levels

1. **Level 1 (Direct Tor Proxy)**: Standard HTTP request through TorSwarm proxy mesh.
2. **Level 2 (Fingerprint Rotation)**: Modern Chrome/Firefox headers with randomized TLS pseudo-fingerprints.
3. **Level 3 (Auto IP Renewal)**: Rotates Tor IP identity when HTTP `403/429` or Cloudflare challenge pages are detected.
4. **Level 4 (Stealth Engine / Headless Browser)**: Uses headless browser rendering with custom anti-detection scripts.

### Code Example: `scrapling_utils.py`

```python
import asyncio
from scrapling_utils import ultra_stealth_fetch

async def main():
    url = "https://nowsecure.nl" # Cloudflare-protected site
    
    # Fetch content with automated identity rotation and anti-bot bypass
    content = await ultra_stealth_fetch(
        url=url,
        as_markdown=True,
        proxy_url="http://127.0.0.1:16379"
    )
    print(content)

if __name__ == "__main__":
    asyncio.run(main())
```

---

## 📊 Control Dashboard & Telemetry

TorSwarm features a high-density, responsive control dashboard built with Tailwind CSS and Chart.js:

- **Live Latency & Health Monitoring**: Graphing network latency, response times, and failure rates per node.
- **Topology View**: Visual SVG rendering of active Tor circuits and routing paths.
- **IP Rotation History**: Detailed table recording all previous exit IPs, country flags, response times, and timestamps.
- **Interactive Controls**: Manual scaling slider, auto-scale toggles, instant circuit renewal, and diagnostic test runners.

---

## ⚡ Dynamic Latency Auto-Scaling Engine

TorSwarm constantly monitors cluster performance and dynamically scales the container pool:

```yaml
# docker-compose.yml configuration
environment:
  - TOR_INSTANCES=5               # Initial Tor instance count
  - TOR_MIN_INSTANCES=2           # Minimum instance floor
  - TOR_MAX_INSTANCES=10          # Maximum instance ceiling (expandable to 50+)
  - AUTOSCALE_ENABLED=true        # Enable latency-driven scaling
  - AUTOSCALE_UP_LATENCY=4000     # Scale up if average latency > 4000ms
  - AUTOSCALE_DOWN_LATENCY=800    # Scale down if average latency < 800ms
  - AUTOSCALE_COOLDOWN_SEC=120    # Cooldown duration between scale events
```

---

## 🔌 REST API & WebSocket Reference

### REST Endpoints

| Method | Endpoint | Description | Payload Example |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/status` | Current cluster status, active IP, latency, and scaling settings | N/A |
| `GET` | `/api/instances` | Detailed status of all active Tor instances | N/A |
| `POST` | `/api/instances/scale` | Manually scale instance count | `{"target": 8}` |
| `POST` | `/api/instances/autoscale` | Toggle auto-scaling engine | `{"enabled": true}` |
| `POST` | `/api/rotate` | Trigger instant IP identity renewal across cluster | N/A |
| `GET` | `/api/history` | Historical log of exit IPs and latency metrics | N/A |
| `POST` | `/api/test-stealth` | Run 4-level stealth test against a target URL | `{"url": "https://httpbin.org/ip"}` |

### WebSocket Telemetry

- **URL**: `ws://localhost:8000/ws`
- **Events**: Streamed real-time updates for latency spikes, auto-scaling events, IP renewals, and system health status.

---

## ⚙️ Environment Variables & Configuration

| Variable | Default | Description |
| :--- | :--- | :--- |
| `TORSWARM_PROXY` | `http://torswarm:16379` | Main HTTP proxy pool URL |
| `TORSWARM_RENEW_URL` | `http://torswarm:16379/newid` | Identity renewal trigger URL |
| `TOR_INSTANCES` | `5` | Initial count of Tor instances |
| `TOR_MIN_INSTANCES` | `2` | Minimum floor for auto-scaling |
| `TOR_MAX_INSTANCES` | `10` | Maximum limit for auto-scaling |
| `AUTOSCALE_ENABLED` | `true` | Enable/disable automatic scaling |
| `AUTOSCALE_UP_LATENCY` | `4000` | High latency threshold (ms) to trigger scale-up |
| `AUTOSCALE_DOWN_LATENCY` | `800` | Low latency threshold (ms) to trigger scale-down |
| `HEALTH_CHECK_INTERVAL` | `30` | Seconds between node health checks |
| `DB_PATH` | `/app/data/torswarm.db` | SQLite database file location |

---

## 🔒 Production Hardening & Security Guidelines

1. **Docker Socket Protection**: The dashboard requires access to `/var/run/docker.sock` to execute scaling commands (`multitor --init`). Ensure the host system restricts docker socket permissions to trusted users.
2. **Dashboard Authentication**: Set `DASHBOARD_API_KEY` in production environment to restrict REST/WebSocket API endpoints.
3. **Firewall & Port Binding**: Keep port `16379` bound to `127.0.0.1` unless deploying behind a secure private mesh (Tailscale / WireGuard).

---

## ❓ Troubleshooting & FAQ

### Q: Why do I see "Bind for 0.0.0.0:16379 failed: port is already allocated"?
> **Solution**: An orphan container from a previous run may still be binding port `16379`. Clean up lingering containers using:
> ```bash
> docker compose down --remove-orphans
> ```

### Q: Can I run more than 10 Tor instances?
> **Solution**: Yes! Increase `TOR_MAX_INSTANCES=50` in `docker-compose.yml`. Each instance consumes ~80MB RAM.

---

## 📄 License

This project is licensed under the **GNU Affero General Public License v3 (AGPL-3.0)** — see the [LICENSE](LICENSE) file for details.
