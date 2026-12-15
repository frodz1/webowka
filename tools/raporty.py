"""Generator raportów projektowych QuestLog (L1, L5, L6, L7, L8), każdy na 2 strony A4.

Uruchom z katalogu głównego repo: python3 tools/raporty.py
"""
import os
import shutil

from reportlab.lib.colors import HexColor, white
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

if os.path.isdir("/System/Library/Fonts/Supplemental/"):
    S = "/System/Library/Fonts/Supplemental/"
    FONTS = {"R": "Arial.ttf", "B": "Arial Bold.ttf", "I": "Arial Italic.ttf", "G": "Georgia Bold.ttf",
             "GI": "Georgia Italic.ttf", "M": "Courier New.ttf"}
else:
    S = "C:/Windows/Fonts/"
    FONTS = {"R": "arial.ttf", "B": "arialbd.ttf", "I": "ariali.ttf", "G": "georgiab.ttf",
             "GI": "georgiai.ttf", "M": "cour.ttf"}
for name, f in FONTS.items():
    pdfmetrics.registerFont(TTFont(name, f"{S}{f}"))
pdfmetrics.registerFontFamily("R", normal="R", bold="B", italic="I", boldItalic="B")

INK, GREY, GOLD = HexColor("#1b2230"), HexColor("#6b7280"), HexColor("#8a6d1f")
HEAD, ZEBRA, RULE = HexColor("#1e2533"), HexColor("#f4f1ea"), HexColor("#d6d3cc")
SEV = {"CRITICAL": "#b42318", "HIGH": "#c4560c", "MODERATE": "#a16207", "WARN": "#a16207",
       "ERROR": "#b42318", "WARNING": "#a16207", "OK": "#15803d"}
TEAM = "Kamil Sztabert · Wiktor Gruszczyński · Kaja Kamieniecka · Filip Rodziewicz"

body = ParagraphStyle("b", fontName="R", fontSize=9, leading=12.2, textColor=INK)
small = ParagraphStyle("s", parent=body, fontSize=7.9, leading=10)
cellh = ParagraphStyle("h", parent=small, fontName="B", textColor=white)
bullet = ParagraphStyle("u", parent=body, leftIndent=12, bulletIndent=0, spaceAfter=1.5)


def code(s):
    return f'<font name="M" size="8.2">{s}</font>'


def sev(s):
    return f'<font name="B" color="{SEV[s]}">{s}</font>'


def P(s, st=body):
    return Paragraph(s, st)


def section(no, title):
    return P(f'<font name="R" size="9.5" color="#8a6d1f">{no}</font>&nbsp;&nbsp;<font name="G" size="14.5">{title}</font>',
             ParagraphStyle("x", parent=body, leading=19, spaceBefore=7, spaceAfter=3, keepWithNext=1))


def sub(title):
    return P(f"<b>{title}</b>", ParagraphStyle("y", parent=body, spaceBefore=4, spaceAfter=2, keepWithNext=1))


def bullets(items):
    return [Paragraph(i, bullet, bulletText="■") for i in items]


def table(head, rows, widths):
    data = ([[P(h, cellh) for h in head]] if head else []) + [[P(c, small) if isinstance(c, str) else c for c in r] for r in rows]
    t = Table(data, colWidths=[w * mm for w in widths], repeatRows=1 if head else 0)
    st = [("VALIGN", (0, 0), (-1, -1), "TOP"), ("TOPPADDING", (0, 0), (-1, -1), 3),
          ("BOTTOMPADDING", (0, 0), (-1, -1), 3), ("LINEBELOW", (0, 0), (-1, -1), 0.5, RULE)]
    if head:
        st.append(("BACKGROUND", (0, 0), (-1, 0), HEAD))
    st += [("BACKGROUND", (0, i), (-1, i), ZEBRA) for i in range(1 + bool(head), len(data), 2)]
    t.setStyle(TableStyle(st))
    return t


def header(subtitle, rows):
    info = Table([[P(f"<b>{k}</b>", small), P(v, small)] for k, v in rows], colWidths=[28 * mm, 146 * mm])
    info.setStyle(TableStyle([("LINEBELOW", (0, 0), (-1, -1), 0.5, RULE), ("LINEABOVE", (0, 0), (-1, 0), 0.5, RULE),
                              ("TOPPADDING", (0, 0), (-1, -1), 2.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5)]))
    return [P('<font name="G" size="30">QuestLog</font>', ParagraphStyle("t", parent=body, leading=34)),
            P(f'<font name="GI" size="12.5" color="#6b7280">{subtitle}</font>',
              ParagraphStyle("st", parent=body, leading=16, spaceAfter=6)),
            info]


def build(path, label, story, pages=2):
    def frame(c, doc):
        c.saveState()
        c.setStrokeColor(RULE)
        c.setLineWidth(0.5)
        c.line(18 * mm, 284 * mm, 192 * mm, 284 * mm)
        c.line(18 * mm, 13 * mm, 192 * mm, 13 * mm)
        c.setFont("B", 7.5)
        c.setFillColor(GOLD)
        c.drawString(18 * mm, 286 * mm, "RAPORT PROJEKTOWY")
        c.setFont("R", 7.5)
        c.setFillColor(GREY)
        c.drawRightString(192 * mm, 286 * mm, label)
        c.drawString(18 * mm, 9.5 * mm, f"QuestLog — raport {label}")
        c.drawRightString(192 * mm, 9.5 * mm, str(doc.page))
        c.restoreState()

    doc = SimpleDocTemplate(path, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=18 * mm,
                            bottomMargin=18 * mm, title=f"QuestLog — raport {label}", author="QuestLog")
    doc.build(story, onFirstPage=frame, onLaterPages=frame)
    assert doc.page <= pages, f"{path}: {doc.page} stron (limit {pages})"


# --------------------------------------------------------------------------- L1
def l1():
    return [
        *header("Znajdź. Oceń. Skomentuj. — lekki serwis społecznościowy typu link-aggregator z głosowaniem na "
                "treści i drzewiastymi komentarzami", [
                    ("Raport", "L1 · Wybór aplikacji do implementacji"),
                    ("Przygotowano", "16 października 2026 · wersja robocza 1.0")]),

        section("01", "Czym jest QuestLog"),
        P("QuestLog to lekki serwis społecznościowy typu link-aggregator, zbudowany wokół trzech prostych mechanizmów: "
          "zgłaszania znalezisk, głosowania na nie oraz prowadzenia dyskusji w komentarzach. Projekt łączy najważniejsze "
          "elementy aplikacji webowej z kontem użytkownika — od rejestracji, przez tablicę treści, po system ocen i "
          "wielopoziomową dyskusję."),
        *bullets([
            "<b>Tablica znalezisk.</b> Użytkownicy wrzucają ciekawe linki i krótkie teksty na wspólną listę.",
            "<b>Głosy decydują.</b> Społeczność ocenia treści głosami w górę i w dół, wynosząc najlepsze wpisy na szczyt.",
            "<b>Dyskusja pod każdym wpisem.</b> Komentarze w formie drzewka, z nieograniczoną liczbą poziomów odpowiedzi.",
        ]),
        Spacer(1, 3),
        table(None, [[[P(n, ParagraphStyle("k", parent=body, fontName="G", fontSize=15, leading=17)), P(t, small)]
                      for n, t in [("3", "warstwy architektury: React, Flask, PostgreSQL"),
                                   ("4", "tabele w bazie: użytkownicy, wpisy, komentarze, głosy"),
                                   ("∞", "poziomów zagnieżdżenia odpowiedzi w komentarzach")]]], [58, 58, 58]),

        section("02", "Jak to działa"),
        table(["Krok", "Opis"], [
            ["<b>01 Konto</b>", "Użytkownik zakłada konto i loguje się — dodawanie wpisów, głosowanie i komentowanie "
             "wymagają zalogowania."],
            ["<b>02 Tablica</b>", "Przegląda tablicę znalezisk sortowaną według: gorące, najnowsze albo najlepsze."],
            ["<b>03 Dodawanie</b>", "Dodaje nowy wpis — link lub krótki tekst, opcjonalnie z tagiem tematycznym."],
            ["<b>04 Głosowanie</b>", "Oddaje głos (upvote albo downvote), a wynik aktualizuje się natychmiast."],
            ["<b>05 Komentarze</b>", "Dołącza do dyskusji — odpowiedzi układają się w drzewko pod znaleziskiem."],
        ], [32, 142]),

        section("03", "Funkcjonalności"),
        table(["Obszar", "Zakres"], [
            ["<b>Konto</b>", "Rejestracja i logowanie; dodawanie, głosowanie i komentowanie tylko po zalogowaniu."],
            ["<b>Tablica</b>", "Sortowanie wpisów: gorące, najnowsze, najlepsze."],
            ["<b>Nowy wpis</b>", "Tytuł, link lub krótki tekst, opcjonalnie tag tematyczny."],
            ["<b>Głosowanie</b>", "Upvote i downvote zarówno na wpisy, jak i na komentarze."],
            ["<b>Komentarze</b>", "Drzewiaste odpowiedzi z opcją przełączenia na widok płaski."],
            ["<b>Moje treści</b>", "Edycja i usuwanie własnych wpisów oraz komentarzy."],
        ], [32, 142]),

        section("04", "Komentarze drzewiaste"),
        P("Wyzwaniem projektu jest struktura komentarzy w formie drzewa, w której każda odpowiedź może mieć kolejne "
          f"odpowiedzi bez ograniczenia głębokości. Każdy komentarz ma pole {code('parent_id')}: puste oznacza komentarz "
          "główny, wypełnione wskazuje komentarz nadrzędny."),
        Spacer(1, 3),
        table(["Komentarz", "parent_id"], [
            ["Komentarz A", "brak"], ["&nbsp;&nbsp;&nbsp;→ Odpowiedź A1", "A"],
            ["&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;→ Odpowiedź A1a", "A1"], ["Komentarz B", "brak"],
        ], [87, 87]),

        section("05", "Technologie"),
        table(["React — front-end", "Python + Flask — back-end", "PostgreSQL — baza w kontenerze Docker"], [
            ["Komponenty: tablica, wpis, drzewo komentarzy, formularze.", "Prosty REST API i logika głosowania.",
             "Jedno polecenie na start, zapytania w zwykłym SQL."],
        ], [58, 58, 58]),

        section("06", "Model danych"),
        table(["User", "Post", "Comment", "Vote"], [
            ["id, username, email, password_hash, created_at", "id, title, url, body, author_id, created_at",
             "id, post_id, author_id, parent_id, body, created_at", "id, user_id, post_id lub comment_id, "
             "value (+1 / −1)"],
        ], [43.5, 43.5, 43.5, 43.5]),
        Spacer(1, 3),
        P("Kluczowe jest ograniczenie na poziomie bazy danych: jeden użytkownik może oddać tylko jeden głos na dany "
          "element (wpis lub komentarz), co gwarantuje spójność wyników głosowania."),

        section("07", "Kod na GitHubie"),
        *bullets([
            "<b>Historia zmian</b> — można wrócić do każdej wcześniejszej wersji kodu.",
            "<b>Praca w zespole</b> — osobne branche i pull requesty dla poszczególnych funkcjonalności.",
            "<b>Kopia zapasowa</b> w chmurze; <b>portfolio</b> — projekt widoczny na profilu.",
        ]),

        section("08", "Dlaczego ten projekt"),
        *bullets([
            "<b>Pełny cykl wytwarzania:</b> logowanie, formularze, CRUD, API i baza danych — komplet elementów typowej "
            "aplikacji webowej.",
            "<b>Ciekawe wyzwania techniczne:</b> drzewo komentarzy i unikalność głosu na poziomie SQL.",
            "<b>Łatwa rozbudowa:</b> zakres prac można dopasować do dostępnego czasu.",
        ]),
        Spacer(1, 2),
        P("<b>Kierunki rozwoju (na później):</b> system punktów XP i poziomów użytkowników, kategorie tematyczne wpisów "
          "oraz wyszukiwarka działająca po tagach."),
    ]


# --------------------------------------------------------------------------- L5
def l5():
    return [
        *header("Proces CI/CD w GitHub Actions: ciągła integracja i ciągłe wdrażanie", [
            ("Zespół", TEAM),
            ("Repozytorium", f"github.com/frodz1/webowka (workflow: {code('.github/workflows/ci-cd.yml')})"),
            ("Produkcja", "https://questlog.com.pl — dwie instancje OCI za load balancerem, baza Neon Postgres (L3)"),
            ("Data", "6 listopada 2026 · wersja 1.0 · stan na dzień sporządzenia raportu")]),

        section("01", "Cel i zakres"),
        P("Celem było wdrożenie procesu CI/CD dla aplikacji QuestLog (React, Flask, PostgreSQL), w którym każda zmiana "
          "jest weryfikowana automatycznie, a po zatwierdzeniu trafia na produkcję bez ręcznych kroków na serwerach. "
          "Całość działa na GitHubie (repozytorium, Actions, sekrety, reguły ochrony) i obejmuje infrastrukturę z L3. "
          "Czasy w sekcji 03 pochodzą z rzeczywistych przebiegów pipeline’u."),

        section("02", "Przebieg procesu"),
        table(None, [["<b>Pull request</b><br/>push do main", "<b>CI</b> (GitHub, równolegle)<br/>backend · frontend · "
                      "smoke", "<b>Bramka</b><br/>main + 3× zielone", "<b>CD</b> (self-hosted, OCI)<br/>deploy app1 → "
                      "deploy app2, health check, fail-fast"]], [36, 46, 34, 58]),
        Spacer(1, 3),
        P("Zmiana trafia na osobną gałąź i do pull requesta, gdzie uruchamiają się trzy niezależne kontrole; merge do "
          "main jest możliwy dopiero po ich pozytywnym wyniku. Po merge’u ten sam kod jest wdrażany kolejno na obie "
          "instancje. Na pull requestach job deploy jest pomijany."),

        section("03", "Integracja ciągła (CI)"),
        table(["Job", "Środowisko", "Co weryfikuje", "Czas"], [
            ["<b>backend</b>", "ubuntu-latest, PostgreSQL 16 (kontener usługi)",
             f"11 testów API (pytest) na osobnej bazie {code('questlog_test')}", "22–27 s"],
            ["<b>frontend</b>", "ubuntu-latest, Node 22", f"{code('npm ci')} (wersje z lockfile) i {code('vite build')}",
             "9–17 s"],
            ["<b>smoke</b>", "ubuntu-24.04-arm (arm64), Docker Compose", f"budowa obrazów, start stosu, "
             f"{code('GET /api/health')} przez Caddy; na main push przetestowanych obrazów do GHCR", "—"],
        ], [20, 46, 92, 16]),
        Spacer(1, 3),
        *bullets([
            "Joby działają równolegle, zależności pip i npm są buforowane; nowy commit w PR anuluje poprzedni przebieg.",
            "Obrazy ze smoke testu są tymi samymi, które trafiają na produkcję — po zielonym teście na main są "
            "wypychane do rejestru bez ponownego budowania.",
            "Dane bazy w jobie backend są jednorazowe: kontener istnieje tylko na czas testu.",
        ]),

        section("04", "Ciągłe wdrażanie (CD)"),
        P(f"Job {code('deploy')} rusza tylko po pushu do main i tylko gdy backend, frontend i smoke zakończyły się "
          "sukcesem. Wykonują go self-hosted runnery na obu instancjach OCI (etykiety app1, app2), jako usługi systemd "
          "na koncie bez sudo."),
        *bullets([
            f"<b>Rolling deploy:</b> macierz {code('host: [app1, app2]')} z {code('max-parallel: 1')} — gdy jedna maszyna "
            "jest aktualizowana, ruch obsługuje druga. <b>Fail-fast:</b> błąd na app1 zatrzymuje proces, app2 zostaje "
            "na działającej wersji.",
            f"<b>Kroki:</b> {code('git reset --hard')} do commita z CI, zapis sekretów i tagu obrazu, "
            f"{code('docker compose pull')} i {code('up -d')}, health check (30 prób co 2 s), sprzątanie obrazów.",
            "<b>Self-hosted runner:</b> reguła sieciowa z L3 dopuszcza SSH z jednego IP; runner łączy się z GitHubem "
            "wychodząco, więc nie otwieramy portów.",
            "<b>Rejestr:</b> obrazy budowane raz (arm64), publikowane do GHCR z tagiem SHA commita tylko z main; maszyny "
            "je pobierają tokenem joba. <b>Rollback:</b> git revert na main — pipeline wdraża poprzednią wersję.",
            "<b>Kolejka:</b> wdrożenia na tę samą maszynę nie nakładają się i nie są przerywane.",
        ]),

        section("05", "Zarządzanie sekretami"),
        *bullets([
            f"{code('DATABASE_URL')} i {code('SECRET_KEY')} to environment secrets środowiska production — dostępne "
            "tylko dla jobu deploy z gałęzi main, nie trafiają do przebiegów PR z forków.",
            f"Przy wdrożeniu zapisywane do {code('/opt/questlog/tools/.env')} (prawa 600), atomowo; pusty sekret "
            "przerywa wdrożenie. Jeden SECRET_KEY na obu instancjach (warunek poprawności JWT).",
            f"Rotacja: {code('gh secret set SECRET_KEY --env production')} i ponowne wdrożenie.",
            "W repozytorium i historii gita nie ma poświadczeń produkcyjnych; .env, .env.local i .neon są ignorowane. "
            "Usunięto też stare kopie sekretów z maszyn.",
        ]),

        section("06", "Kontrola zmian i bezpieczeństwo"),
        table(["Mechanizm", "Ustawienie", "Skutek"], [
            ["<b>Ruleset na main</b>", "wymagany PR; checki backend, frontend, smoke; zakaz usuwania i force-push",
             "do main trafia tylko zweryfikowany kod"],
            ["<b>Environment production</b>", "wdrożenia wyłącznie z gałęzi main", "inna gałąź nie wdroży na produkcję"],
            ["<b>PR z forków</b>", "zatwierdzenie dla każdego zewnętrznego współtwórcy",
             "obcy kod nie uruchomi się na runnerach"],
            ["<b>Token workflow</b>", code("permissions: contents: read"), "minimalne uprawnienia pipeline’u"],
        ], [36, 80, 58]),

        section("07", "Ograniczenia i podsumowanie"),
        *bullets([
            "Brak testów interfejsu (komponenty/E2E); smoke test obejmuje tylko /api/health.",
            "Obrazy tylko arm64, brak polityki retencji w GHCR; rollback ręczny (git revert); przez kilkanaście sekund "
            "wdrożenia instancje działają na różnych wersjach.",
            "Ruleset nie wymaga review (0) i administrator może go ominąć; runner na publicznym repo wymaga utrzymania.",
        ]),
        Spacer(1, 3),
        P("Zaimplementowano pełny proces CI/CD: trzy równoległe kontrole wymuszane regułami repozytorium oraz "
          "automatyczne, rolling wdrożenie na dwie instancje z health checkiem i zatrzymaniem w razie błędu. Sekrety są "
          "przechowywane centralnie w GitHubie, a zmiana przechodzi od merge’a do produkcji bez logowania na serwery. "
          "Proces działa produkcyjnie: kolejne zmiany z main były wdrażane automatycznie na obie instancje."),
        Spacer(1, 4),
        P(f"<b>Załączniki w repozytorium:</b> {code('.github/workflows/ci-cd.yml')} (pipeline), "
          f"{code('tools/README.md')} (sekcja CI/CD, konfiguracja runnerów), {code('Lab5-Questlog.pdf')} "
          "(prezentacja).", small),
    ]


# --------------------------------------------------------------------------- L6
def l6():
    return [
        *header("Elementy bezpieczeństwa w procesie CI/CD: SAST, SCA, DAST, sekrety, skan i podpis obrazów", [
            ("Zespół", TEAM),
            ("Repozytorium", f"github.com/frodz1/webowka · {code('.github/workflows/ci-cd.yml')} · PR #11"),
            ("Data", "16 listopada 2026 · wersja 1.2")]),

        section("01", "Cel i zakres"),
        P("Pipeline CI/CD z L5 rozszerzono o sześć kontroli bezpieczeństwa, z których każda blokuje wdrożenie: SAST, "
          "SCA, skan sekretów, skan obrazów Docker, DAST oraz podpis obrazów weryfikowany przy wdrożeniu. Na produkcję "
          "trafia tylko obraz przetestowany, przeskanowany i podpisany. Wyniki „przed” pochodzą z uruchomienia tych "
          "samych narzędzi w tych samych wersjach na kodzie sprzed zmian (commit 3043e14), a „po” z pipeline’u w "
          "GitHub Actions."),

        section("02", "Kontrole w pipeline"),
        table(["Rodzaj", "Narzędzie", "Job / moment", "Blokuje, gdy"], [
            ["<b>SAST</b>", "Semgrep 1.184 (p/default)", code("sast"), "jakiekolwiek znalezisko"],
            ["<b>Sekrety</b>", "Gitleaks 8.30", f"{code('secrets')}, cała historia gita",
             "wykryty sekret (maskowany w logu)"],
            ["<b>SCA</b>", "pip-audit 2.10, npm audit", f"{code('backend')}, {code('frontend')}",
             "znana podatność (npm: od HIGH, zależności produkcyjne)"],
            ["<b>Obrazy</b>", "Trivy 0.76", f"{code('smoke')}, po buildzie, przed pushem",
             "HIGH/CRITICAL z poprawką; wyjątki w .trivyignore z datą ważności"],
            ["<b>DAST</b>", "OWASP ZAP 2.17 baseline", f"{code('smoke')}, na działającym stosie",
             "ostrzeżenie spoza tools/zap-rules.tsv; raport HTML jako artefakt"],
            ["<b>Podpis</b>", "cosign 3.1, para kluczy", f"{code('smoke')} podpisuje, {code('deploy')} weryfikuje",
             "brak podpisu lub inny klucz: obraz nie zostaje uruchomiony"],
        ], [18, 38, 54, 64]),
        Spacer(1, 3),
        P(f"Na PR działają wszystkie skany; push do GHCR, podpis i deploy tylko na main. {code('deploy')} wymaga "
          f"zielonych {code('backend')}, {code('frontend')}, {code('sast')}, {code('secrets')} i {code('smoke')}.", small),

        section("03", "Wykryte podatności i poprawki"),
        table(["Narzędzie", "Znalezisko", "Poziom", "Poprawka"], [
            ["Semgrep", "Dockerfile backendu bez USER — aplikacja działała jako root", sev("ERROR"),
             "użytkownik systemowy app, USER app"],
            ["Semgrep", "5× akcja GitHuba po tagu (@v4) — tag można przestawić na złośliwy kod", sev("WARNING"),
             "akcje przypięte do pełnego SHA commita"],
            ["pip-audit, Trivy", "PyJWT 2.10.1: 17 wpisów, m.in. CVE-2026-102268 — obejście uwierzytelnienia, "
             "podrobienie JWT (biblioteka obsługuje logowanie)", sev("CRITICAL") + " 1<br/>" + sev("HIGH") + " 5",
             "PyJWT 2.15; testy 11/11"],
            ["pip-audit", "pytest 8.3.5: PYSEC-2026-1845", "—", "pytest 9.0"],
            ["Trivy", "zlib1g (Debian 13): CVE-2026-85091 (przepełnienie sterty), CVE-2026-76844", sev("HIGH") + " 2",
             "apt-get upgrade w Dockerfile (obraz bazowy nie miał łatki)"],
            ["Trivy", "binarka Caddy, golang.org/x/net: CVE-2026-78661 (DoS przy parsowaniu HTML)", sev("HIGH"),
             "brak wydania z poprawką; nie parsujemy HTML — wyjątek w .trivyignore do 31.01.2027"],
            ["npm audit", "vite 5 (tylko serwer deweloperski); esbuild, react-router", sev("HIGH") + " 1<br/>" +
             sev("MODERATE") + " 3", "nie trafiają do obrazu (tylko dist/) — bramka --omit=dev; aktualizacja "
             "zaplanowana"],
            ["ZAP", "brak CSP, X-Frame-Options, X-Content-Type-Options, Permissions-Policy (4 typy)", sev("WARN"),
             "nagłówki w Caddy; skrypt inline przeniesiony do theme.js (CSP bez unsafe-inline)"],
            ["ZAP", "3 typy informacyjne: cache, wykrycie SPA, COEP", "—", "ignorowane z uzasadnieniem"],
            ["Gitleaks", "brak sekretów w historii", sev("OK"), "—"],
        ], [21, 69, 23, 61]),

        section("04", "Wyniki w GitHub Actions"),
        P("Run 43851837934 (merge PR #11 do main): wszystkie joby zielone, od pushu do wdrożenia na obu maszynach "
          "3 min 27 s. Produkcja zwraca nowe nagłówki bezpieczeństwa."),
        Spacer(1, 3),
        table(["Kontrola", "Przed", "Po — wynik z logu pipeline’u"], [
            ["SAST (Semgrep)", "6", "Ran 501 rules on 62 files: <b>0 findings</b>"],
            ["Sekrety (Gitleaks)", "0", "11 commits scanned · <b>no leaks found</b>"],
            ["SCA (pip-audit)", "18", "<b>No known vulnerabilities found</b>"],
            ["SCA (npm audit, prod., ≥HIGH)", "0", "2 moderate (react-router), poniżej progu — <b>przechodzi</b>"],
            ["Obrazy (Trivy)", "1 CRITICAL, 8 HIGH", "backend i frontend: <b>0 HIGH/CRITICAL</b> (1 wyjątek)"],
            ["DAST (ZAP)", "7 typów ostrzeżeń", "8 URL-i · <b>PASS 65 · WARN 0 · FAIL 0</b> · IGNORE 3"],
            ["Podpis (cosign)", "—", "Pushing signature (oba obrazy); deploy app1 i app2: <b>The signatures were "
             "verified against the specified public key</b>, health check ok"],
        ], [42, 30, 102]),

        section("05", "Podpis obrazów i bezpieczeństwo pipeline’u"),
        *bullets([
            f"<b>Klucz:</b> prywatny (zaszyfrowany hasłem) i hasło tylko w sekretach repo; publiczny w "
            f"{code('tools/cosign.pub')}; cosign.key w .gitignore. Podpis po digeście, wpis w logu Sigstore (Rekor).",
            f"<b>Weryfikacja:</b> {code('cosign verify --key cosign.pub')} przed {code('docker compose pull')} na każdej "
            "maszynie — obraz bez podpisu nie zostanie uruchomiony, rolling deploy zatrzyma się na app1.",
            "<b>Pipeline:</b> akcje przypięte do SHA, skanery z obrazów o stałej wersji; minimalne uprawnienia tokenu "
            "(packages: write tylko w smoke); PR-y bez sekretów, niczego nie publikują ani nie podpisują.",
        ]),

        section("06", "Ograniczenia i podsumowanie"),
        *bullets([
            "ZAP baseline jest pasywny i bez logowania — kolejny krok: zap-api-scan na /api z tokenem testowym.",
            "Do aktualizacji: vite 5 i react-router 6 (zmiany łamiące); obraz Caddy przed wygaśnięciem wyjątku "
            "(31.01.2027). Kontener Caddy działa jako root (port 80). Brak cyklicznych skanów i eksportu SARIF.",
        ]),
        Spacer(1, 3),
        P("Pierwsze uruchomienie skanów wykazało realne problemy — krytyczną podatność biblioteki JWT, kontener jako "
          "root, brak nagłówków bezpieczeństwa i akcje po zmiennych tagach. Wszystkie poprawiono, a jedyny wyjątek bez "
          "dostępnej poprawki jest udokumentowany i ograniczony w czasie. Pipeline przeszedł w GitHub Actions, a "
          "produkcja działa na podpisanych i zweryfikowanych obrazach."),
    ]


# --------------------------------------------------------------------------- L7
def l7():
    return [
        *header("Elementy bezpieczeństwa w kodzie, w konfiguracji aplikacji i w konfiguracji środowiska", [
            ("Zespół", TEAM),
            ("Repozytorium", "github.com/frodz1/webowka · PR #13–#16 (kod, konfiguracja, Cloudflare, Suricata)"),
            ("Produkcja", "https://questlog.com.pl — Cloudflare → load balancer OCI → 2 VM (Caddy, Flask, Suricata) "
             "→ Neon Postgres"),
            ("Data", "26 listopada 2026 · wersja 1.0")]),

        section("01", "Cel i zakres"),
        P("Aplikację z L3–L6 zabezpieczono na trzech warstwach: w kodzie (konta, sesje, monitoring), w konfiguracji "
          "aplikacji (połączenia, nagłówki, limity) i w konfiguracji środowiska (WAF, CDN, Anti-DDoS, IPS/IDS, zapory "
          "sieciowe). Wszystkie wyniki w sekcji 05 pochodzą z testów wykonanych z zewnątrz na produkcji."),
        Spacer(1, 3),
        table(None, [["<b>Klient</b><br/>HTTPS, HSTS, CSP", "<b>Cloudflare</b><br/>WAF, rate limit, Anti-DDoS, "
                      "CDN", "<b>LB OCI</b><br/>nsg-lb: tylko IP Cloudflare; cert Origin CA",
                      "<b>VM ×2</b><br/>Caddy → Flask; Suricata (IDS)", "<b>Neon</b><br/>TLS wymuszony"]],
              [30, 38, 40, 38, 28]),

        section("02", "Bezpieczeństwo w kodzie"),
        table(["Mechanizm", "Implementacja"], [
            ["<b>Hasła</b>", "10–128 znaków; hash scrypt z solą (werkzeug). Przy nieznanym loginie sprawdzany jest hash "
             "atrapy, więc czas odpowiedzi nie zdradza istnienia konta."],
            ["<b>Blokada konta</b>", "5 nieudanych prób = blokada na 15 min; licznik w bazie (działa na obu "
             "instancjach i po restarcie)."],
            ["<b>Limity żądań</b>", f"flask-limiter: logowanie 10/min, rejestracja 10/h, API 300/min z IP; odpowiedź "
             f"429. {code('/api/health')} wyłączone z limitu."],
            ["<b>Sesje</b>", f"Tabela {code('sessions')}; JWT (HS256, 24 h) niesie {code('jti')} sprawdzany w bazie przy "
             "każdym żądaniu. Wylogowanie i „wyloguj inne” unieważniają sesję po stronie serwera; strona „Sesje” "
             "pokazuje IP, przeglądarkę i ostatnią aktywność."],
            ["<b>Monitoring</b>", f"Log bezpieczeństwa w JSON na stdout: {code('register')}, {code('login_success')}, "
             f"{code('login_failed')}, {code('account_locked')}, {code('logout')}, {code('session_revoked')} oraz każde "
             "401/403/429 z metodą i ścieżką."],
            ["<b>Adres klienta</b>", f"Caddy bierze IP z {code('CF-Connecting-IP')} (wcześniej z lewego wpisu "
             "X-Forwarded-For, który klient może podrobić i ominąć limity); Flask ufa jednemu proxy (ProxyFix)."],
        ], [28, 146]),

        section("03", "Konfiguracja aplikacji"),
        table(["Odcinek / obszar", "Ustawienie"], [
            ["<b>Przeglądarka → Cloudflare</b>", "certyfikat Cloudflare, Always Use HTTPS, min. TLS 1.2, TLS 1.3"],
            ["<b>Cloudflare → LB</b>", "tryb Full (strict); na LB certyfikat Cloudflare Origin CA ważny do 2041"],
            ["<b>LB → VM, backend → baza</b>", f"prywatna sieć VCN; backend w produkcji nie startuje bez "
             f"{code('sslmode=require')}"],
            ["<b>Nagłówki (Caddy)</b>", "CSP bez inline, HSTS 1 rok, X-Frame-Options DENY, nosniff, Referrer-Policy, "
             "Permissions-Policy, COOP/CORP same-origin, bez nagłówka Server; API: Cache-Control no-store"],
            ["<b>Limity i tryb produkcyjny</b>", "body 128 KB (Caddy) / 64 KB (Flask), timeouty 10/15/30 s; "
             f"{code('APP_ENV=production')} wymaga własnego SECRET_KEY ≥ 32 znaki"],
        ], [44, 130]),

        section("04", "Konfiguracja środowiska"),
        table(["Element", "Realizacja"], [
            ["<b>WAF</b>", "Cloudflare Free Managed Ruleset + reguła własna: <i>&lt;script</i>, <i>union select</i>, "
             "<i>' or '1'='1</i> w query → blokada"],
            ["<b>IPS / rate limit</b>", f"Cloudflare blokuje w ścieżce ruchu; {code('login-limit')}: &gt; 5 × POST "
             "/api/auth/login w 10 s z IP → 429 na 10 s"],
            ["<b>Anti-DDoS, CDN</b>", "ochrona L3/4/7 Cloudflare (stała); /assets/* z cache Cloudflare "
             "(Cache-Control: immutable)"],
            ["<b>IDS</b>", "Suricata 8 na obu VM (af-packet, tylko alarmuje). Widzi odszyfrowany HTTP za LB, także body. "
             "ET Open (~53 tys.) + 4 reguły własne: SQLi/XSS w body API, .env/.git, ruch z pominięciem Cloudflare. "
             "Log: tylko alerty, bez treści żądań, IP klienta z CF-Connecting-IP."],
            ["<b>Zapory OCI</b>", "nsg-lb: tylko 443 z 15 zakresów Cloudflare (było 80/443 z 0.0.0.0/0); nsg-app: 80 "
             "tylko z nsg-lb; SSH tylko z 2 adresów (było z całego internetu)"],
        ], [28, 146]),

        section("05", "Weryfikacja na produkcji"),
        table(["Test", "Wynik"], [
            ["Strona przez Cloudflare / curl prosto na IP LB (80, 443)", "200, server: cloudflare / <b>timeout</b>"],
            ["Query z &lt;script&gt;, UNION SELECT, ' or '1'='1 / zwykłe zapytanie", "<b>403</b> (WAF) / 200"],
            ["6 × logowanie w 10 s", "5 × 401, potem <b>429</b> (Cloudflare, error 1015, retry-after 10)"],
            ["Ten sam plik /assets/*.js dwa razy", "cf-cache-status: MISS, potem <b>HIT</b>"],
            ["SQLi / XSS w body, GET /.env", "401 / 400 z aplikacji; <b>alerty Suricaty</b> (własne i ET Open) z IP "
             "klienta na app1 i app2"],
            ["Podrobiony X-Forwarded-For: 1.2.3.4", "w logu bezpieczeństwa prawdziwe IP klienta"],
            ["Certyfikat LB widziany bezpośrednio", "Origin CA (do 22.11.2041), nieufany poza Cloudflare"],
        ], [80, 94]),

        section("06", "Ograniczenia i podsumowanie"),
        *bullets([
            "Token JWT trzymany w localStorage (chroni go CSP bez inline); limity flask-limiter w pamięci każdego "
            "workera — dlatego twardy limit logowań jest też w Cloudflare.",
            "Suricata tylko jako IDS (blokowanie inline przy 1 OCPU groziłoby odcięciem użytkowników); brak rotacji "
            "eve.json i centralnego SIEM. Plan Free Cloudflare nie ma reguł OWASP Core.",
            "Lista zakresów Cloudflare w nsg-lb wymaga ręcznej aktualizacji przy jej zmianie (rzadko).",
        ]),
        Spacer(1, 3),
        P("Ochrona jest warstwowa: Cloudflare filtruje i ogranicza ruch na brzegu, zapory OCI nie pozwalają go ominąć, "
          "aplikacja broni kont i sesji niezależnie od brzegu, a Suricata rejestruje ataki, które dotarły do serwera. "
          "Wszystkie elementy działają na produkcji i zostały sprawdzone testami z zewnątrz."),
        Spacer(1, 4),
        P(f"<b>Załączniki w repozytorium:</b> {code('tools/README.md')} (sekcja L7), {code('tools/suricata/')}, "
          f"{code('code/frontend/Caddyfile')}, {code('Lab7-Questlog.pdf')} (prezentacja).", small),
    ]


# --------------------------------------------------------------------------- L8
def l8():
    ok, fail, exc = sev("OK"), sev("ERROR"), sev("WARN")
    return [
        *header("Zabezpieczenia infrastruktury: konfiguracja komponentów według CIS, STIG, dobrych praktyk i zaleceń "
                "producentów", [
                    ("Zespół", TEAM),
                    ("Repozytorium", "github.com/frodz1/webowka · PR #19–#22, docs/lab8-hardening.md, docs/lab8-wyniki/"),
                    ("Środowisko", "OCI Frankfurt: app1 i app2 (Ubuntu 24.04.5 LTS, aarch64, Docker 29.1.3), load "
                     "balancer, Cloudflare"),
                    ("Data", "2 grudnia 2026 · wersja 1.0")]),

        section("01", "Cel i dobór standardów"),
        P("Komponenty QuestLog skonfigurowano i sprawdzono według czterech źródeł. Standard dobrano do wersji odczytanej "
          "na obu VM (skrypt " + code("tools/audit-vm.sh") + ", linie SYSTEM i DOCKER_ACCESS)."),
        Spacer(1, 3),
        table(["Źródło", "Dokument i zakres"], [
            ["<b>CIS</b>", "CIS Docker Benchmark v1.9.0 (Docker 29.x) dla kontenerów; CIS Ubuntu Linux 24.04 LTS v1.0.0, "
             "Level 1 – Server dla systemu VM"],
            ["<b>STIG</b>", "DISA Canonical Ubuntu 24.04 LTS STIG Ver 1 Rel 6 (14.05.2026). Dla Docker Engine CE DISA nie "
             "publikuje STIG, więc kontenery oceniamy według CIS (NOT_APPLICABLE)"],
            ["<b>Dobre praktyki</b>", "Sekrety poza obrazem i szablonem startowym, .dockerignore, skan Trivy, kontrola "
             "hardeningu w CI, limity zasobów i rotacja logów"],
            ["<b>Producenci</b>", "Oracle (Compute, Networking, IMDS, IAM), Docker Engine, OpenSSH, Ubuntu Security, "
             "cloud-init, Cloudflare (zakresy IP)"],
        ], [30, 144]),

        section("02", "Kontenery (CIS Docker 1.9.0)"),
        table(["Punkt", "Konfiguracja", "Wynik lokalnie i na app1/app2"], [
            ["4.1", "Caddy jako " + code("caddy") + " (port 8080 w kontenerze), Gunicorn jako " + code("app"),
             ok + " UID 10001 i 999"],
            ["5.4, 5.26", code("cap_drop: [ALL]") + ", " + code("no-new-privileges"), ok + " CapEff 0, NoNewPrivs 1"],
            ["5.13", "Główny system plików tylko do odczytu, zapis w " + code("tmpfs"), ok + " ReadonlyRootfs=true"],
            ["5.11, 5.29", "Pamięć 384 / 128 MiB, 128 procesów; logi 3 × 10 MB", ok + " odczyt docker inspect"],
            ["5.22, 5.2", "Seccomp (profil wbudowany), AppArmor " + code("docker-default"), ok + " Seccomp 2, profil aktywny"],
            ["5.9, 5.10, 5.32", "Osobna sieć Compose, publikowany tylko port frontendu, bez docker.sock",
             ok + " backend bez portu"],
            ["1.1.2, 3.15–3.16", "Gniazdo " + code("root:docker 660") + ", w grupie docker tylko runner gha", ok],
            ["Suricata", "Sieć hosta i NET_RAW/NET_ADMIN/SYS_NICE do przechwytywania pakietów (AF_PACKET)",
             exc + " wyjątek uzasadniony"],
        ], [26, 98, 50]),

        section("03", "System VM (CIS Ubuntu 24.04 i STIG)"),
        table(["Kontrola", "Stan na app1 i app2", "Wynik"], [
            ["CIS 5.1.19–5.1.22 · UBTU-24-300031", "PermitRootLogin było " + code("without-password") + "; poprawione "
             "plikiem " + code("00-questlog-l8.conf") + ": root, hasła i puste hasła wyłączone", ok + " po poprawce"],
            ["UBTU-24-400110", "Hasło roota zablokowane (passwd -S: L)", ok],
            ["CIS 1.2.2.1", "Zainstalowane poprawki (app1: 11 pakietów, app2: util-linux); restart po kolei, obie VM "
             "na jądrze 7.0.0-1017, load balancer OK", ok + " po poprawce"],
            ["CIS 1.3.1.1 · UBTU-24-100500/-100510", "AppArmor aktywny, 28 profili w trybie enforce", ok],
            ["UBTU-24-100310 · CIS 4.1.1", "Zamiast ufw: iptables z obrazu OCI, wejście tylko 22, 80, ICMP", ok + " inna zapora"],
            ["UBTU-24-700400", "Ubuntu 24.04.5 LTS, wsparcie do 2029", ok],
            ["CIS 2.3.1.1 · UBTU-24-100700", "Jeden demon czasu (systemd-timesyncd, zsynchronizowany); STIG chce chrony",
             ok + " CIS / " + exc + " STIG"],
            ["CIS 5.1.1, 5.1.5, 5.1.7, 5.1.13, 5.1.16", "Było: sshd_config 644, brak banera, ClientAliveInterval 0, "
             "LoginGraceTime 120, MaxAuthTries 6. Teraz " + code("01-questlog-cis.conf") + " i tryb 600", ok + " po poprawce"],
            ["CIS 2.1.12 · UBTU-24-700320", "rpcbind zamaskowany (port 111 zamknięty); APT usuwa stare jądra",
             ok + " po poprawce"],
        ], [44, 98, 32]),

        section("04", "Oracle Cloud i Cloudflare"),
        table(["Obszar", "Stan odczytany przez OCI CLI 2.12.2026", "Wynik"], [
            ["IMDS", "Obie instancje: tylko IMDSv2 (legacy endpoints wyłączone)", ok],
            ["Load balancer", "Backend set: oba serwery OK, port 80, kontrola /api/health; HTTPS 443 z Origin CA, "
             "80 → przekierowanie", ok],
            ["nsg-lb", "443 tylko z 15 zakresów Cloudflare, lista identyczna z cloudflare.com/ips-v4", ok],
            ["nsg-app, Security List", "Port 80 tylko z nsg-lb; SSH tylko z 2 adresów /32; poza tym ICMP", ok],
            ["IAM", "Jedna polityka (Administrators, 1 użytkownik); brak grup dynamicznych", ok],
            ["Obejście Cloudflare", "curl prosto na IP LB (443) i VM (80): timeout; domena → adresy Cloudflare", ok],
        ], [34, 108, 32]),

        section("05", "Weryfikacja i dowody"),
        *bullets([
            "Audyt obu VM przed i po poprawkach: " + code("docs/lab8-wyniki/app{1,2}-audyt-{przed,po}.txt") + ". "
            "Skrypt dostał nowy test REBOOT (oczekujący restart po aktualizacji jądra).",
            "CI dla merge PR #22: wszystkie zadania zielone, w tym kontrola hardeningu w " + code("smoke") + " i "
            "wdrożenie na app1 i app2. Lokalnie 32 testy backendu i skan Trivy obu obrazów.",
            code("cloud-init schema") + " dla " + code("tools/cloud-init.yaml") + ": Valid schema (cloud-init z Ubuntu 24.04).",
        ]),

        section("06", "Wyjątki i podsumowanie"),
        *bullets([
            "Po zmianach z zewnątrz: strona i API 200, profil bez logowania 401, WAF 403, wejście prosto na LB i VM: timeout.",
            "Wyjątki: Suricata (sieć hosta) i systemd-timesyncd zamiast chrony (STIG UBTU-24-100700).",
            "Usunięta martwa reguła SSH w nsg-app (adres prywatny); zostały tylko port 80 z nsg-lb i ruch wychodzący.",
        ]),
        Spacer(1, 3),
        P("Kontenery spełniają wybrane punkty CIS Docker lokalnie i na produkcji, a sieć OCI dopuszcza ruch tylko przez "
          "Cloudflare i load balancer. Audyt systemu według CIS i STIG wykrył m.in. logowanie roota kluczem, brakujące "
          "poprawki, oczekujący restart i zbędny rpcbind. Wszystkie znaleziska poprawiono 2 grudnia, a audyt po "
          "zmianach nie pokazuje żadnego FAIL."),
    ]


# --------------------------------------------------------------------------- L9
def l9():
    high = f'<font name="B" color="{SEV["CRITICAL"]}">Wysoka</font>'
    mid = f'<font name="B" color="{SEV["WARN"]}">Średnia</font>'
    crit = f'<font name="B" color="{SEV["CRITICAL"]}">Krytyczna</font>'
    low = f'<font name="B" color="{SEV["OK"]}">Niska</font>'
    return [
        *header("Audyt wewnętrzny, pentest i skan DAST aplikacji QuestLog", [
            ("Zespół", TEAM),
            ("Środowisko", "OCI: app1 = questlog-networking, app2 = questlog-2, Ubuntu 24.04.5 LTS ARM64, "
             "Docker 29.1.3"),
            ("Metodyka", "White box: SSH, Lynis 3.0.9, przegląd kodu, skan CVE (OSV.dev, npm audit) i pentest "
             "PT-01 do PT-05 za zgodą operatora. Black box: OWASP ZAP 2.17.1 i pentest produkcji https://questlog.com.pl"),
            ("Data", "11 grudnia 2026 · wersja 1.0")]),

        section("01", "Cel i zakres"),
        P("Sprawdziliśmy, jak zabezpieczenia z L6 i L7 wypadają w prawdziwym audycie: konfiguracja hostów i CI/CD, kod "
          "aplikacji, zależności oraz aktywny skan z zewnątrz na działającej produkcji."),

        section("02", "Kluczowe liczby"),
        table(["Metryka", "Wartość"], [
            ["Znaleziska konfiguracji i infrastruktury (F-xx)", "10 (1 wysoka, 3 średnie, 4 niskie, 2 info)"],
            ["Znaleziska z przeglądu kodu (A-xx)", "8 (2 średnie, 5 niskich, 1 info)"],
            ["Znaleziska ze skanu CVE (C-xx)", "3 (2 średnie, 1 niska)"],
            ["Indeks utwardzenia Lynis 3.0.9", "app1: 56/100, app2: 60/100"],
            ["Scenariusze pentestu (PT-01 do PT-05)", "5 (PT-01 do PT-05)"],
            ["Skan DAST (ZAP 2.17.1, 8 adresów URL)", "0 High, 1 Medium, 1 Low, 4 Informational"],
            ["Pentest produkcji (P-xx)", "8 (1 krytyczna, 1 średnia, 6 niskich)"],
        ], [86, 88]),

        section("03", "Najważniejsze znaleziska audytu wewnętrznego"),
        table(["ID", "Znalezisko", "Waga"], [
            ["F-01", "Runner CI (gha) ma uprawnienia równoważne rootowi i czyta sekrety produkcyjne",
             high],
            ["F-04", "Połączenie z bazą Neon (sslmode=require) nie weryfikuje certyfikatu, możliwy MITM",
             mid],
            ["F-02", "Kontenery mają dostęp do IMDS OCI i nieograniczone wyjście do Internetu",
             mid],
            ["F-03", "Zaległy restart (jądro, libc, dbus) i brak poprawki patch na app1",
             mid],
            ["A-01<br/>A-02", "Blokada konta i rate limiting w pamięci procesu: DoS konta, limit efektywnie wyższy "
             "niż nominalny", mid],
            ["C-01", "Nieaktualny openssl w obrazie backendu (DSA-6682-1)", mid],
            ["C-03", "Caddy/Go z 13 CVE typu DoS w stdlib i modułach, osiągalność niezbadana",
             mid],
        ], [16, 138, 20]),
        Spacer(1, 2),
        P("Pozostałe znaleziska niskie i informacyjne: sekrety w zmiennych środowiska kontenera (F-05), "
          "ten sam klucz SSH na wszystkich kontach i VM (F-06), kontener Suricaty słabiej utwardzony niż aplikacja "
          "(F-07), brak auditd i krótka retencja logów (F-08), ustawienia domyślne Dockera i jądra odbiegające od CIS "
          "(F-09), zbędne pliki repo na produkcji, czyli users.txt i seed.sql (F-10, seed faktycznie trafił na produkcję, patrz P-01), enumeracja e-maili (A-03), JWT "
          "bez wymaganych claimów (A-04), brak walidacji typu JSON (A-05), surowy login w logu (A-06), konfiguracja "
          "nie „fail-closed” (A-07), drobne uwagi (paginacja komentarzy, HSTS, pytest w obrazie, A-08) "
          "oraz podatne vite i esbuild, tylko w środowisku dev (C-02).", small),

        section("04", "F-01: runner CI z uprawnieniami roota (priorytet 1)"),
        P(f"Dowód (PT-01): runner działa jako {code('gha')} w grupie {code('docker')} i jest właścicielem "
          f"{code('/opt/questlog/tools/.env')} (SECRET_KEY i DATABASE_URL jawnym tekstem). Job na runnerze odczytał "
          f"zmienne kontenerów i zamontował system plików hosta jako root. <b>Wpływ:</b> każdy, kto ma prawo zapisu do "
          "repozytorium, może przejąć bazę, podrabiać JWT i przejąć VM. Ochrona środowiska GitHub tu nie pomaga, bo "
          "sekrety leżą na dysku runnera.", small),
        *bullets(["Usunąć gha z grupy docker, wdrażać przez skrypt z białej listy sudo, .env jako root:root 600.",
                  "Użyć runnerów efemerycznych (--ephemeral) albo modelu pull z podpisanym obrazem i wymagać review PR "
                  "od innej osoby."]),

        section("05", "Wyniki Lynis 3.0.9"),
        table(["Parametr", "app1 (questlog-networking)", "app2 (questlog-2)"], [
            ["Hardening index", "56 / 100", "60 / 100"],
            ["Testy / pluginy", "260, 1 aktywny", "260, 1 aktywny"],
            ["Firewall / malware", "firewall aktywny, brak skanera malware", "firewall aktywny, brak skanera malware"],
            ["Moduły", "Security audit [V], Vulnerability scan [V], Compliance [?]",
             "Security audit [V], Vulnerability scan [V], Compliance [?]"],
            ["Przyczyna różnicy", "brak poprawki patch i inne zaległe aktualizacje (F-03)",
             "czeka tylko na restart po aktualizacji jądra"],
        ], [36, 69, 69]),

        section("06", "Skan DAST: OWASP ZAP 2.17.1 na produkcji"),
        table(["Alert", "Ryzyko", "CWE", "Instancje"], [
            ["Proxy Disclosure (TRACE, OPTIONS i TRACK ujawniają serwer proxy, cloudflare)",
             f'<font name="B" color="{SEV["WARN"]}">Medium</font>', "CWE-204", "systemic (5 URL)"],
            ["Cross-Origin-Embedder-Policy Header Missing or Invalid",
             f'<font name="B" color="{SEV["OK"]}">Low</font>', "CWE-693", "4"],
            ["Modern Web Application (SPA bez linków, tylko skrypty)", "Info", "brak", "4"],
            ["Re-examine Cache-control Directives, Retrieved from Cache, Storable and Cacheable Content",
             "Info", "brak", "4, 5, systemic"],
        ], [96, 24, 24, 30]),
        Spacer(1, 2),
        P("Na działającej produkcji nie ma alertów High ani Critical, co zgadza się z wynikami ZAP baseline w pipeline "
          "z L6. Do poprawy zostają dwie rzeczy: wyłączenie metod TRACE, OPTIONS i TRACK na originie oraz nagłówek "
          "Cross-Origin-Embedder-Policy: require-corp. Skan ZAP jest pasywny i bez logowania, więc widzi tylko publiczne "
          "strony i nagłówki. Podatności aplikacji z sekcji 07 wykrył dopiero ręczny pentest.", small),

        section("07", "Pentest black box produkcji"),
        P("Osobny test https://questlog.com.pl wykonany 11 grudnia 2026 z kontami testowymi, obejmujący 33 endpointy. "
          "Potwierdzono 8 znalezisk: 1 krytyczne, 1 średnie i 6 niskich. Testy były ograniczone i odwracalne, "
          "utworzone wpisy i komentarze usunięto. Konta testowe zostały, bo aplikacja nie ma endpointu usuwania konta.",
          small),
        Spacer(1, 3),
        table(["ID", "Waga", "Znalezisko", "Dowód"], [
            ["P-01", crit, "Konta demo z publicznego repo działają na produkcji",
             f"POST /api/auth/login z ada / Ada!2026 dał HTTP 200 i JWT, a token odczytał {code('/api/me/posts')}. "
             f"Dane konta zgadzają się z {code('tools/seed.sql')}, więc seed trafił na produkcję. Sprawdzono 1 z 12 "
             "par, konto zwykłego użytkownika."],
            ["P-02", mid, "Rejestracja bez weryfikacji e-maila",
             "5 z 5 kont dostało token w odpowiedzi 201 i mogło od razu korzystać z API. Endpointy weryfikacji, resetu "
             "hasła i MFA zwracają 404."],
            ["P-03", low, "JSON niebędący obiektem daje HTTP 500",
             f"{code('[1,2,3]')}, {code('&quot;abc&quot;')} i {code('123')} na logowaniu i rejestracji: 4 z 4 dały 500. "
             f"Przyczyna: {code('get_json(silent=True) or {}')}, potem {code('.get()')}."],
            ["P-04", low, "Nieskuteczny rate limiting przy rejestracji i treściach, enumeracja kont",
             f"Limity w Flask-Limiter istnieją, ale liczniki są w pamięci każdego workera ({code('memory://')}), "
             "więc efektywny limit jest wielokrotnie wyższy. 38 z 38 żądań (rejestracja, posty, komentarze, głosy) "
             "przeszło bez 429. Odpowiedź 409 lub 201 zdradza, czy login lub e-mail jest zajęty."],
            ["P-05", low, "Niezwalidowany parametr page",
             f"Wartości od ok. 5e17 w {code('GET /api/posts')} i {code('/api/me/posts')} dają HTTP 500 "
             "(OverflowError)."],
            ["P-06", low, "Blokada konta umożliwia DoS konta i enumerację loginów",
             "Po 5 błędnych próbach konto jest blokowane na 15 min, także dla poprawnego hasła, a nieistniejące "
             "loginy nigdy się nie blokują."],
            ["P-07", low, "Głosowanie na własne treści",
             "Autor może podbić swój wpis lub komentarz o +1."],
            ["P-08", low, "Słaba polityka haseł",
             f"Wymagana tylko długość 10 do 128 znaków, hasło {code('abcdefghij')} zostało przyjęte."],
        ], [13, 21, 50, 90]),

        Spacer(1, 3),
        table(["ID", "OWASP Top 10:2021", "CWE", "CVSS v3.1"], [
            ["P-01", "A07 Błędy identyfikacji i uwierzytelniania", "CWE-798", f"<b>9.8</b> {code('AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H')}"],
            ["P-02", "A07 Błędy identyfikacji i uwierzytelniania", "CWE-345", f"<b>5.3</b> {code('AV:N/AC:L/PR:N/UI:N/S:U/C:N/I:L/A:N')}"],
            ["P-03", "A03 Wstrzyknięcia (walidacja danych wejściowych)", "CWE-20, CWE-248", f"<b>5.3</b> {code('AV:N/AC:L/PR:N/UI:N/S:U/C:N/I:N/A:L')}"],
            ["P-04", "A04 Niebezpieczne projektowanie", "CWE-307, CWE-204", f"<b>5.3</b> (6.4 w łańcuchu) {code('AV:N/AC:L/PR:N/UI:N/S:U/C:N/I:L/A:N')}"],
            ["P-05", "A04 Niebezpieczne projektowanie", "CWE-754", f"<b>5.3</b> {code('AV:N/AC:L/PR:N/UI:N/S:U/C:N/I:N/A:L')}"],
            ["P-06", "A07 Błędy identyfikacji i uwierzytelniania", "CWE-307, CWE-204", f"<b>5.3</b> (6.4 w łańcuchu) {code('AV:N/AC:L/PR:N/UI:N/S:U/C:N/I:N/A:L')}"],
            ["P-07", "A04 Niebezpieczne projektowanie", "CWE-840", f"<b>4.3</b> {code('AV:N/AC:L/PR:L/UI:N/S:U/C:N/I:L/A:N')}"],
            ["P-08", "A07 Błędy identyfikacji i uwierzytelniania", "CWE-521", f"<b>3.7</b> {code('AV:N/AC:H/PR:N/UI:N/S:U/C:L/I:N/A:N')}"],
        ], [13, 52, 28, 81]),

        section("08", "Scenariusze pentestu"),
        table(["ID", "Cel weryfikacji"], [
            ["PT-01", "Łańcuch PR, runner, sekrety, root (F-01)"],
            ["PT-02", "Uprawnienia tokenu IMDS i polityki IAM w OCI (F-02)"],
            ["PT-03", "Przechwycenie ruchu do bazy przy sslmode=require, środowisko lustrzane (F-04)"],
            ["PT-04", "Rozproszony limit logowania i DoS przez blokadę konta (A-01, A-02)"],
            ["PT-05", "Osiągalność DoS w Caddy/Go, govulncheck (C-03)"],
        ], [16, 158]),
        section("09", "Zalecenia z audytu wewnętrznego"),
        table(["Priorytet", "Znalezisko", "Zalecenie"], [
            ["<b>1</b>", "F-01", "Usunąć gha z grupy docker, wdrażać przez skrypt z białej listy sudo, .env jako "
             "root:root 600, chmod 600 na plikach runnera. Runnery efemeryczne albo model pull z podpisanym obrazem, "
             "review PR od innej osoby."],
            ["<b>2</b>", "F-02", f"W łańcuchu DOCKER-USER zablokować {code('169.254.0.0/16')} i nowe połączenia "
             f"wychodzące z kontenerów poza pulą Neon i DNS, zapisać {code('netfilter-persistent save')}. Sprawdzić "
             "Dynamic Groups i Policies w konsoli OCI."],
            ["<b>3</b>", "F-03", f"Restart rolling (app1, weryfikacja w LB, app2), Automatic-Reboot z przesuniętym "
             f"oknem, monitoring {code('apt list --upgradable')}."],
            ["<b>4</b>", "F-04", f"{code('sslmode=verify-full&amp;sslrootcert=system')}, osobne konto do migracji DDL, "
             "konto aplikacji tylko z DML."],
            ["<b>8</b>", "C-01, C-03", "Przebudować obrazy (openssl 3.5.10, Go 1.27.5 lub nowszy), cykliczny skan "
             "Trivy i OSV w CI."],
            ["<b>9</b>", "A-01, A-02", "Limit per (konto, IP) z progresywnym opóźnieniem, zawsze 401 po pełnym "
             "hashowaniu, liczniki w Redis albo limity w Cloudflare."],
            ["bez numeru", "F-05, F-10", f"Compose {code('secrets:')}, usunąć users.txt i seed.sql z produkcji."],
            ["bez numeru", "F-06, F-07", "AllowUsers, bez forwardingu, osobne klucze, wyłączyć konto opc. Suricata: "
             "no-new-privileges, obraz przypięty digestem, rotacja eve.json."],
            ["bez numeru", "F-08", "auditd i AIDE, eksport logów poza VM, skaner malware (ClamAV, rkhunter)."],
            ["bez numeru", "F-09", "daemon.json wg CIS, sysctl, blokada modułów sieciowych, uprawnienia cron."],
            ["bez numeru", "A-03, A-06, A-07", "Weryfikacja e-maila, hash loginu w logach, APP_ENV domyślnie "
             "produkcyjne."],
            ["bez numeru", "A-04", "Wymagane claimy w JWT, ponawianie wylogowania, rozważyć cookie HttpOnly."],
            ["bez numeru", "A-05, A-08, C-02", "Walidacja JSON, limit page i głębokości komentarzy, HSTS "
             "includeSubDomains, bez pytest w obrazie, aktualizacja vite i esbuild."],
        ], [22, 28, 124]),
        Spacer(1, 2),
        P("Odniesienia: OWASP CICD-SEC-4 i CICD-SEC-5, CIS Docker v1.9.0. Zalecenia do P-01 do P-08 są w tabeli "
          "w sekcji 07.", small),
        section("10", "Zalecenia z pentestu black box"),
        table(["Priorytet", "Znalezisko", "Zalecenie"], [
            ["<b>1</b>", "P-01", "Zmienić hasła 12 opublikowanych kont demo lub usunąć te konta, usunąć dane demo ze "
             "ścieżki seed na produkcji i z publicznego repo, zablokować start aplikacji z domyślnymi poświadczeniami."],
            ["<b>2</b>", "P-04", "Limity per IP, konto i endpoint na wspólnym magazynie (Redis), odpowiedź 429 z "
             "Retry-After, CAPTCHA przy rejestracji, jednolity komunikat („sprawdź skrzynkę e-mail”)."],
            ["<b>3</b>", "P-02", "Podpisany link weryfikacyjny z ograniczonym czasem ważności, pełne funkcje konta "
             "dopiero po weryfikacji, limit ponownych wysyłek."],
            ["<b>4</b>", "P-08", "Minimum 12 znaków, sprawdzanie wycieków (HIBP, k-anonimowość) i lista popularnych "
             "haseł zamiast reguł złożoności."],
            ["<b>5</b>", "P-06", "Progresywne opóźnienie lub CAPTCHA zamiast twardej blokady, licznik konto + IP, "
             "komunikaty nigdy nie ujawniające stanu blokady."],
            ["<b>6</b>", "P-03, P-05", f"Sprawdzać, że body to {code('dict')} (inaczej 400), ogólna obsługa wyjątków "
             f"z generycznym błędem JSON, {code('page')} ograniczone do zakresu 1 do max_pages."],
            ["<b>7</b>", "P-07", "Odrzucać głosy, w których autor treści jest głosującym (403 lub 400)."],
            ["<b>8</b>", "hardening", "HSTS z includeSubDomains i preload, usunięcie nagłówka Via na brzegu, "
             "limit liczby sesji."],
            ["operator", "konta testowe", "Usunąć z bazy konta testowe o id 16, 19, 22, 24, 26, 29 i 42 do 47 "
             "(aplikacja nie ma endpointu usuwania konta)."],
        ], [22, 28, 124]),
        Spacer(1, 3),
        P("Największe ryzyko leży w CI/CD (F-01) i w kontach demo działających na produkcji (P-01), umiarkowane w sieci i zależnościach (F-02 do F-04, C-01, C-03), "
          "a logika aplikacji jest zabezpieczona dobrze. Potwierdził to zarówno audyt wewnętrzny, jak i skan DAST "
          "z zewnątrz."),
    ]


if __name__ == "__main__":
    build("QuestLog_raport.pdf", "L1 · Wybór aplikacji do implementacji", l1())
    shutil.copy("QuestLog_raport.pdf", "tools/QuestLog_raport.pdf")
    build("QuestLog_raport_L5.pdf", "L5 · Proces CI/CD", l5())
    build("QuestLog_raport_L6.pdf", "L6 · Bezpieczeństwo CI/CD", l6())
    build("QuestLog_raport_L7.pdf", "L7 · Elementy bezpieczeństwa", l7())
    build("QuestLog_raport_L8.pdf", "L8 · Zabezpieczenia infrastruktury", l8())
    build("QuestLog_raport_L9.pdf", "L9 · Pentest i audyt bezpieczeństwa", l9(), pages=4)
