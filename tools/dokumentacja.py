"""Generator dokumentacji projektowej QuestLog (jeden dokument): QuestLog_dokumentacja.pdf.

Struktura wg wymagań zaliczenia: 1. opis aplikacji, 2. opis architektury ze schematami,
3. technologie, systemy i usługi bezpieczeństwa, 4. skrypty do deploymentu, 5. ataki i zabezpieczenia.
Uruchom z katalogu głównego repo: python3 tools/dokumentacja.py
"""
import sys

from reportlab.graphics.shapes import Drawing, Line, Polygon, Rect, String
from reportlab.lib.colors import HexColor, white

sys.path.insert(0, "tools")
from raporty import INK, GREY, TEAM, P, body, bullets, build, code, header, section, sub, table  # noqa: E402

ACC, AMB, TEA, LIL = HexColor("#7c5cff"), HexColor("#d98a00"), HexColor("#14a394"), HexColor("#8b6cf0")
RED, PALE, EDGE = HexColor("#b42318"), HexColor("#f6f3ff"), HexColor("#cfc6ee")
OPEN = '<font name="B" color="#b42318">OTWARTE</font>'
UNK = '<font name="B" color="#a16207">do potwierdzenia</font>'
FIXED = '<font name="B" color="#14a394">NAPRAWIONE</font>'


# ------------------------------------------------------------------ schematy
def box(d, x, y, w, h, title, lines=(), col=ACC, fill=PALE, dash=None, size=8):
    d.add(Rect(x, y, w, h, rx=4, ry=4, fillColor=fill, strokeColor=col, strokeWidth=1.1, strokeDashArray=dash))
    d.add(String(x + w / 2, y + h - 12, title, fontName="B", fontSize=size + 1, fillColor=col, textAnchor="middle"))
    for i, ln in enumerate(lines):
        d.add(String(x + w / 2, y + h - 24 - i * (size + 2.5), ln, fontName="R", fontSize=size,
                     fillColor=INK, textAnchor="middle"))


def arrow(d, x1, y1, x2, y2, col=GREY):
    d.add(Line(x1, y1, x2, y2, strokeColor=col, strokeWidth=1.2))
    dx = 1 if x2 >= x1 else -1
    d.add(Polygon([x2, y2, x2 - dx * 5, y2 + 3, x2 - dx * 5, y2 - 3], fillColor=col, strokeColor=col))


def caption(d, x, y, s, col=GREY, size=7.2, anchor="middle", font="R"):
    d.add(String(x, y, s, fontName=font, fontSize=size, fillColor=col, textAnchor=anchor))


def diagram_architektura():
    d = Drawing(495, 215)
    # strefa OCI i VCN
    d.add(Rect(168, 30, 250, 175, rx=6, ry=6, fillColor=None, strokeColor=ACC, strokeWidth=1, strokeDashArray=[4, 3]))
    caption(d, 176, 193, "OCI Frankfurt · VCN 10.0.0.0/16", ACC, 7.5, "start", "B")
    d.add(Rect(268, 40, 142, 140, rx=5, ry=5, fillColor=white, strokeColor=EDGE, strokeWidth=1))
    caption(d, 276, 168, "podsieć aplikacji · nsg-app", GREY, 6.8, "start")
    box(d, 0, 95, 62, 52, "Klient", ["przeglądarka"], GREY)
    box(d, 82, 85, 72, 72, "Cloudflare", ["TLS, WAF,", "rate limit,", "Anti-DDoS, CDN"], AMB, size=7)
    box(d, 178, 85, 78, 72, "Load balancer", ["questlog-lb", "cert Origin CA", "nsg-lb"], ACC, size=7)
    box(d, 280, 105, 118, 56, "app1 · AD-1", ["Caddy → Flask/gunicorn", "Suricata (IDS)"], TEA, size=7)
    box(d, 280, 48, 118, 50, "app2 · AD-2", ["Caddy → Flask/gunicorn", "Suricata (IDS)"], TEA, size=7)
    box(d, 436, 85, 59, 72, "Neon", ["PostgreSQL", "Frankfurt", "pooler"], LIL, size=7)
    arrow(d, 63, 121, 81, 121)
    arrow(d, 155, 121, 177, 121)
    arrow(d, 257, 130, 279, 133)
    arrow(d, 257, 112, 279, 73)
    arrow(d, 399, 133, 435, 125)
    arrow(d, 399, 73, 435, 113)
    caption(d, 72, 76, "HTTPS 443", GREY)
    caption(d, 166, 76, "443 tylko z IP CF", GREY)
    caption(d, 268, 19, "HTTP 80 tylko z nsg-lb (sieć prywatna)", GREY)
    caption(d, 466, 76, "5432 · sslmode=require", GREY)
    caption(d, 247, 4, "Wejście prosto na IP load balancera lub VM kończy się timeoutem: jedyna droga prowadzi przez Cloudflare.",
            GREY, 7, "middle", "R")
    return d


def diagram_cicd():
    d = Drawing(495, 100)
    steps = [("Pull request", ["osobna gałąź", "review"], GREY),
             ("CI równolegle", ["backend · frontend", "sast · secrets · smoke"], ACC),
             ("Bramka", ["ruleset na main:", "wszystko zielone"], AMB),
             ("Publikacja", ["obrazy arm64 → GHCR", "Trivy · podpis cosign"], TEA),
             ("Deploy", ["app1 → app2 (rolling)", "weryfikacja podpisu, health"], LIL)]
    w, g = 87, 15
    for i, (t, ls, c) in enumerate(steps):
        x = i * (w + g)
        box(d, x, 28, w, 62, t, ls, c, size=6.8)
        if i < 4:
            arrow(d, x + w + 1, 59, x + w + g - 1, 59)
    caption(d, 247, 10, "Sekrety (DATABASE_URL, SECRET_KEY) tylko z gałęzi main jako environment secrets · rollback: git revert na main",
            GREY, 7)
    return d


def diagram_dane():
    d = Drawing(495, 165)

    def tbl(x, y, name, fields, w=108):
        h = 16 + len(fields) * 10.5
        d.add(Rect(x, y, w, h, fillColor=PALE, strokeColor=ACC, strokeWidth=1))
        d.add(Rect(x, y + h - 14, w, 14, fillColor=ACC, strokeColor=ACC))
        d.add(String(x + 6, y + h - 10.5, name, fontName="B", fontSize=8, fillColor=white))
        for i, f in enumerate(fields):
            d.add(String(x + 6, y + h - 24 - i * 10.5, f, fontName="M", fontSize=6.6, fillColor=INK))
        return x, y, w, h

    tbl(0, 70, "sessions", ["id (jti)", "user_id → users", "ip, user_agent", "last_seen", "revoked_at"])
    tbl(129, 62, "users", ["id", "username, email", "password_hash", "failed_logins", "locked_until"])
    tbl(258, 62, "posts", ["id", "title, url, body, tag", "author_id → users", "created_at"])
    tbl(387, 62, "comments", ["id", "post_id → posts", "author_id → users", "parent_id → comments", "body, deleted"])
    tbl(193, 0, "votes", ["user_id → users", "post_id | comment_id", "value (+1 / −1)"], 130)
    for x1, x2, y in ((108, 129, 105), (237, 258, 100), (366, 387, 100)):
        arrow(d, x2, y, x1, y, ACC)
    arrow(d, 290, 40, 290, 61, ACC)
    arrow(d, 323, 28, 430, 61, ACC)
    caption(d, 247, 153, "Strzałka = klucz obcy. Głos dotyczy dokładnie jednego celu (CHECK), a para użytkownik + cel jest unikalna (indeks).",
            GREY, 7)
    return d


# ------------------------------------------------------------------ treść
def final():
    return [
        *header("Dokumentacja projektowa: aplikacja, architektura, technologie i usługi bezpieczeństwa, deployment, "
                "ataki i zabezpieczenia", [
                    ("Zespół", TEAM),
                    ("Repozytorium", "github.com/frodz1/webowka · README.md, tools/README.md, docs/, .github/workflows/ci-cd.yml"),
                    ("Produkcja", "https://questlog.com.pl — Cloudflare → load balancer OCI → 2 VM → Neon Postgres"),
                    ("Data", "18 grudnia 2026 · wersja 1.0 · podsumowanie laboratoriów L1–L9")]),

        # ------------------------------------------------------------- 1
        section("01", "Opis aplikacji"),
        P("QuestLog to tablica znalezisk (link-aggregator, lekki klon Reddita i Wykopu): użytkownicy dodają linki i krótkie teksty, "
          "głosują w górę i w dół, a pod każdym wpisem toczy się dyskusja w drzewku komentarzy."),
        Spacer_(3),
        table(["Funkcja", "Opis"], [
            ["<b>Konto</b>", "rejestracja i logowanie; dodawanie, głosowanie i komentowanie tylko po zalogowaniu; lista aktywnych sesji i wylogowanie"],
            ["<b>Tablica</b>", "wpisy sortowane: gorące, najnowsze, najlepsze; filtr po tagu; paginacja po 20"],
            ["<b>Wpis</b>", "tytuł, link lub krótki tekst, opcjonalnie tag; edycja i usuwanie własnych wpisów"],
            ["<b>Głosowanie</b>", "upvote i downvote na wpisy i komentarze; jeden głos na element, głos można cofnąć"],
            ["<b>Komentarze</b>", "drzewo bez limitu zagnieżdżenia (parent_id), widok drzewa lub płaski; edycja i usuwanie własnych"],
            ["<b>Moje treści</b>", "listy własnych wpisów i komentarzy; motyw jasny i ciemny"],
        ], [30, 144]),
        Spacer_(3),
        table(["Aspekt", "Realizacja"], [
            ["<b>Technologie</b>", "React 18 + Vite 5 + React Router 7 · Python 3.12, Flask 3.1, gunicorn, zwykły SQL (psycopg 3) · PostgreSQL 16 · Caddy"],
            ["<b>API REST</b>", code("/api/auth/{register,login,logout,sessions,me}") + ", " + code("/api/posts[/id][/vote]") + ", "
             + code("/api/posts/id/comments") + ", " + code("/api/comments/id[/vote]") + ", " + code("/api/me/{posts,comments}") + ", "
             + code("/api/tags") + ", " + code("/api/health")],
            ["<b>Testy</b>", "32 testy pytest (API 11, bezpieczeństwo 11, sesje 10) na osobnej bazie " + code("questlog_test")],
            ["<b>Uruchomienie lokalne</b>", code("cd tools && docker compose up -d --build") + " → http://localhost:8080; dane demo: "
             + code("tools/seed.sql") + " (12 użytkowników, 24 wpisy), loginy w " + code("tools/users.txt") + " (tylko lokalnie)"],
        ], [34, 140]),

        # ------------------------------------------------------------- 2
        section("02", "Opis architektury ze schematami"),
        sub("2.1 Architektura w chmurze (L3, L4)"),
        diagram_architektura(),
        Spacer_(2),
        *bullets([
            "<b>Dostępność:</b> dwie instancje VM.Standard.A1.Flex (Ubuntu 24.04, arm64) w osobnych domenach dostępności AD-1 i AD-2; "
            "load balancer sprawdza " + code("/api/health") + " co 10 s, awaria wykrywana po ok. 30 s.",
            "<b>Skalowanie:</b> aplikacja bezstanowa (sesje w bazie), więc trzecią instancję dokłada się bez zmian w kodzie. "
            "Baza w Neon: compute oddzielony od storage, połączenia przez pooler, region Frankfurt (100 ms wobec 219 ms dla Ohio).",
            "<b>TLS:</b> certyfikat i klucz tylko na Cloudflare i load balancerze (Origin CA do 2041); maszyny aplikacyjne ich nie mają.",
            "<b>Domena:</b> questlog.com.pl (home.pl), po przejściu na Cloudflare ruch kierowany na jego adresy.",
        ]),
        Spacer_(3),
        sub("2.2 Sieć i strefy (L3, L7, L8)"),
        table(["Zasób", "Reguła wejścia", "Po co"], [
            ["<b>nsg-lb</b> (load balancer)", "443 tylko z 15 zakresów IP Cloudflare", "jedyny punkt styku z internetem; WAF nie do ominięcia"],
            ["<b>nsg-app</b> (app1, app2)", "80 tylko z nsg-lb; SSH tylko z 2 adresów /32", "reguła przypięta do zasobu, nie do podsieci"],
            ["<b>Security List</b> podsieci", "tylko ICMP", "nowy zasób w podsieci nie dziedziczy uprawnień"],
            ["<b>Neon</b>", "połączenie wychodzące 5432, sslmode=require", "TLS wymuszony przy starcie (APP_ENV=production)"],
        ], [40, 70, 64]),
        Spacer_(3),
        sub("2.3 Proces wytwarzania i wdrażania (L5, L6)"),
        diagram_cicd(),
        Spacer_(3),
        sub("2.4 Model danych"),
        diagram_dane(),

        # ------------------------------------------------------------- 3
        section("03", "Zastosowane technologie, systemy i usługi bezpieczeństwa"),
        table(["Obszar", "Technologia / usługa", "Rola w QuestLog", "Lab."], [
            ["<b>Chmura</b>", "Oracle Cloud (OCI): Compute A1.Flex, Flexible Load Balancer, VCN, NSG; Neon Postgres", "hosting, rozkład ruchu, zapory, zarządzana baza", "L3, L4"],
            ["<b>Kontenery</b>", "Docker 29, Compose, Caddy, gunicorn", "uruchamianie, reverse proxy, nagłówki, limity", "L2, L8"],
            ["<b>CI/CD</b>", "GitHub Actions, GHCR, self-hosted runnery, ruleset na main, environment secrets", "testy, budowa obrazów raz, rolling deploy z health checkiem", "L5"],
            ["<b>SAST, SCA</b>", "Semgrep, pip-audit, npm audit", "błędy w kodzie i znane podatności zależności; blokują merge", "L6"],
            ["<b>Sekrety, obrazy</b>", "Gitleaks, Trivy, cosign (Sigstore)", "skan historii gita i obrazów; podpis i weryfikacja przed uruchomieniem", "L6"],
            ["<b>DAST</b>", "OWASP ZAP 2.17 (baseline w CI, pełny skan w L9)", "skan działającej aplikacji, nagłówki", "L6, L9"],
            ["<b>Kod aplikacji</b>", "scrypt (werkzeug), PyJWT, flask-limiter, log JSON", "hasła, sesje z unieważnianiem, blokada konta, limity, monitoring", "L7"],
            ["<b>Brzeg sieci</b>", "Cloudflare Free: WAF, rate limit, Anti-DDoS, CDN, TLS Full (strict)", "IPS na ścieżce ruchu, filtrowanie, cache", "L7"],
            ["<b>IDS</b>", "Suricata 8: ET Open (~53 tys.) + 4 reguły własne", "wykrywanie ataków w body API i obejścia Cloudflare", "L7"],
            ["<b>Hardening</b>", "CIS Docker 1.9.0, CIS Ubuntu 24.04 L1, DISA STIG V1R6, IMDSv2, AppArmor, seccomp", "utwardzenie kontenerów, VM i OCI; skrypt audit-vm.sh", "L8"],
            ["<b>Audyt</b>", "Lynis 3.0.9, OSV.dev, govulncheck, pentest ręczny, ZAP", "niezależna ocena zabezpieczeń", "L9"],
        ], [24, 62, 74, 14]),

        # ------------------------------------------------------------- 4
        section("04", "Skrypty do deploymentu środowiska"),
        P("Całość jest w repozytorium <b>github.com/frodz1/webowka</b> oraz w paczce " + code("questlog-deployment.tgz") + " "
          "(tools/, Dockerfile, Caddyfile, schema.sql, workflow CI/CD)."),
        Spacer_(3),
        table(["Plik", "Do czego służy"], [
            [code("tools/docker-compose.yml"), "stos lokalny: PostgreSQL + backend + frontend (jedna komenda)"],
            [code("tools/docker-compose.cloud.yml"), "wariant na VM: obrazy z GHCR, baza w Neon, Suricata, ustawienia CIS (x-app-security)"],
            [code("tools/cloud-init.yaml"), "przygotowanie VM przy tworzeniu instancji w OCI: Docker, git, reguła iptables, klon repo"],
            [code(".github/workflows/ci-cd.yml"), "pipeline: testy, skany, build, podpis, rolling deploy na app1 i app2"],
            [code("tools/questlog-deploy"), "deploy na VM jako root (sudo tylko na ten skrypt): weryfikacja podpisu, .env i compose w /etc/questlog"],
            [code("tools/.env.example, tools/cosign.pub"), "szablon konfiguracji; klucz publiczny do weryfikacji obrazów"],
            [code("tools/suricata/"), "konfiguracja IDS: reguły własne, wyłączenia, suricata.yaml"],
            [code("tools/audit-vm.sh"), "audyt VM wg CIS i STIG (tylko odczyt)"],
            [code("code/*/Dockerfile, Caddyfile, schema.sql"), "obrazy backendu i frontendu, konfiguracja Caddy, schemat bazy (tworzony przy starcie)"],
        ], [60, 114]),
        Spacer_(3),
        sub("Kolejność wdrożenia od zera"),
        *bullets([
            "OCI: VCN, podsieć, NSG (nsg-lb, nsg-app), dwie instancje z " + code("cloud-init.yaml") + " (AD-1, AD-2), load balancer z health checkiem "
            + code("/api/health") + "; Neon: projekt i " + code("DATABASE_URL") + ".",
            "GitHub: sekrety " + code("DATABASE_URL") + ", " + code("SECRET_KEY") + " (env production), klucze cosign, ruleset na main; "
            "rejestracja runnerów app1 i app2 (tools/README.md); na VM: " + code("questlog-deploy") + " w /usr/local/sbin, konfiguracja w /etc/questlog, "
            "wpis sudoers dla gha (runner bez grupy docker).",
            "Merge do main uruchamia pipeline; po zielonych kontrolach obrazy są podpisywane i wdrażane kolejno na obie VM.",
            "Cloudflare: strefa, rekord dla domeny, SSL Full (strict), WAF i reguła rate limit (tools/README.md, sekcja L7).",
        ]),
        P("<i>Uwaga: zasoby OCI i Cloudflare zostały utworzone w konsoli i przez API, a ich parametry opisuje dokumentacja; "
          "repozytorium nie zawiera osobnego skryptu infrastruktury jako kodu (Terraform).</i>", body),

        # ------------------------------------------------------------- 5
        section("05", "Ataki i zabezpieczenia"),
        table(["Atak", "Obrona (warstwa)", "Wynik na produkcji"], [
            ["XSS / SQLi w adresie (?q=&lt;script&gt;, UNION SELECT)", "WAF Cloudflare", "403; zwykłe zapytanie 200"],
            ["SQLi / XSS w body API", "walidacja, zapytania parametryzowane; Suricata (WAF nie czyta body)", "401 / 400, alert z IP klienta"],
            ["Zgadywanie haseł", "rate limit Cloudflare, blokada konta, hash atrapy", "5 × 401, potem 429; konto zablokowane 15 min"],
            ["Obejście Cloudflare (curl na IP LB i VM)", "nsg-lb, nsg-app", "timeout"],
            ["Podrobiony X-Forwarded-For", "Caddy: CF-Connecting-IP, trusted_proxies", "w logu prawdziwe IP"],
            ["Przejęta sesja", "sesje po stronie serwera, strona „Sesje”", "token unieważniony natychmiast"],
            ["Podatna zależność / obraz", "SCA, Trivy, podpis cosign", "pipeline blokuje; niepodpisany obraz nie wystartuje"],
            ["Skan DAST (ZAP, 8 URL)", "nagłówki Caddy", "0 High, 1 Medium, 1 Low"],
        ], [52, 68, 54]),
        Spacer_(3),
        P("<b>Audyt i pentest (L9, 11.12.2026):</b> 10 znalezisk konfiguracji (1 wysoka), 8 z kodu, 3 ze skanu CVE, Lynis 56 i 60 na 100; "
          "pentest black box produkcji (33 endpointy): 8 znalezisk, w tym 1 krytyczne. Największe ryzyko: runner CI z prawami zbliżonymi do roota (F-01) "
          "i konta demo działające na produkcji (P-01, CVSS 9.8). Obie luki, poprawki w kodzie i F-04 wdrożono 18.12.2026 (PR #28); "
          "attack-demo.sh na produkcji: 15 PASS, 0 FAIL."),
        Spacer_(3),
        table(["ID", "Znalezisko", "Stan 18.12.2026", "Naprawa"], [
            ["P-01", "konta demo z publicznego seeda działają na produkcji", FIXED + " (→ 401)", "losowe hasła 12 kont, sesje unieważnione"],
            ["P-03", "JSON niebędący obiektem → HTTP 500", FIXED + " (→ 400)", "wspólny json_body(): typ body → 400"],
            ["P-05", "page ≈ 5e17 → HTTP 500", FIXED + " (→ 200)", "page ograniczone do 1…pages"],
            ["P-07, P-08", "głos na własne treści; hasło „abcdefghij”", FIXED, "403 dla autora; min. 12 znaków"],
            ["F-01", "runner gha w grupie docker, czyta sekrety", FIXED, "gha bez docker; sudo tylko na questlog-deploy; .env root 600"],
            ["F-04", "Neon: sslmode=require bez weryfikacji certyfikatu", FIXED, "sslmode=verify-full + systemowe CA (test MITM: odrzucone)"],
            ["Trivy 18.12", "nowe CVE: Go w binarce Caddy, busybox w Alpine", FIXED, "Caddy z Go 1.27.5; obraz frontendu FROM scratch"],
        ], [14, 62, 52, 46]),
        Spacer_(3),
        P("Pokaz ataków można powtórzyć skryptem " + code("tools/attack-demo.sh") + " (WAF, SQLi, rate limit, nagłówki, obejście Cloudflare)."),

        # ------------------------------------------------------------- 6
        section("06", "Ograniczenia, podsumowanie i podział prac"),
        *bullets([
            "JWT w localStorage (chroni CSP bez inline); limity flask-limiter w pamięci workera, twardy limit logowania w Cloudflare; Suricata tylko jako IDS; "
            "brak SIEM i weryfikacji e-maila; plan Free Cloudflare bez reguł OWASP Core.",
            "Wyjątki udokumentowane: Suricata w sieci hosta, systemd-timesyncd zamiast chrony (STIG UBTU-24-100700), dwa CVE w Caddy bez poprawki (wygasają 31.01.2027).",
        ]),
        Spacer_(3),
        table(["Osoba", "Laboratoria", "Część"], [
            ["Filip Rodziewicz", "L1, L3, L4, L5, L6", "pomysł i aplikacja, projekt architektury (z Kają), wdrożenie w OCI, CI/CD, bezpieczeństwo pipeline’u"],
            ["Wiktor Gruszczyński", "L2, L9", "implementacja aplikacji; pentest black box i skan DAST"],
            ["Kamil Sztabert", "L7, L9", "bezpieczeństwo kodu i środowiska; audyt wewnętrzny"],
            ["Kaja Kamieniecka", "L3, L8", "projekt architektury (z Filipem), hardening kontenerów, VM i OCI (CIS, STIG)"],
        ], [36, 30, 108]),
        Spacer_(3),
        P("QuestLog przeszedł drogę od pomysłu do produkcji z automatycznym, podpisanym wdrożeniem i obroną warstwową. Każdy etap zabezpieczeń "
          "zweryfikowano, a niezależny audyt wskazał krótką listę poprawek, z których część (sekcja 05) pozostaje do wykonania."),
    ]


def Spacer_(h):
    from reportlab.platypus import Spacer
    return Spacer(1, h)


if __name__ == "__main__":
    build("QuestLog_dokumentacja.pdf", "Dokumentacja projektowa", final(), pages=7)
