# Tor köprüleri (Türkiye'de Tor engellenirse)

torswarm @ f4c1d4f köprü desteği **içermez** (REVIEW.md bulgu 8). Havuz Tor ağına bağlanamıyorsa
(`docker logs torswarm_standalone` içinde sürekli "Bootstrapped 5%…" ve bağlantı zaman aşımları):

1. https://bridges.torproject.org adresinden **obfs4** köprü satırları al (e-posta veya Telegram botu da var).
   Snowflake için köprü satırı gerekmez.
2. Bu dizindeki `Dockerfile` ile köprülü Tor imajı derle:
   ```bash
   cd /opt/kovan/infra/torswarm/bridges
   cp torrc.example torrc && nano torrc        # Bridge satırlarını yapıştır
   docker build -t kovan/tor-bridges:local .
   ```
3. `docker-compose.kovan.yml` içinde `torswarm` servisinin imajını geçici olarak
   `kovan/tor-bridges:local` yap. Bu imaj tek Tor örneği + privoxy (:16379) sunar; havuz büyüklüğü 1 olur
   (köprüler genelde tek kişiliktir). Kovan tarafında değişiklik gerekmez.
4. Sızıntı testlerini yeniden çalıştır (KURULUM §9.4).

Modemdeki zapret/DoH kurulumu Tor'a dokunmaz; ikisi ayrı katmanlardır (Hive.md §9 Türkiye notu).
