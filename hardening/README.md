# torswarm-kovan-kit

Kovan projesinde [torswarm](https://github.com/NebuchOwl/torswarm) (multitor tabanlı çok örnekli Tor havuzu)
için yapılan güvenlik ve güvenilirlik düzeltmelerinin bağımsız paketi. Upstream kodu **değiştirmez**;
dışarıdan sarar. İleride tor-swarm deposuna taşınacak değişiklikler `PATCHES.md`'de madde madde yazılı.

## İçerik

| Dosya | Ne |
| --- | --- |
| `REVIEW.md` | Upstream `f4c1d4f` kod incelemesi: 9 bulgu ve kararlar |
| `PATCHES.md` | Depoya taşınacak değişikliklerin listesi (güvenlik → doğruluk → kullanım) |
| `compose/docker-compose.hardened.yml` | Sunucu/VM: upstream compose'un üstüne uygulanan sertleştirme |
| `compose/docker-compose.desktop.yml` | Tek PC / Docker Desktop: bağımsız, portsuz, sağlık kontrollü havuz |
| `install.sh` | Linux VM kurulumu: sabit commit, digest'e sabit imaj, sertleştirme, doğrulama |
| `tools/tor-pool-check.py` | Havuz doğrulayıcı (yalnızca Python stdlib + docker CLI) |
| `bridges/` | Tor engellendiğinde obfs4/Snowflake köprülü imaj |
| `CHANGELOG.md` | Düzeltmelerin tarihçesi |

## Hızlı başlangıç

**Docker Desktop (Windows/macOS) veya tek Linux makine:**

```bash
docker compose -f compose/docker-compose.desktop.yml up -d
python tools/tor-pool-check.py --container torswarm-desktop-torswarm-1
```

İstemci konteynerlerini `torswarm-desktop_tor_clients` ağına bağlayın. Proxy adresleri:
- HTTP: `http://torswarm:16379`
- SOCKS: `socks5h://torswarm:9000` … `9004`

Bu ağ `internal` olduğu için istemciler Tor dışına çıkamaz.

**Linux VM (upstream paneliyle birlikte):**

```bash
sudo bash install.sh              # yalnızca havuz
sudo bash install.sh --dashboard  # + anahtarlı panel (iç ağda)
```

## Doğrulayıcı

`tools/tor-pool-check.py` şunları denetler:
- Havuz konteyneri çalışıyor, port yayınlamıyor ve privileged değil.
- HTTP proxy ve her SOCKS örneği `check.torproject.org` üzerinden Tor'dan çıkıyor ve çıkış IP'si ev IP'sinden farklı.
- Kötü bir çıkış düğümüne karşı her örnek en fazla 3 farklı devreyle denenir.

Çıkış kodları: `0` geçti, `1` güvenlik hatası (yeniden deneme), `3` geçici hata (sonra yeniden dene).

Doğrulama: 2026-12-10'da `compose/docker-compose.desktop.yml` ile kurulan bağımsız havuzda ve Kovan'ın
canlı havuzunda 7/7 kontrol geçti.

## Kovan ile ilişkisi

Kovan bu ayarların aynısını `infra/compose/pc-web.yml`, `infra/torswarm/` ve
`scripts/pc/test-web-egress.py` içinde kullanır. Kovan ayrıca şunları ekler:
- SearXNG, ağ geçidi ve tarayıcının doğrudan çıkış/DNS sızıntı testleri
- `web.wanted` / `web.blocked` işaretleri ve 30 dakikalık web bekçisi

Bunlar Kovan'a özeldir ve bu kitte yoktur.
