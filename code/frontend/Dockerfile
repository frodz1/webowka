FROM node:22-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
RUN npm run build

# Caddy z oficjalnego obrazu ma Go 1.27.3 i golang.org/x/net 0.60 (CVE-2026-97044…97053, HIGH),
# a wydania z poprawką jeszcze nie ma. Budujemy tę samą wersję Caddy (jak xcaddy) z nowszym Go i x/net.
# ponytail: wrócić do binarki z obrazu, gdy wyjdzie Caddy zbudowany z Go >= 1.27.5.
FROM golang:1.27.5-alpine AS caddy
WORKDIR /src
RUN printf 'package main\n\nimport (\n\tcaddycmd "github.com/caddyserver/caddy/v2/cmd"\n\t_ "github.com/caddyserver/caddy/v2/modules/standard"\n)\n\nfunc main() { caddycmd.Main() }\n' > main.go \
    && go mod init caddy \
    && go get github.com/caddyserver/caddy/v2@v2.11.9 golang.org/x/net@v0.64.0 \
    && go mod tidy \
    && CGO_ENABLED=0 go build -trimpath -ldflags "-s -w" -o /caddy .

# Obraz końcowy bez systemu (Alpine miał busybox z CVE bez poprawki w 3.24): statyczna binarka Caddy,
# konfiguracja, pliki strony i tabela typów MIME z oficjalnego obrazu. Bez powłoki i capabilities.
FROM scratch
LABEL org.opencontainers.image.source="https://github.com/frodz1/webowka"
ENV XDG_CONFIG_HOME=/config XDG_DATA_HOME=/data
COPY --from=caddy:2-alpine /etc/mime.types /etc/mime.types
COPY --from=caddy /caddy /usr/bin/caddy
COPY Caddyfile /etc/caddy/Caddyfile
COPY --from=build /app/dist /srv
USER 10001:10001
EXPOSE 8080
CMD ["/usr/bin/caddy", "run", "--config", "/etc/caddy/Caddyfile", "--adapter", "caddyfile"]
