"""Generator prezentacji końcowej Final-Questlog.pdf (uruchom z katalogu głównego repo)."""
from reportlab.lib.colors import HexColor, white
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

W, H = 720, 405.36
INK = HexColor("#1b1535")
BG = HexColor("#f1eefb")
ACCENT = HexColor("#7c5cff")
AMBER = HexColor("#f5a524")
SLATE = HexColor("#64748b")
TEAL = HexColor("#2dd4bf")
LILAC = HexColor("#a78bfa")
EDGE = HexColor("#e2d9f7")
RED = HexColor("#e5484d")
CODE_BG = HexColor("#221b40")

S = "/System/Library/Fonts/Supplemental/"
pdfmetrics.registerFont(TTFont("B", S + "Arial Bold.ttf"))
pdfmetrics.registerFont(TTFont("R", S + "Arial.ttf"))
pdfmetrics.registerFont(TTFont("M", S + "Courier New.ttf"))

c = canvas.Canvas("Final-Questlog.pdf", pagesize=(W, H))
page = 0


def text(x, y, s, size=11, font="R", color=INK, align="l"):
    c.setFont(font, size)
    c.setFillColor(color)
    {"l": c.drawString, "c": c.drawCentredString, "r": c.drawRightString}[align](x, y, s)


def wrap(x, y, s, width, size=10, font="R", color=SLATE, leading=None):
    """Łamie tekst na szerokość width i zwraca y pod ostatnią linią."""
    leading = leading or size * 1.35
    c.setFont(font, size)
    c.setFillColor(color)
    line = ""
    for word in s.split():
        trial = f"{line} {word}".strip()
        if pdfmetrics.stringWidth(trial, font, size) > width and line:
            c.drawString(x, y, line)
            y -= leading
            line = word
        else:
            line = trial
    if line:
        c.drawString(x, y, line)
        y -= leading
    return y


def check(x, y, col, size=7):
    """Ptaszek rysowany kreskami — Arial nie ma glifu U+2713."""
    c.setStrokeColor(col)
    c.setLineWidth(2.4)
    c.setLineCap(1)
    p = c.beginPath()
    p.moveTo(x, y)
    p.lineTo(x + size * 0.42, y - size * 0.46)
    p.lineTo(x + size * 1.25, y + size * 0.62)
    c.drawPath(p, stroke=1, fill=0)


def box(x, y, w, h, fill=white, stroke=None, r=7, lw=1.2):
    c.setFillColor(fill)
    if stroke:
        c.setStrokeColor(stroke)
        c.setLineWidth(lw)
    c.roundRect(x, y, w, h, r, stroke=1 if stroke else 0, fill=1)


def slide(title, kicker=None):
    """Zaczyna jasny slajd z nagłówkiem; zwraca y, od którego rysujemy treść."""
    global page
    page += 1
    c.setFillColor(BG)
    c.rect(0, 0, W, H, stroke=0, fill=1)
    if kicker:
        text(48, H - 44, kicker.upper(), 8, "B", ACCENT)
    text(48, H - 72, title, 22, "B", INK)
    c.setStrokeColor(AMBER)
    c.setLineWidth(3)
    c.line(48, H - 84, 48 + 46, H - 84)
    text(W - 48, 26, str(page), 9, "B", LILAC, "r")
    return H - 112


def arrow(x1, y1, x2, y2, color=LILAC, lw=1.4, head=5):
    c.setStrokeColor(color)
    c.setFillColor(color)
    c.setLineWidth(lw)
    c.line(x1, y1, x2, y2)
    d = 1 if x2 > x1 else -1  # tylko poziome strzałki
    p = c.beginPath()
    p.moveTo(x2, y2)
    p.lineTo(x2 - d * head, y2 + head * 0.6)
    p.lineTo(x2 - d * head, y2 - head * 0.6)
    p.close()
    c.drawPath(p, stroke=0, fill=1)


def bullets(y, items, col, x=54, width=W - 128, size=11):
    for b in items:
        c.setFillColor(col)
        c.circle(x, y + 4, 2.6, stroke=0, fill=1)
        y = wrap(x + 10, y, b, width, size) - 7
    return y


def rows(y, items, h=48, gap=10):
    """Lista pasków nazwa + opis z ptaszkiem (jak „Wymagania” w L5)."""
    for name, how, col in items:
        box(48, y - h + 8, W - 96, h, white, EDGE)
        c.setFillColor(col)
        c.roundRect(48, y - h + 8, 5, h, 2.5, stroke=0, fill=1)
        text(68, y - 9, name, 12, "B", INK)
        wrap(68, y - 26, how, W - 160, 9.5)
        check(W - 78, y - h / 2 + 8, col)
        y -= h + gap
    return y


def cards(y, items, h=112, size=9.5):
    """Karty w jednym rzędzie: (tytuł, opis, kolor)."""
    n = len(items)
    cw = (W - 96 - (n - 1) * 14) / n
    for i, (name, desc, col) in enumerate(items):
        x = 48 + i * (cw + 14)
        box(x, y - h, cw, h + 8, white, EDGE)
        c.setFillColor(col)
        c.roundRect(x, y - h, cw, 4, 2, stroke=0, fill=1)
        text(x + 14, y - 16, name, 13, "B", col)
        wrap(x + 14, y - 36, desc, cw - 28, size)
    return y - h - 22


def code_box(x, y, w, lines, size=7.6, title=None):
    """Ciemne pole z tekstem o stałej szerokości; y = górna krawędź."""
    lh = size * 1.45
    h = len(lines) * lh + 18 + (14 if title else 0)
    box(x, y - h, w, h, CODE_BG, r=6)
    yy = y - 14
    if title:
        text(x + 12, yy, title, 7.5, "B", LILAC)
        yy -= 14
    for ln, col in lines:
        text(x + 12, yy, ln, size, "M", col)
        yy -= lh
    return y - h


def dark_page():
    global page
    page += 1
    c.setFillColor(INK)
    c.rect(0, 0, W, H, stroke=0, fill=1)



def table_rows(y, rows_, cols, rh=24, size=9.5):
    """Tabela w białej ramce: rows_ = [(kolumny..., kolor_wyniku)], cols = pozycje x kolumn."""
    box(48, y - len(rows_) * rh + 4, W - 96, len(rows_) * rh + 4, white, EDGE)
    for i, r in enumerate(rows_):
        yy = y - i * rh
        if i % 2:
            c.setFillColor(HexColor("#f7f5fd"))
            c.rect(49, yy - rh + 5, W - 98, rh, stroke=0, fill=1)
        *cells, col = r
        for j, (x, s) in enumerate(zip(cols, cells)):
            last = j == len(cells) - 1
            text(x, yy - 12, s, size, "B" if last else "R", col if last else INK)
    return y - len(rows_) * rh - 10


# Podział (zmień nazwiska tutaj i w docs/prezentacja-final.md, potem: python3 tools/deck_final.py)
FILIP, WIKTOR, KAMIL, KAJA = "Filip", "Wiktor", "Kamil", "Kaja"


def who(name, lab, mins):
    """Znacznik prezentera w prawym górnym rogu slajdu."""
    box(W - 48 - 150, H - 58, 150, 22, white, EDGE, r=11, lw=1)
    text(W - 48 - 75, H - 51, f"{name} · {lab} · {mins} min", 8.5, "B", ACCENT, "c")


def divider(num, title, sub, mins):
    """Ciemny slajd otwierający jedną z trzech części."""
    dark_page()
    text(56, 250, num, 64, "B", ACCENT)
    text(56, 196, title, 32, "B", white)
    c.setStrokeColor(AMBER)
    c.setLineWidth(3)
    c.line(56, 178, 116, 178)
    text(56, 148, sub, 12, "R", LILAC)
    text(56, 124, f"około {mins} min", 10, "B", SLATE)
    c.showPage()


# ---------------------------------------------------------------- 1. tytuł
dark_page()
c.setFillColor(ACCENT)
c.circle(W - 70, H - 60, 120, stroke=0, fill=1)
c.setFillColor(INK)
c.circle(W - 70, H - 60, 104, stroke=0, fill=1)
text(56, 232, "QuestLog", 46, "B", white)
text(56, 200, "Od pomysłu do produkcji: aplikacja, infrastruktura, ataki i zabezpieczenia.", 13, "R", LILAC)
c.setStrokeColor(AMBER)
c.setLineWidth(3)
c.line(56, 176, 56 + 60, 176)
text(56, 142, "Prezentacja końcowa: dokumentacja, system, ataki i zabezpieczenia", 13, "B", white)
text(56, 120, "Kamil Sztabert  ·  Wiktor Gruszczyński  ·  Kaja Kamieniecka  ·  Filip Rodziewicz", 10, "R", SLATE)
text(56, 102, "questlog.com.pl", 10, "B", LILAC)
c.showPage()

# ---------------------------------------------------------------- 2. plan
y = slide("Plan prezentacji", "3 części · 20 minut + pytania · każdy prezentuje swoje laboratoria")
table_rows(y, [
    ("1. Dokumentacja", "co zawiera dokument projektowy, gdzie są skrypty", "Filip", "1,5 min", ACCENT),
    ("2. System", "L1 aplikacja, L3–L4 architektura w OCI (L3 z Kają), L5–L6 CI/CD", "Filip", "6 min", ACCENT),
    ("", "L2 implementacja i uruchomienie w Dockerze", "Wiktor", "1 min", AMBER),
    ("3. Ataki i zabezpieczenia", "L7 zabezpieczenia kodu i środowiska, L9 audyt", "Kamil", "3,5 min", TEAL),
    ("", "L8 hardening (CIS, STIG)", "Kaja", "2 min", LILAC),
    ("", "L9 pentest, atak → obrona, wynik testu, pokaz na żywo", "Wiktor", "5,5 min", AMBER),
    ("", "Podsumowanie", "Filip", "0,5 min", ACCENT),
], [66, 230, 520, 586], rh=30, size=9.5)
c.showPage()

# ---------------------------------------------------------------- część 1: dokumentacja
divider("1", "Dokumentacja", "QuestLog_dokumentacja.pdf · paczka questlog-deployment.tgz · repozytorium", "1,5")
y = slide("Dokumentacja projektowa", "jeden dokument + skrypty wdrożeniowe")
who(FILIP, "dok.", "1,5")
table_rows(y, [
    ("01", "Opis aplikacji: funkcje, role, model danych", "QuestLog_dokumentacja.pdf", ACCENT),
    ("02", "Architektura ze schematami: chmura, sieć i NSG, CI/CD, model danych", "3 schematy", ACCENT),
    ("03", "Technologie, systemy i usługi bezpieczeństwa (warstwami)", "tabela", ACCENT),
    ("04", "Skrypty do deploymentu i kolejność wdrożenia od zera", "questlog-deployment.tgz", TEAL),
    ("05", "Ataki i zabezpieczenia: macierz, wyniki L9, otwarte luki", "+ tools/attack-demo.sh", AMBER),
    ("06", "Ograniczenia, podsumowanie, podział prac", "", ACCENT),
    ("Raporty", "szczegóły laboratoriów: QuestLog_raport_L5 … L9.pdf", "repo: frodz1/webowka", LILAC),
], [66, 140, 500], rh=30, size=9.2)
c.showPage()

# ---------------------------------------------------------------- część 2: system
divider("2", "System", "aplikacja · architektura w Oracle Cloud · CI/CD", "7")

# ---------------------------------------------------------------- 3. L1
y = slide("L1. Aplikacja QuestLog", "tablica znalezisk: znajdź, oceń, skomentuj")
who(FILIP, "L1", 1)
y = cards(y, [
    ("Konto", "Rejestracja i logowanie; dodawanie, głosowanie i komentowanie tylko po zalogowaniu.", ACCENT),
    ("Tablica i wpisy", "Link lub krótki tekst, opcjonalnie tag. Sortowanie: gorące, najnowsze, najlepsze.", AMBER),
    ("Głosy", "Upvote i downvote na wpisy i komentarze. Jeden głos na element, wymuszony w bazie.", TEAL),
    ("Komentarze", "Drzewo bez limitu zagnieżdżenia (parent_id), widok drzewa lub płaski.", LILAC),
], h=112, size=9.5)
bullets(y, [
    "Model danych: users, posts, comments, votes (+ sessions od L7). Stos: React, Flask, PostgreSQL.",
    "Dlaczego ten projekt: pełny cykl (formularze, CRUD, API, baza) i ciekawe wyzwania: drzewo komentarzy, unikalność głosu w SQL.",
], ACCENT, size=10)
c.showPage()

# ---------------------------------------------------------------- 4. L2
y = slide("L2. Implementacja aplikacji", "Docker Compose · 3 kontenery · jedna komenda")
who(WIKTOR, "L2", 1)
y = cards(y, [
    ("frontend", "React (Vite) serwowany przez Caddy. Jedyny port na hosta: 8080. Caddy przekazuje /api/* do backendu.", ACCENT),
    ("backend", "Flask + gunicorn, REST API, zwykły SQL (psycopg). Dostępny tylko w sieci Dockera.", AMBER),
    ("db", "PostgreSQL 16, dane w wolumenie. Tabele tworzą się przy starcie z schema.sql.", TEAL),
], h=112, size=9.5)
code_box(48, y + 4, 300, [
    ("cd tools", white), ("docker compose up -d --build", TEAL), ("# http://localhost:8080", SLATE),
    ("docker compose --profile test run --rm tests", TEAL),
], title="URUCHOMIENIE")
bullets(y - 2, [
    "Dane demo: seed.sql (12 użytkowników, 24 wpisy, wątki komentarzy).",
    "32 testy pytest na osobnej bazie questlog_test.",
    "Rejestracja, logowanie, CRUD wpisów i komentarzy, głosowanie, tagi.",
], AMBER, x=372, width=290, size=9.5)
c.showPage()

# ---------------------------------------------------------------- 5. L3
y = slide("L3. Projekt architektury", "load balancer · 2 instancje · baza zarządzana · domena z certyfikatem")
who(f"{FILIP} i {KAJA}", "L3", 1)
nodes = [("Klient", "przeglądarka", "HTTPS", SLATE), ("Cloudflare", "dodane w L7", "WAF, rate limit, DDoS", AMBER),
         ("Load balancer", "OCI, terminacja TLS", "health check co 10 s", ACCENT), ("app1 + app2", "Caddy → Flask", "AD-1 i AD-2", TEAL),
         ("Neon", "PostgreSQL", "pooler, Frankfurt", LILAC)]
bw, gap = 114, 21
for i, (a, b, d, col) in enumerate(nodes):
    x = 48 + i * (bw + gap)
    box(x, y - 108, bw, 118, white, EDGE)
    c.setFillColor(col)
    c.roundRect(x, y - 108, bw, 4, 2, stroke=0, fill=1)
    text(x + bw / 2, y - 26, a, 12, "B", INK, "c")
    text(x + bw / 2, y - 44, b, 9, "R", SLATE, "c")
    wrap(x + 10, y - 70, d, bw - 20, 9, "B", col)
    if i < len(nodes) - 1:
        arrow(x + bw + 3, y - 50, x + bw + gap - 3, y - 50)
bullets(y - 140, [
    "Wymagania: skalowanie za load balancerem, baza gotowa na skalowanie, publiczna domena, certyfikat poza serwerem aplikacji.",
    "Aplikacja bezstanowa: trzecia instancja bez zmian w kodzie. Neon: compute oddzielony od storage, region dobrany pomiarem (100 ms vs 219 ms).",
    "Awaria jednej serwerowni nie kładzie aplikacji; wykrycie awarii maszyny w ok. 30 s.",
], ACCENT, size=10)
c.showPage()

# ---------------------------------------------------------------- 6. L4
y = slide("L4. Implementacja w chmurze publicznej", "Oracle Cloud Frankfurt · Always Free · budowa krok po kroku")
who(FILIP, "L4", "1,5")
table_rows(y, [
    ("1. Sieć", "VCN 10.0.0.0/16, NSG: nsg-lb (80/443 z internetu), nsg-app (80 z nsg-lb, SSH z 1 IP)", "konsola OCI", ACCENT),
    ("2. Maszyny", "2 × VM.Standard.A1.Flex, Ubuntu 24.04, AD-1 i AD-2; Docker i klon repo przy tworzeniu", "tools/cloud-init.yaml", TEAL),
    ("3. Load balancer", "questlog-lb, backend set z health checkiem /api/health, listener 443, 80 → 301", "konsola OCI", AMBER),
    ("4. Baza", "Neon Postgres we Frankfurcie, połączenie przez pooler, sslmode=require", "DATABASE_URL", LILAC),
    ("5. Domena i TLS", "questlog.com.pl: rekord A na LB, certyfikat Let's Encrypt na load balancerze", "home.pl, LB", ACCENT),
    ("6. Aplikacja", "docker compose z obrazami; konfiguracja wariantu chmurowego", "docker-compose.cloud.yml", TEAL),
    ("7. Test", "20 żądań rozłożonych równo między app1 i app2 (logi obu kontenerów)", "curl, logi", AMBER),
], [66, 176, 540], rh=30, size=8.6)
c.showPage()

# ---------------------------------------------------------------- 7. L5
y = slide("L5. Pipeline CI/CD", "GitHub Actions · .github/workflows/ci-cd.yml")
who(FILIP, "L5", "1,5")
steps = [("Pull request", "osobna gałąź, review", SLATE), ("CI równolegle", "backend · frontend · sast\nsecrets · smoke", ACCENT),
         ("Bramka", "ruleset na main:\nwszystkie zielone", AMBER), ("Publikacja", "obrazy arm64 do GHCR\nTrivy + podpis cosign", TEAL),
         ("Deploy", "app1 → app2\nhealth check, fail-fast", LILAC)]
bw, gap = 114, 21
for i, (a, d, col) in enumerate(steps):
    x = 48 + i * (bw + gap)
    box(x, y - 84, bw, 94, white, EDGE)
    c.setFillColor(col)
    c.roundRect(x, y - 84, bw, 4, 2, stroke=0, fill=1)
    text(x + bw / 2, y - 24, a, 11.5, "B", col, "c")
    for k, ln in enumerate(d.split("\n")):
        text(x + bw / 2, y - 46 - k * 13, ln, 8.5, "R", INK, "c")
    if i < len(steps) - 1:
        arrow(x + bw + 3, y - 38, x + bw + gap - 3, y - 38)
bullets(y - 116, [
    "Obrazy budowane raz; te same, które przeszły testy, trafiają na produkcję. Rolling deploy: gdy jedna VM się aktualizuje, ruch obsługuje druga.",
    "Sekrety (DATABASE_URL, SECRET_KEY) tylko jako environment secrets z gałęzi main, zapis do .env z prawami 600.",
    "Rollback: git revert na main. Cały przebieg od merge’a do obu VM: ok. 3,5 minuty.",
], AMBER, size=10)
c.showPage()

# ---------------------------------------------------------------- 8. L6
y = slide("L6. Bezpieczeństwo w pipeline", "co znaleźliśmy i co się zmieniło")
who(FILIP, "L6", 1)
table_rows(y, [
    ("SAST · Semgrep", "Dockerfile bez USER (root), akcje po tagu", "6 → 0", TEAL),
    ("SCA · pip-audit, npm audit", "PyJWT: CVE krytyczna, obejście uwierzytelnienia", "18 → 0", TEAL),
    ("Obrazy · Trivy", "zlib1g, Caddy (golang.org/x/net)", "1 CRIT + 8 HIGH → 0", TEAL),
    ("Sekrety · Gitleaks", "cała historia gita", "0 → 0", TEAL),
    ("DAST · ZAP baseline", "brak CSP, X-Frame-Options i innych", "7 typów → WARN 0", TEAL),
    ("Podpis · cosign", "deploy weryfikuje podpis kluczem publicznym", "wymuszony", TEAL),
    ("Wyjątki", "2 CVE w Caddy bez poprawki, .trivyignore", "do 31.01.2027", AMBER),
], [66, 270, 560], rh=28, size=9.5)
c.showPage()

# ---------------------------------------------------------------- część 3: ataki i zabezpieczenia
divider("3", "Ataki i zabezpieczenia", "obrona warstwowa (L7, L8) · audyt i pentest (L9) · pokaz na żywo", "11")

# ---------------------------------------------------------------- 9. L7 kod
y = slide("L7. Zabezpieczenia w kodzie i konfiguracji", "code/backend/app, code/frontend/Caddyfile")
who(KAMIL, "L7", 1)
y = cards(y, [
    ("Konta", "Hasło 10–128 znaków, scrypt z solą. Hash atrapy dla nieznanego loginu. 5 błędów = blokada 15 min, licznik w bazie.", ACCENT),
    ("Sesje", "JWT z jti sprawdzanym w bazie przy każdym żądaniu. Wylogowanie unieważnia sesję; strona „Sesje” pokazuje IP i przeglądarkę.", TEAL),
    ("Limity", "flask-limiter: login 10/min, rejestracja 10/h, API 300/min. Body max 64 KB (Flask), 128 KB (Caddy), timeouty.", AMBER),
    ("Log", "JSON na stdout: login_failed, account_locked, session_revoked i każde 401/403/429. IP z CF-Connecting-IP.", LILAC),
], h=132, size=9)
bullets(y, [
    "Nagłówki: CSP bez inline, HSTS, X-Frame-Options DENY, nosniff, Permissions-Policy, COOP/CORP; bez nagłówka Server.",
    "TLS na każdym odcinku; APP_ENV=production nie wystartuje bez SECRET_KEY ≥ 32 znaki i bez sslmode=require.",
], ACCENT, size=10)
c.showPage()

# ---------------------------------------------------------------- 10. L7 środowisko
y = slide("L7. Zabezpieczenia środowiska", "Cloudflare, OCI, Suricata")
who(KAMIL, "L7", 1)
y = cards(y, [
    ("WAF + rate limit", "Cloudflare Managed Ruleset + reguła na <script, union select. Logowanie: >5 prób / 10 s = 429.", AMBER),
    ("Zapory OCI", "nsg-lb: 443 tylko z 15 zakresów Cloudflare. nsg-app: port 80 tylko z nsg-lb. SSH z 2 adresów.", ACCENT),
    ("Suricata (IDS)", "Na obu VM, ET Open + 4 reguły własne. Widzi body API, którego WAF nie sprawdza. Tylko alarmuje.", TEAL),
], h=132, size=9.5)
code_box(48, y + 6, W - 96, [
    ('{"event":"login_failed","ip":"84.40.239.174"}  →  {"event":"account_locked","minutes":15}', white),
    ('sid 1000001 QUESTLOG SQLi w body  ·  sid 2053468 ET WEB_SERVER UNION SELECT in HTTP Request Body', TEAL),
], size=7.6, title="PRZYKŁADOWE ŚLADY Z PRODUKCJI")
c.showPage()

# ---------------------------------------------------------------- 11. L8 standardy
y = slide("L8. Hardening: CIS i STIG", "kontenery, system VM, Oracle Cloud")
who(KAJA, "L8", 1)
table_rows(y, [
    ("Kontenery · CIS Docker 1.9.0", "bez roota, cap_drop ALL, read-only, seccomp, AppArmor", "PASS", TEAL),
    ("System · CIS Ubuntu 24.04 L1", "SSH: root i hasła wyłączone, baner, MaxAuthTries 4", "PASS po poprawce", TEAL),
    ("System · STIG V1R6", "AppArmor, root zablokowany, poprawki, restart (jądro 7.0)", "PASS po poprawce", TEAL),
    ("OCI", "IMDSv2, NSG, Security List, IAM, health check LB", "PASS", TEAL),
    ("Audyt przed → po", "root w SSH, 11 pakietów, rpcbind → 0 FAIL", "docs/lab8-wyniki", TEAL),
    ("Wyjątki", "Suricata w sieci hosta; timesyncd zamiast chrony", "uzasadnione", AMBER),
], [66, 230, 548], rh=30, size=9.5)
c.showPage()

# ---------------------------------------------------------------- 12. L8 przed i po
y = slide("L8. Co poprawiliśmy", "audyt przed i po, z kontrolą logowania")
who(KAJA, "L8", 1)
box(48, y - 120, 300, 128, white, EDGE)
text(66, y - 18, "Przed", 15, "B", SLATE)
yy = y - 44
for r in ["PermitRootLogin without-password", "11 pakietów security, stare jądro 6.17",
          "SSH: brak banera, MaxAuthTries 6, bez timeoutów", "rpcbind włączony, stare jądra na dysku"]:
    text(66, yy, "·  " + r, 10, "R", SLATE)
    yy -= 18
box(372, y - 120, 300, 128, white, TEAL, lw=1.6)
text(390, y - 18, "Po", 15, "B", TEAL)
yy = y - 44
for r in ["00-questlog-l8.conf: PermitRootLogin no", "0 pakietów, jądro 7.0 (REBOOT: PASS)",
          "01-questlog-cis.conf: CIS 5.1.x", "rpcbind zamaskowany, czyszczenie APT"]:
    text(390, yy, "·  " + r, 10, "R", INK)
    yy -= 18
bullets(y - 148, [
    "Skrypt tools/audit-vm.sh (tylko odczyt) uruchamiany przez SSH na app1 i app2; wyniki w docs/lab8-wyniki.",
    "Restart po kolei (app2, potem app1): load balancer cały czas miał sprawny serwer, strona działała.",
], TEAL, size=10)
c.showPage()

# ---------------------------------------------------------------- 13. L9 audyt
y = slide("L9. Audyt wewnętrzny", "11.12.2026 · SSH, Lynis, przegląd kodu, skan CVE")
who(KAMIL, "L9", "1,5")
y = cards(y, [
    ("10", "znalezisk konfiguracji (F): 1 wysoka, 3 średnie, 4 niskie, 2 info.", ACCENT),
    ("11", "znalezisk z kodu (A: 8) i zależności (C: 3). Najwyżej: średnia.", TEAL),
    ("56 / 60", "indeks utwardzenia Lynis 3.0.9 na app1 i app2 (na 100).", AMBER),
], h=96, size=9.5)
table_rows(y + 4, [
    ("F-01 · wysoka", "runner CI (gha) w grupie docker ≈ root, czyta sekrety produkcyjne", "NAPRAWIONE 18.12", TEAL),
    ("F-04 · średnia", "Neon: brak weryfikacji certyfikatu (MITM)", "NAPRAWIONE 18.12", TEAL),
    ("F-02 · średnia", "kontenery: dostęp do IMDS i pełny egress", "DOCKER-USER, egress", AMBER),
], [66, 150, 548], rh=26, size=8.6)
c.showPage()

# ---------------------------------------------------------------- 14. L9 pentest
y = slide("L9. Pentest produkcji (black box)", "11.12.2026 · 33 endpointy · skan ZAP 2.17.1: 0 High")
who(WIKTOR, "L9", "1,5")
table_rows(y, [
    ("P-01 · krytyczna", "konta demo z publicznego repo (ada / Ada!2026) działają na produkcji. CVSS 9.8", "NAPRAWIONE", TEAL),
    ("P-02 · średnia", "rejestracja bez weryfikacji e-maila", "link weryfikacyjny", AMBER),
    ("P-03, P-05 · niska", "JSON nie-obiekt i page ≈ 5e17 dają HTTP 500", "NAPRAWIONE", TEAL),
    ("P-04, P-06 · niska", "limity w pamięci workera; blokada konta = DoS i enumeracja", "limity w Redisie", AMBER),
    ("P-07, P-08 · niska", "głos na własne treści; hasło „abcdefghij” przyjęte", "NAPRAWIONE", TEAL),
    ("ZAP · Medium / Low", "Proxy Disclosure (TRACE/OPTIONS), brak COEP", "metody, nagłówek", AMBER),
], [66, 172, 548], rh=30, size=8.8)
c.showPage()

# ---------------------------------------------------------------- 15. atak → obrona
y = slide("Atak → obrona → wynik", "testy z zewnątrz na produkcji")
who(WIKTOR, "ataki", 1)
table_rows(y, [
    ("?q=<script>, UNION SELECT", "WAF Cloudflare", "403 (zwykłe zapytanie: 200)", TEAL),
    ("6 × logowanie w 10 s", "rate limit Cloudflare + blokada konta", "5 × 401, potem 429", TEAL),
    ("SQLi / XSS w body API", "walidacja + zapytania parametryzowane; Suricata", "401 / 400 + alert", TEAL),
    ("curl prosto na IP LB i VM", "nsg-lb, nsg-app", "timeout", TEAL),
    ("Podrobiony X-Forwarded-For", "Caddy: CF-Connecting-IP", "w logu prawdziwe IP", TEAL),
    ("Podatna biblioteka / obraz", "SCA, Trivy, cosign", "pipeline blokuje", TEAL),
    ("Konta demo, JSON, page (L9)", "poprawki po pentestcie (PR #28)", "401 / 400 / 200", TEAL),
], [66, 262, 540], rh=28, size=9.5)
c.showPage()

# ---------------------------------------------------------------- wynik testu
y = slide("Wynik ataków na produkcji", "bash tools/attack-demo.sh · 18.12.2026 po poprawkach L9 · PASS = obrona zadziałała")
who(WIKTOR, "ataki", 1)
G, R_ = TEAL, HexColor("#ff8a8e")
code_box(48, y + 6, W - 96, [
    ("-- WAF (Cloudflare)", LILAC),
    ("PASS zwykłe zapytanie                     200", G),
    ("PASS XSS w adresie ?q=<script>            403", G),
    ("PASS SQLi w adresie UNION SELECT          403", G),
    ("-- Aplikacja", LILAC),
    ("PASS SQLi w body logowania                401", G),
    ("PASS profil bez tokenu                    401", G),
    ("PASS konto demo ada / Ada!2026 (P-01)     401  (przed poprawką: 200)", G),
    ("PASS JSON niebędący obiektem (P-03)       400  (przed poprawką: 500)", G),
    ("PASS page=999999999999999999 (P-05)       200  (przed poprawką: 500)", G),
    ("-- Rate limit logowania: 401 401 401 401 429 429 429      PASS", G),
    ("-- Nagłówki: CSP, HSTS, X-Frame-Options, nosniff          PASS", G),
    ("-- curl prosto na IP load balancera (http, https): timeout PASS", G),
    ("", white),
    ("Razem: PASS=15 FAIL=0   (rano, przed poprawkami: PASS=12 FAIL=3)", white),
], size=8.4, title="WYNIK (SKRÓCONY)")
c.showPage()

# ---------------------------------------------------------------- 16. pokaz
y = slide("Pokaz na żywo", "kolejność, ok. 2 minuty · tools/attack-demo.sh")
who(WIKTOR, "pokaz", 2)
rows(y, [
    ("1. WAF", "questlog.com.pl/?q=<script> w przeglądarce → 403 od Cloudflare; zwykła strona → 200", AMBER),
    ("2. Skrypt ataków", "bash tools/attack-demo.sh → SQLi 401, serie 401 → 429, nagłówki, timeout na IP load balancera", ACCENT),
    ("3. Sesje", "logowanie w dwóch przeglądarkach → „Sesje” → wyloguj drugą: jej token przestaje działać", TEAL),
    ("4. Luki z pentestu", "P-01, P-03, P-05 w skrypcie: rano FAIL, po poprawkach PASS (pokazać różnicę)", TEAL),
], h=52, gap=10)
c.showPage()

# ---------------------------------------------------------------- 17. wnioski
y = slide("Podsumowanie", "co działa, a co zostało")
who(FILIP, "wnioski", "0,5")
box(48, y - 128, 300, 136, white, TEAL, lw=1.6)
text(66, y - 18, "Zrobione", 15, "B", TEAL)
yy = y - 44
for r in ["obrona warstwowa: kod, aplikacja, brzeg, sieć, host", "podpisane obrazy i automatyczny rolling deploy",
          "CIS / STIG zmierzone przed i po", "audyt i pentest, luki naprawione (15/15)"]:
    text(66, yy, "·  " + r, 9.8, "R", INK)
    yy -= 19
box(372, y - 128, 300, 136, white, AMBER, lw=1.6)
text(390, y - 18, "Do zrobienia", 15, "B", AMBER)
yy = y - 44
for r in ["F-02: egress i IMDS z kontenerów", "P-02: weryfikacja e-maila",
          "P-04, P-06: limity w Redisie", "runnery efemeryczne, review od 2. osoby"]:
    text(390, yy, "·  " + r, 9.8, "R", INK)
    yy -= 19
bullets(y - 152, [
    "Bezpieczeństwo to proces: każdy skan znalazł coś nowego, a pipeline pilnuje, żeby poprawki nie wracały.",
], ACCENT, size=10.5)
c.showPage()

# ---------------------------------------------------------------- 18. podziękowanie
dark_page()
c.setFillColor(ACCENT)
c.circle(80, 70, 120, stroke=0, fill=1)
c.setFillColor(INK)
c.circle(80, 70, 104, stroke=0, fill=1)
text(W - 56, 212, "Dziękujemy za uwagę", 38, "B", white, "r")
c.setStrokeColor(AMBER)
c.setLineWidth(3)
c.line(W - 56 - 60, 190, W - 56, 190)
text(W - 56, 158, "questlog.com.pl  ·  github.com/frodz1/webowka", 14, "B", LILAC, "r")
text(W - 56, 136, "QuestLog  ·  prezentacja końcowa", 10, "R", SLATE, "r")
c.showPage()

c.save()
print("gotowe")
