# Prezentacja końcowa QuestLog: scenariusz i lista zadań

## Wymagania zaliczenia a pliki

| Wymaganie | Plik |
|---|---|
| Dokumentacja projektowa (jeden dokument): opis aplikacji, opis architektury ze schematami, opis technologii, systemów i usług bezpieczeństwa | [QuestLog_dokumentacja.pdf](../QuestLog_dokumentacja.pdf) (4 strony, 3 schematy; generator `tools/dokumentacja.py`) |
| *Skrypty do deploymentu (paczka lub link do GitHuba) | [questlog-deployment.tgz](../questlog-deployment.tgz) albo link github.com/frodz1/webowka (lista plików w sekcji 04 dokumentacji) |
| Prezentacja wyników (dokumentacja + system + *ataki/zabezpieczenia), 20–30 min | [Final-Questlog.pdf](../Final-Questlog.pdf) (23 slajdy, 3 części, generator `tools/deck_final.py`), pokaz: `tools/attack-demo.sh` |

Szczegóły poszczególnych etapów są też w raportach L1–L9 (`QuestLog_raport*.pdf`) i prezentacjach `Lab*-Questlog.pdf`.

## Podział prezentacji (20 min + pytania)

Trzy części zgodnie z wymaganiem: **dokumentacja → system → ataki i zabezpieczenia**. W każdej części ludzie mówią o swoich laboratoriach (Filip L1, L3–L6; Kaja L3 z Filipem i L8; Wiktor L2 i pentest L9; Kamil L7 i audyt L9).

| Część | Osoba | Slajdy | Czas | Co mówi |
|---|---|---|---|---|
| — | Filip | 1–2 | — | Tytuł, plan (kilka zdań). |
| 1. Dokumentacja | Filip | 3–4 | 1,5 min | Co jest w `QuestLog_dokumentacja.pdf` (6 sekcji, 3 schematy), paczka tgz ze skryptami, raporty L5–L9. |
| 2. System | Filip | 5–6 (L1) | 1 min | Czym jest QuestLog, funkcje, model danych. |
| | Wiktor | 7 (L2) | 1 min | 3 kontenery, `docker compose up`, seed, 32 testy. |
| | Filip | 8–11 (L3–L6) | 5 min | L3 projekt (1, razem z Kają), L4 budowa w OCI (1,5), L5 CI/CD (1,5), L6 skany przed → po (1). |
| 3. Ataki i zabezpieczenia | Kamil | 12–14 (L7) | 2 min | Kod: konta, sesje, limity, log, nagłówki. Środowisko: WAF, NSG, Suricata. |
| | Kaja | 15–16 (L8) | 2 min | CIS Docker, CIS Ubuntu, STIG, OCI; audyt przed i po. |
| | Kamil | 17 (L9) | 1,5 min | Audyt wewnętrzny: znaleziska F/A/C, Lynis, F-01, F-04. |
| | Wiktor | 18–21 (L9) | 5,5 min | Pentest (1,5), atak → obrona (1), wynik `attack-demo.sh` z produkcji (1), pokaz na żywo (2). |
| | Filip | 22 | 0,5 min | Podsumowanie: co działa, co zostało. |

Razem: Filip 8 min, Wiktor 6,5 min, Kamil 3,5 min, Kaja 2 min. Slajd 20 to zrzut prawdziwego wyniku skryptu z 18.12.2026; jest też planem awaryjnym, gdyby pokaz na żywo nie zadziałał. Zmiana nazwisk lub czasów: `tools/deck_final.py`, potem `python3 tools/deck_final.py`.

> **Do potwierdzenia:** slajd L2 opisuje implementację aplikacji w Dockerze (tak wynika z historii repo: aplikacja, Compose, `README`). L4 opisuje wdrożenie architektury z L3 w OCI według treści zadania; kolejność kroków i ustawienia wzięte z prezentacji L3 i dokumentacji. Przeczytajcie te dwa slajdy i popraw je, jeśli wasze L2 i L4 wyglądały inaczej.

## Pokaz na żywo (slajd 21, Wiktor, ok. 2 min)

1. Przeglądarka: `https://questlog.com.pl/?q=<script>` → 403 od Cloudflare; zwykła strona → 200.
2. Terminal: `bash tools/attack-demo.sh` (ok. 25 s). Pokazuje WAF, SQLi w body, serię 401 → 429, nagłówki, timeout na IP LB.
3. Dwie przeglądarki → „Sesje” → wylogowanie drugiej.
4. Zapasowo, gdyby nie było sieci: screeny z L7 (`tools/lab7_blokada.png`) i wyniki z raportów L7 i L9.

Stan skryptu na produkcji 18.12.2026: rano **12 PASS, 3 FAIL** (P-01, P-03, P-05), po wdrożeniu poprawek (PR #28) **15 PASS, 0 FAIL**. Slajd 20 pokazuje oba wyniki: dobra historia „znaleźliśmy pentestem → naprawiliśmy → test to potwierdza”.

## Co jeszcze trzeba zrobić

### Luki z L9: stan 18.12.2026

| Luka | Stan | Jak |
|---|---|---|
| P-01 konta demo na produkcji | **naprawione** | losowe hasła 12 kont z seed.sql w bazie Neon, sesje unieważnione (konta i wpisy zostały) |
| P-03 JSON nie-obiekt → 500 | **naprawione** | `json_body()` w `validation.py`, PR #28 |
| P-05 page ≈ 5e17 → 500 | **naprawione** | `page` ograniczone do 1…pages w `fetch_posts`, PR #28 |
| P-07 głos na własne treści | **naprawione** | 403 w `apply_vote`, PR #28 |
| P-08 słabe hasło | **naprawione** | min. 12 znaków (backend i formularz), PR #28 |
| F-01 runner CI ≈ root | **naprawione** | `gha` poza grupą docker; deploy przez `sudo /usr/local/sbin/questlog-deploy` (root); `.env`, compose i `cosign.pub` w `/etc/questlog` (root); stary `.env` skasowany |
| Trivy: nowe CVE w Caddy/busybox | **naprawione** | Caddy 2.11.9 z Go 1.27.5 i x/net 0.64; obraz frontendu `FROM scratch` |
| F-04 sslmode=verify-full | **naprawione** | sekret `DATABASE_URL`: `sslmode=verify-full&sslrootcert=/etc/ssl/certs/ca-certificates.crt`; test z obcym CA → „certificate verify failed” |
| P-02, P-04, P-06 | otwarte (plan) | weryfikacja e-maila, limity w Redisie |

Uwaga dla adminów: zmiana `tools/docker-compose.cloud.yml`, reguł Suricaty albo `cosign.pub` w repo **nie** trafia już sama na VM. Po review trzeba ją skopiować do `/etc/questlog` (komentarz w `tools/questlog-deploy`). To celowe: inaczej runner mógłby podmienić compose i znowu dostać roota.

### Organizacyjne

- [ ] **Każdy przećwiczyć swoją część na czas** (cel: 20 min); Filip i Kamil zmieniają się z innymi po kilka razy, więc ustalcie, kto trzyma klikacz.
- [ ] Ustalić, kto steruje slajdami i kto terminalem podczas pokazu (jedna osoba = Wiktor).
- [ ] Sprawdzić, czy wymagany jest konkretny format oddania (PDF, repozytorium, link). Pliki są w katalogu głównym repo.
- [ ] Pliki prezentacji i dokumentacji (`Final-Questlog.pdf`, `QuestLog_dokumentacja.pdf`, `questlog-deployment.tgz`, `docs/prezentacja-final.md`, `tools/deck_final.py`, `tools/dokumentacja.py`, `tools/attack-demo.sh`) są **niezacommitowane** (poprawki luk są już na main, PR #28).
- [ ] Opcjonalnie (*): brakuje skryptu infrastruktury jako kodu (Terraform lub `oci` CLI) dla VCN, NSG, load balancera i Cloudflare; dziś są opisane w dokumentacji, ale tworzone ręcznie. Skrypt podniósłby ocenę części „deployment”.
- [ ] Przed pokazem: sprawdzić zakresy IP Cloudflare w `nsg-lb`, zalogować się na konto testowe, mieć otwarte 2 przeglądarki.
- [ ] Opcjonalnie: usunąć z bazy konta testowe z pentestu L9 (ok. 70 kont `pentest_*`, `verify_*`, `rlreg*` itd.).
- [ ] Wyjątki Trivy w `.trivyignore` wygasają 31.01.2027: zaplanować aktualizację obrazu Caddy.

## Pytania, które mogą paść

- **Dlaczego JWT w localStorage, a nie cookie HttpOnly?** Chroni go CSP bez inline; sesje są też po stronie serwera (`jti` w bazie) i można je unieważnić. Cookie HttpOnly to rekomendacja A-04.
- **Dlaczego Suricata tylko alarmuje?** Przy 1 OCPU blokowanie inline groziłoby odcięciem użytkowników; blokuje Cloudflare (IPS) na brzegu.
- **Po co WAF, skoro jest walidacja w kodzie?** WAF nie czyta body API, kod nie widzi ataków wcześniej niż na serwerze; stąd Suricata i walidacja. Każda warstwa łapie co innego.
- **Co z limitami w pamięci workera?** Znane (P-04, A-01): twardy limit logowania jest w Cloudflare; docelowo Redis.
- **Dlaczego ZAP nie znalazł P-01?** Jest pasywny i bez logowania; to znalazł dopiero ręczny pentest.
- **Co by się stało, gdyby ktoś przejął runner CI?** To F-01 (priorytet 1 w audycie): runner czyta sekrety i ma prawa zbliżone do roota; plan naprawy w tabeli wyżej.
