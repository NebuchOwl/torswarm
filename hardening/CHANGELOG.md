# Değişiklikler

## 2026-12-10

- **Tek kötü Tor devresi havuzu düşürmüyor.** Havuz doğrulaması her örneği 3 farklı devreyle dener. Her
  denemede yeni SOCKS kimliği kullanılır. Önceden tek bir TLS hatası (curl çıkış 35) doğrulamayı düşürüyor,
  Kovan'ın web katmanı da bir gün kapalı kalıyordu.
- **Güvenlik ve geçici hata ayrımı.** Doğrulayıcı güvenlik hatasında `1`, geçici hatada `3` ile çıkar.
  `install.sh` yalnızca geçici hatada yeniden dener.
- **Docker Desktop (containerd imaj deposu) uyumu.** Kovan doğrulayıcısı, sınama konteynerini çalışan
  konteynerin imaj kimliği çözülemezse etiketiyle açar. Önceden `docker run` 125 ile düşüyordu.
- Bağımsız `compose/docker-compose.desktop.yml`: portsuz, `internal` ve `isolated` istemci ağı, IPv6 kapalı,
  `dns: 127.0.0.1`, gerçek Tor isteğiyle sağlık kontrolü.
- `tools/tor-pool-check.py`: Kovan'dan bağımsız havuz doğrulayıcı.

## 2026-11-21 — 2026-11-23

- Upstream `f4c1d4f` kod incelemesi (`REVIEW.md`, 9 bulgu).
- Havuz imajı digest'e sabitlendi. Port yayını kaldırıldı. Panel anahtarı zorunlu yapıldı. Panel varsayılan
  kapalı oldu. Otomatik ölçekleme ve kimlik döndürme kapatıldı (`docker-compose.hardened.yml`, `install.sh`).
- Köprülü Tor imajı (`bridges/`).
- Kovan tarafında: ağ geçidi Tor kanaryası, alan adı başına hız sınırı ve canlı sızıntı doğrulaması.
