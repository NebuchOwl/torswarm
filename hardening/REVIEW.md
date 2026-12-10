# torswarm kod incelemesi — commit `f4c1d4fbdf2893bba4916aa348e7285fe266bb98`

> Hive.md §2: *"torswarm … genç bir proje. Ayrı bir VM'de, sabitlenmiş bir commit'te ve kodu okunduktan sonra çalıştırılmalı."*
> Bu not, 21 Kasım 2026'da depodaki son commit (16 Ağu 2026, "Update project description in README") üzerinde
> yapılan okumanın özetidir. Kurulumdan önce **kendin de** `manager.py` ve `docker-compose.yml`'ı oku.

## Ne var

| Parça | Ne | Not |
| --- | --- | --- |
| `torswarm` servisi | `evait/multitor:latest` imajı: N × Tor + privoxy + HAProxy | HTTP proxy `:16379`, SOCKS5 `:16380` |
| `dashboard` servisi | `manager.py` (FastAPI, ~2.300 satır) + HTML panel | `:8000`, `docker.sock` + docker CLI bağlar |
| `scrapling_utils.py`, `stealth_pool.py` | "stealth" kazıma yardımcıları | **Kovan KULLANMAZ** (Hive.md §2 "Alınmayan") |

## Bulgular

1. **Sabitlenmemiş üçüncü taraf imaj.** Havuz `evait/multitor:latest` kullanıyor. → `install.sh` imajı çekip
   **digest ile sabitler** (`evait/multitor@sha256:…`). Güncelleme ayrı bir sarı görevdir.
2. **Portlar tüm arayüzlere yayınlanıyor.** `16379`, `16380`, `8000` → `0.0.0.0`. → Kovan katmanında
   (`docker-compose.kovan.yml`) **hiçbir port yayınlanmaz**; erişim yalnızca iç Docker ağlarından.
3. **Panel kimlik doğrulamasız gelir.** `DASHBOARD_API_KEY` boşsa tüm yazma uçları açık. → Rastgele anahtar zorunlu.
4. **`docker.sock` erişimi = fiilen root.** Ölçekleme `docker exec torswarm_standalone bash -c "pkill -9 tor …
   rm -rf … multitor --init N"` çalıştırır; tüm Tor süreçlerini öldürüp yeniden kurar (açık bağlantılar kopar).
   → Panel yalnızca `kovan-egress` VM'de; **otomatik ölçekleme KAPALI** (`AUTOSCALE_ENABLED=false`).
5. **Panel verisinin bir kısmı sahte.** `fetch_circuit_topology()` koruma/orta/çıkış IP'lerini, ülkeleri ve
   parmak izlerini **sabit listelerden üretiyor**; `run_diagnostics_suite()` HAProxy, SOCKS ve Control Port
   testlerinde **koşulsuz `PASS`** dönüyor, "DNS sızıntısı yok" iddiasını test etmeden yazıyor.
   → Kovan `/api/circuits`, `/api/instances`, `/api/diagnostics` verisine **güvenmez**. Doğruluk kaynağı:
   Kovan'ın kendi kanaryası (`check.torproject.org/api/ip`, ağ geçidi üzerinden gerçek istek) ve §9 sızıntı testleri.
   Panelden yalnızca `/api/status` (gerçek sağlık kontrolüne dayalı gecikme/çıkış IP'si) ve `/api/rotate` kullanılır.
6. **Kendiliğinden kimlik döndürme açık gelir.** `AUTO_ROTATE_INTERVAL_SEC=300`, gecikme ve hata eşiğinde döndürme.
   Kovan bu üç ayarı `0` tutar. Getirici aynı görev ve alan adı için HTTP bağlantı havuzunu tekrar kullanır.
   HAProxy yeni bağlantıları dağıttığı için kalıcı bir çıkış IP'si garantisi yoktur.
7. **DNS:** compose konteynerlere `1.1.1.1/8.8.8.8` verir. Tor dizin otoritelerine IP ile bağlanır; privoxy
   adları Tor üzerinden çözer. Panelin kendi sorguları (ipwho.is/ipinfo.io) proxy üzerinden gider.
   → Ek önlem: egress VM'de nftables ile dışa DNS (53/853) bakım penceresi dışında **kapalı**.
8. **Köprü (bridge) desteği YOK.** Kodda `UseBridges`, obfs4, Snowflake geçmiyor (Hive.md §15 açık soru → **hayır**).
   Türkiye'de Tor engellenirse: `bridges/` altındaki özel imajla (Tor + lyrebird/obfs4 + snowflake-client,
   `torrc`'de `UseBridges 1`) havuzu kendin kurmalısın. Bkz. `bridges/README.md`.
9. **Lisans AGPL-3.0.** Değiştirip ağ üzerinden hizmet olarak sunarsan kaynağı paylaşma yükümlülüğü doğar.
   Kovan torswarm'ı değiştirmeden, yalnızca kendi iç ağında kullanır.

## Karar

- Havuz (`evait/multitor`) **kullanılır**: digest'e sabitlenmiş, portsuz, iç ağda.
- Panel **isteğe bağlı**: `/api/rotate` için kullanışlı; kullanılırsa anahtarlı, ölçekleme ve otomatik döndürme kapalı.
  Panelsiz modda havuz bağlantıları dağıtır. HTTP proxy portunda doğrulanmış yönetim API'si olmadığı için Kovan bu porta kimlik yenileme isteği göndermez.
- Bu kararların hepsi `docker-compose.kovan.yml` ve `install.sh` içinde uygulanır.
