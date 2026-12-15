"""Generator prezentacji Lab8-Questlog.pdf (format i paleta jak w Lab7-Questlog.pdf)."""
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

c = canvas.Canvas("Lab8-Questlog.pdf", pagesize=(W, H))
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


# ---------------------------------------------------------------- 1. tytuł
dark_page()
c.setFillColor(ACCENT)
c.circle(W - 70, H - 60, 120, stroke=0, fill=1)
c.setFillColor(INK)
c.circle(W - 70, H - 60, 104, stroke=0, fill=1)
text(56, 232, "QuestLog", 46, "B", white)
text(56, 200, "Konfiguracja komponentów według CIS, STIG i zaleceń producentów.", 13, "R", LILAC)
c.setStrokeColor(AMBER)
c.setLineWidth(3)
c.line(56, 176, 56 + 60, 176)
text(56, 142, "L8. Zabezpieczenia infrastruktury (hardening)", 13, "B", white)
text(56, 120, "Docker  ·  Ubuntu 24.04  ·  OCI  ·  Cloudflare  ·  app1 + app2", 10, "R", SLATE)
c.showPage()

# ------------------------------------------------- 2. wymagania
y = slide("Wymagania zadania", "standardy konfiguracji komponentów")
rows(y, [
    ("CIS", "CIS Docker Benchmark 1.9.0 dla kontenerów, CIS Ubuntu Linux 24.04 LTS 1.0.0 (Level 1 – Server) "
     "dla systemu VM", ACCENT),
    ("STIG", "DISA Canonical Ubuntu 24.04 LTS STIG V1R6 (05.2026). Dla Docker Engine CE nie ma STIG, więc kontenery "
     "oceniamy według CIS", TEAL),
    ("Dobre praktyki", "Sekrety poza obrazem i szablonem, .dockerignore, Trivy, kontrola hardeningu w CI, limity "
     "zasobów i rotacja logów", AMBER),
    ("Zalecenia producenta", "Oracle (sieć, IMDSv2, IAM), Docker, OpenSSH, Ubuntu Security, cloud-init, zakresy IP "
     "Cloudflare", LILAC),
], h=50)
c.showPage()

# ------------------------------------------------- 3. jak sprawdzamy
y = slide("Jak sprawdzamy", "tools/audit-vm.sh  ·  tylko odczyt")
bullets(y, [
    "Skrypt uruchamiany przez SSH na app1 i app2, bez zapisywania go na serwerze: ssh vm 'sudo sh -s' < audit-vm.sh.",
    "Każda linia: punkt, wynik (PASS, FAIL, MANUAL, NOT_CHECKED), oczekiwanie, odczyt i źródło (CIS, STIG, producent).",
    "Wersja systemu i Dockera z linii SYSTEM i DOCKER_ACCESS wyznacza, który benchmark stosujemy.",
    "Panel Oracle odczytany przez OCI CLI: instancje, load balancer, NSG, Security Lists, polityki IAM.",
], ACCENT, width=300, size=9.5)
code_box(392, y + 8, 280, [
    ("SYSTEM        | PASS   | ubuntu 24.04", white),
    ("              |        | aarch64", white),
    ("DOCKER_ACCESS | PASS   | 29.1.3", white),
    ("ENV_MODE      | PASS   | 600", TEAL),
    ("DOCKER_LSM    | PASS   | apparmor", TEAL),
    ("TIME          | PASS   | yes", TEAL),
    ("SSH_ROOT      | MANUAL | without-password", AMBER),
    ("APT_SECURITY  | FAIL   | 11 pakietów", RED),
    ("REBOOT        | FAIL   | jądro 6.17 → 7.0", RED),
], title="AUDYT APP1, 2.12.2026 (PRZED POPRAWKAMI)")
c.showPage()

# ------------------------------------------------- 4. kontenery
y = slide("Kontenery: CIS Docker 1.9.0", "lokalnie i na obu VM")
y = cards(y, [
    ("Bez roota", "4.1: Caddy jako caddy (UID 10001, port 8080 w kontenerze), Gunicorn jako app (UID 999).", ACCENT),
    ("Bez uprawnień", "5.4, 5.26: cap_drop ALL i no-new-privileges. Odczyt: CapEff 0, NoNewPrivs 1.", AMBER),
    ("Tylko odczyt", "5.13: główny system plików read-only, zapis tylko w tmpfs (/tmp, /data, /config).", TEAL),
    ("Limity", "5.11, 5.29: 384 / 128 MiB, 128 procesów; logi 3 × 10 MB. Seccomp 2, AppArmor docker-default.", LILAC),
], h=118, size=9)
bullets(y, [
    "Backend nie publikuje portu, docker.sock nie jest montowany, w grupie docker jest tylko runner gha.",
    "Wyjątek: Suricata potrzebuje sieci hosta i NET_RAW/NET_ADMIN, żeby czytać ruch z karty VM.",
], ACCENT, size=10)
c.showPage()

# ------------------------------------------------- 5. system VM
y = slide("System VM: CIS Ubuntu 24.04 i STIG", "app1 i app2, po poprawkach i restarcie 2.12.2026")
table_rows(y, [
    ("CIS 5.1.19–22 · UBTU-24-300031", "root i hasła w SSH wyłączone", "PASS po poprawce", TEAL),
    ("UBTU-24-400110", "hasło roota zablokowane", "PASS", TEAL),
    ("CIS 1.2.2.1", "poprawki security zainstalowane", "PASS po poprawce", TEAL),
    ("CIS 1.2.2.1 (restart)", "obie VM na jądrze 7.0.0-1017", "PASS po restarcie", TEAL),
    ("CIS 1.3.1.1 · UBTU-24-100510", "AppArmor aktywny", "PASS", TEAL),
    ("UBTU-24-100310", "iptables zamiast ufw: wejście 22, 80", "PASS", TEAL),
    ("CIS 2.3.1.1 · UBTU-24-100700", "timesyncd zamiast chrony", "wyjątek STIG", AMBER),
    ("CIS 5.1.1, 5.1.5, 5.1.7, 5.1.13…", "baner, timeouty, MaxAuthTries 4", "PASS po poprawce", TEAL),
    ("CIS 2.1.12 · UBTU-24-700320", "rpcbind wyłączony, stare jądra usuwane", "PASS po poprawce", TEAL),
], [66, 290, 540], rh=26, size=9.5)
c.showPage()

# ------------------------------------------------- 6. poprawki
y = slide("Co poprawiliśmy", "przed i po, z kontrolą logowania")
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
    "SSH: sshd -t, odczyt sshd -T -C, przeładowanie i nowe logowanie kluczem przy otwartej sesji zapasowej.",
    "Restart po kolei (app2, potem app1); load balancer cały czas miał sprawny serwer, strona działała.",
], TEAL, size=10)
c.showPage()

# ------------------------------------------------- 7. OCI i Cloudflare
y = slide("Oracle Cloud i Cloudflare", "odczyt OCI CLI, 2.12.2026")
table_rows(y, [
    ("IMDS", "obie instancje tylko IMDSv2", "PASS", TEAL),
    ("Load balancer", "oba serwery OK, kontrola /api/health", "PASS", TEAL),
    ("Listener 443", "TLS 1.2/1.3, cert Cloudflare Origin CA", "PASS", TEAL),
    ("nsg-lb", "443 tylko z 15 zakresów Cloudflare (aktualne)", "PASS", TEAL),
    ("nsg-app", "port 80 tylko z nsg-lb", "PASS", TEAL),
    ("Security List", "SSH tylko z 2 adresów /32", "PASS", TEAL),
    ("IAM", "1 polityka, grupa Administrators (1 osoba)", "PASS", TEAL),
    ("Obejście Cloudflare", "curl na IP LB i VM: timeout", "PASS", TEAL),
], [66, 220, 560], rh=26, size=10)
c.showPage()

# ------------------------------------------------- 8. dalej
y = slide("Wyjątki i weryfikacja", "stan po zmianach, 2.12.2026")
cards(y, [
    ("Z zewnątrz", "Strona i API 200, profil bez logowania 401, WAF 403, wejście prosto na LB i VM: timeout.", TEAL),
    ("Audyt po", "Obie VM: brak FAIL. MANUAL tylko tam, gdzie ocenia człowiek (reguły SSH Match, porty, grupa docker).",
     ACCENT),
    ("Wyjątki", "Suricata w sieci hosta; systemd-timesyncd zamiast chrony (STIG UBTU-24-100700). Uzasadnione i "
     "zapisane.", AMBER),
    ("nsg-app", "Usunięta martwa reguła SSH z adresem prywatnym. Zostały tylko port 80 z nsg-lb i ruch wychodzący.", LILAC),
], h=150, size=9.5)
c.showPage()

# ------------------------------------------------- 9. demo
y = slide("Pokaz na żywo", "kolejność")
rows(y, [
    ("1. Kontenery", "docker inspect i /proc/1/status na VM: użytkownik, read-only, CapEff 0, Seccomp 2", ACCENT),
    ("2. Audyt", "ssh app1 'sudo sh -s' < tools/audit-vm.sh → linie SYSTEM, SSH_ROOT, APT_SECURITY, REBOOT", AMBER),
    ("3. Przed i po", "docs/lab8-wyniki: app1-audyt-przed.txt i app1-audyt-po.txt", TEAL),
    ("4. Sieć", "curl prosto na IP LB → timeout; reguły nsg-lb vs cloudflare.com/ips-v4", RED),
], h=48, gap=8)
c.showPage()

# ------------------------------------------------- 10. podziękowanie
dark_page()
c.setFillColor(ACCENT)
c.circle(80, 70, 120, stroke=0, fill=1)
c.setFillColor(INK)
c.circle(80, 70, 104, stroke=0, fill=1)
text(W - 56, 212, "Dziękuję za uwagę", 38, "B", white, "r")
c.setStrokeColor(AMBER)
c.setLineWidth(3)
c.line(W - 56 - 60, 190, W - 56, 190)
text(W - 56, 158, "questlog.com.pl", 14, "B", LILAC, "r")
text(W - 56, 136, "QuestLog  ·  L8. Zabezpieczenia infrastruktury", 10, "R", SLATE, "r")
c.showPage()

c.save()
print("gotowe")
