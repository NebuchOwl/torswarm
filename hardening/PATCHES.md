# tor-swarm deposu için değişiklik önerileri

Bu kit, upstream'i (NebuchOwl/torswarm @ `f4c1d4f`) değiştirmeden dışarıdan sarar. Aşağıdakiler aynı
korumaları **depoya taşımak** için yapılacak değişikliklerdir. Sıra: önce güvenlik, sonra doğruluk, sonra kullanım.
Her maddenin gerekçesi `REVIEW.md`'de aynı numarayla geçer.

## Güvenlik

1. **İmajı sabitle** (bulgu 1). `docker-compose.yml`: `evait/multitor:latest` yerine
   `evait/multitor@sha256:<digest>` kullan. Güncellemeyi ayrı bir sürüm adımına bağla.
   Örnek: `compose/docker-compose.desktop.yml`.
2. **Portları yayınlama veya yalnızca loopback'e bağla** (bulgu 2). `ports: ["16379:16379"]` yerine
   `127.0.0.1:16379:16379` kullan. Daha iyisi hiç port yayınlamamak; istemcileri `internal: true` bir ağdan
   bağla. Örnek: `compose/docker-compose.hardened.yml` (`tor_clients`).
3. **Panel anahtarını zorunlu yap** (bulgu 3). `DASHBOARD_API_KEY` boşsa panel başlamasın. Bugün boş
   anahtar, yazma uçlarını açık bırakıyor. `manager.py` açılışında anahtar yoksa çıkış koduyla sonlansın.
4. **`docker.sock` erişimini daralt** (bulgu 4). Ölçekleme `docker exec ... pkill -9 tor; rm -rf ...`
   çalıştırıyor. Ölçeklemeyi varsayılan kapalı yap (`AUTOSCALE_ENABLED=false`). Soketi salt okunur bir
   docker-socket-proxy üzerinden ver (yalnızca `exec` ve `inspect` izinli).
5. **Konteyner sertleştirmesi.** `security_opt: [no-new-privileges:true]`, `mem_limit`, `pids_limit`, log
   döndürme (`max-size`/`max-file`) ve `restart: unless-stopped` ekle. Kovan'da kullanılan değerler:
   1 GB, 512 süreç, 10 MB × 3.
6. **DNS.** Havuz konteynerine `dns: [127.0.0.1]` ver. Tor dizin otoritelerine IP ile bağlanır, privoxy
   adları Tor'dan çözer. Panelin kendi `ipwho.is/ipinfo.io` sorguları proxy üzerinden gitmeli (bulgu 7).

## Doğruluk

7. **Sahte panel verisini kaldır** (bulgu 5).
   - `fetch_circuit_topology()` koruma/orta/çıkış düğümlerini sabit listelerden üretiyor.
     Control port'tan `GETINFO circuit-status` ile gerçek veri okumalı veya uç kaldırılmalı.
   - `run_diagnostics_suite()` HAProxy, SOCKS ve Control Port testlerinde koşulsuz `PASS` dönüyor.
   - "DNS sızıntısı yok" iddiası test edilmeden yazılıyor.

   Gerçek bir test için `tools/tor-pool-check.py` mantığı kullanılabilir. Bu mantık her SOCKS portunda
   `check.torproject.org/api/ip` sonucunda `IsTor` değerini ve ev IP'sinden farkı denetler.
8. **Tek kötü devre tüm havuzu düşürmesin.** Sağlık kontrolü tek denemede karar vermemeli. Kötü bir çıkış
   düğümü TLS el sıkışmasını bozar (curl çıkış 35) ve curl'ün `--retry`'ı bunu kapsamaz. Her denemede yeni
   SOCKS kimliğiyle (`socks5h://<rastgele>:x@...`, Tor `IsolateSOCKSAuth`) yeni devre kurup 3 kez dene.
   Kovan'da bu hata 2026-12-09'da web katmanını bir gün kapalı bıraktı.
9. **Hata türlerini ayır.** Güvenlik hatası (yayınlanmış port, Tor dışı çıkış) ile geçici hatayı (Tor
   hazır değil, ağ yok) farklı çıkış kodlarıyla bildir: `1` ve `3`. Otomasyon yalnızca geçici hatada
   yeniden denesin.
10. **Sağlık kontrolü ekle.** Compose `healthcheck` gerçek bir Tor isteği yapmalı
    (`compose/docker-compose.desktop.yml`).

## Kullanım

11. **Kendiliğinden kimlik döndürme varsayılan kapalı olsun** (bulgu 6). `AUTO_ROTATE_INTERVAL_SEC=0`,
    `AUTO_ROTATE_LATENCY_MS=0`, `AUTO_ROTATE_FAIL_COUNT=0`. Açık bağlantıları koparan davranış isteğe bağlı olmalı.
12. **Köprü desteği** (bulgu 8). `UseBridges`, obfs4 (lyrebird) ve Snowflake için isteğe bağlı bir imaj
    varyantı ekle. Başlangıç noktası: `bridges/`.
13. **Lisans** (bulgu 9). Upstream AGPL-3.0'dır. Değiştirilmiş sürüm ağ üzerinden hizmet olarak
    sunulursa kaynak paylaşılmalı. Bu kitteki dosyalar upstream'i değiştirmez; depoya taşındıklarında
    AGPL kapsamına girerler.
