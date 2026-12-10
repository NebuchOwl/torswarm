# Köprülü tek Tor örneği + privoxy (HTTP :16379, adlar Tor üzerinden çözülür)
FROM debian:trixie-slim
RUN apt-get update && apt-get install -y --no-install-recommends \
      tor obfs4proxy snowflake-client privoxy ca-certificates \
    && rm -rf /var/lib/apt/lists/*
COPY torrc /etc/tor/torrc
# privoxy: tüm istekleri Tor SOCKS'una (socks5t = ad çözümleme Tor'da) yönlendir
RUN printf 'listen-address 0.0.0.0:16379\nforward-socks5t / 127.0.0.1:9050 .\ntoggle 0\nenable-remote-toggle 0\nenable-edit-actions 0\naccept-intercepted-requests 0\n' \
      > /etc/privoxy/config
EXPOSE 16379
CMD ["bash", "-c", "tor -f /etc/tor/torrc & exec privoxy --no-daemon /etc/privoxy/config"]
