# L8 — Zabezpieczenia infrastruktury QuestLog

QuestLog działa na dwóch maszynach wirtualnych (`app1` i `app2`) w Oracle Cloud Infrastructure (OCI). W L8 ograniczyliśmy uprawnienia kontenerów i przygotowaliśmy sposób sprawdzenia ustawień obu serwerów.

Raport (2 strony): [QuestLog_raport_L8.pdf](../QuestLog_raport_L8.pdf) · Prezentacja: [Lab8-Questlog.pdf](../Lab8-Questlog.pdf) · Wyniki audytu VM: [lab8-wyniki](lab8-wyniki/)

## Co zmieniliśmy i gdzie jest kod

W podglądzie Markdown kliknij link pod opisem zmiany, żeby przejść do wskazanej linii. W edytorze VS Code na Macu użyj `Cmd` + kliknięcie.

**Caddy działa na zwykłym koncie.** Wcześniej uruchamiał się jako root, czyli z uprawnieniami administratora. Teraz działa jako użytkownik `caddy` i odbiera ruch na porcie 8080 wewnątrz kontenera. Docker przekazuje tam ruch z portu 8080 na komputerze i z portu 80 na VM. Backend działa jako użytkownik `app`. [Konto Caddy i jego uprawnienia](../code/frontend/Dockerfile#L11) · [Port 8080 w Caddy](../code/frontend/Caddyfile#L19) · [Konto backendu](../code/backend/Dockerfile#L19)

**Kontenery mają mniej uprawnień i zapisują tylko tam, gdzie tego potrzebują.** Docker odbiera im dodatkowe uprawnienia systemowe (`cap_drop`) i blokuje uzyskanie nowych (`no-new-privileges`). Główny system plików jest tylko do odczytu. Gunicorn zapisuje pliki kontrolne procesów w `/tmp`, a Caddy może używać `/data` i `/config`. Te katalogi są montowane w pamięci jako `tmpfs`. Certyfikaty HTTPS są na load balancerze OCI, który rozdziela ruch między serwery. W obu plikach Compose wspólne ustawienia są w bloku `x-app-security`. [Zabezpieczenia lokalne](../tools/docker-compose.yml#L4) · [Zabezpieczenia na VM](../tools/docker-compose.cloud.yml#L9) · [Katalog tymczasowy Gunicorna](../code/backend/entrypoint.sh#L15) · [Wspólne fragmenty Compose](https://docs.docker.com/reference/compose-file/fragments/)

**Pamięć, procesy i logi mają limity.** Backend dostał 384 MiB pamięci, bo uruchamia kilka procesów Pythona. Caddy ma 128 MiB. Każdy z tych dwóch kontenerów ma limit 128 procesów i wątków. Docker przechowuje do trzech plików logów po około 10 MB na kontener i usuwa najstarszy, gdy potrzebuje miejsca na kolejny. Limity można zmienić w `tools/.env`. [Limit backendu](../tools/docker-compose.yml#L38) · [Limit Caddy](../tools/docker-compose.yml#L57) · [Rotacja logów](../tools/docker-compose.yml#L8) · [Zmienne do ustawiania limitów](../tools/.env.example#L12)

**Hasło do bazy i klucz aplikacji przekazuje GitHub Actions.** Szablon `cloud-init` pozwala przygotować VM bez wpisywania tam tych wartości. Podczas wdrożenia GitHub Actions zapisuje je w `.env` z trybem `600`, czyli z prawem odczytu i zapisu dla właściciela. Pliki `.dockerignore` wykluczają typowe pliki z sekretami przy budowaniu obrazów. [Przekazanie sekretów do GitHub Actions](../tools/cloud-init.yaml#L12) · [Zapis .env podczas wdrożenia](../.github/workflows/ci-cd.yml#L174) · [Wykluczenie .env z frontendu](../code/frontend/.dockerignore#L5) · [Wykluczenie .env z backendu](../code/backend/.dockerignore#L7)

**Dodaliśmy audyt serwerów.** Skrypt odczytuje wersję systemu, ustawienia SSH, aktualizacje i oczekujący restart, uprawnienia `.env`, dostęp do Dockera, reguły sieciowe, porty, ustawienia czasu i informacje o izolacji kontenerów. Wypisuje, czego oczekujemy i co udało się odczytać. [Początek skryptu audytu VM](../tools/audit-vm.sh#L10)

### Dlaczego PostgreSQL i Suricata mają inne ustawienia

Lokalny PostgreSQL zapisuje dane i dziennik transakcji w wolumenie `pgdata`. Produkcja korzysta z osobnej, zarządzanej bazy. Suricata monitoruje ruch na interfejsie VM przez AF_PACKET. Dlatego korzysta z sieci hosta i ma uprawnienia do przechwytywania pakietów (`NET_RAW`), operacji sieciowych (`NET_ADMIN`) i zmiany priorytetu pracy (`SYS_NICE`). Zapisuje reguły i alerty w wolumenach. [Ustawienia Suricaty](../tools/docker-compose.cloud.yml#L55) · [Pliki PostgreSQL](https://www.postgresql.org/docs/16/storage-file-layout.html) · [Suricata AF_PACKET](https://docs.suricata.io/en/suricata-8.0.8/capture-hardware/af-packet.html) · [Uprawnienia systemowe w Linuksie](https://man7.org/linux/man-pages/man7/capabilities.7.html)

## Wyniki testów

### Środowisko lokalne

- **Budowa i uruchomienie.** Sprawdziliśmy składnię obu plików Compose oraz konfigurację Caddy. Po zebraniu wspólnych ustawień w jednym bloku Docker nadal dostaje tę samą konfigurację. Obrazy zbudowały się na ARM64, czyli na architekturze procesora używanej przez VM. Strona odpowiedziała kodem HTTP 200.
- **Testy backendu.** Wszystkie **32 testy przeszły**. Pytest zgłosił ostrzeżenia o krótkim kluczu do testów i o braku możliwości zapisu pamięci podręcznej. W dodatkowej próbie z 30 listopada 2026 pierwsze zapytanie do adresu kontrolnego API przy starcie zwróciło 502. Ponowienie zwróciło `{"status":"ok"}`.
- **Zabezpieczenia podczas pracy.** Na działających kontenerach potwierdziliśmy, że Caddy i Gunicorn pracują bez roota, główny system plików jest tylko do odczytu, a zapis w wyznaczonych katalogach działa. Sprawdziliśmy także limity, ustawienia rotacji logów oraz aktywny filtr `seccomp`. Lokalny Docker Desktop nie zgłosił AppArmor ani SELinux. [Znaczenie pola `Seccomp`](https://man7.org/linux/man-pages/man5/proc_pid_status.5.html)
- **Sekrety i skany.** Na pliku testowym sprawdziliśmy, że pierwszy zapis i aktualizacja `.env` zachowują tryb `600`. Oba obrazy przeszły skan Trivy z ustawieniami projektu, a audyt zależności frontendu zgłosił dwie podatności o umiarkowanej wadze w React Router. [Pierwsze zgłoszenie](https://github.com/advisories/GHSA-wrjc-x8rr-h8h6) · [Drugie zgłoszenie](https://github.com/advisories/GHSA-337j-9hxr-rhxg)
- **Skrypt audytu i pliki wdrożenia.** Sprawdziliśmy składnię skryptu, workflow GitHub Actions i pliku `cloud-init`. Na danych przykładowych audyt rozpoznał poprawne ustawienia, błędy, stare listy aktualizacji oraz brak narzędzi lub uprawnień. Sprawdziliśmy też, że kończy działanie na macOS, zanim zacznie odczytywać ustawienia.

### Publiczna aplikacja

2 grudnia 2026 wykonaliśmy **10 sprawdzeń odczytowych** na działającej stronie. Wszystkie dały oczekiwany wynik. [QuestLog](https://questlog.com.pl/)

- **Połączenie ze stroną.** Wejście przez HTTP przekierowało do HTTPS, a strona główna odpowiedziała kodem 200. Serwer wysłał nagłówki HSTS i CSP oraz nagłówek blokujący osadzanie strony w ramce.
- **Frontend.** Bezpośrednie otwarcie `/login` zwróciło pliki potrzebne do uruchomienia Reacta. Pliki JavaScript i CSS były dostępne i zawierały ustawienia pamięci podręcznej. JavaScript został podany z pamięci podręcznej Cloudflare.
- **API i baza danych.** Adres kontrolny zwrócił `{"status":"ok"}`, a lista tagów zwróciła poprawną odpowiedź z PostgreSQL z nagłówkiem `Cache-Control: no-store`. Próba odczytu profilu bez zalogowania dała oczekiwane `401`. [Stan API](https://questlog.com.pl/api/health) · [Lista tagów](https://questlog.com.pl/api/tags)

### Maszyny app1 i app2

2 grudnia 2026 uruchomiliśmy audyt na obu VM przez SSH, poprawiliśmy wykryte problemy, zrestartowaliśmy obie maszyny i powtórzyliśmy audyt. Pełne wyniki są w katalogu [lab8-wyniki](lab8-wyniki/): stan przed poprawkami (`*-audyt-przed.txt`) i po nich (`*-audyt-po.txt`).

| Maszyna | `SYSTEM` | `DOCKER_ACCESS` |
| --- | --- | --- |
| app1 (10.0.0.63) | Ubuntu 24.04.5 LTS, aarch64 | Docker 29.1.3 |
| app2 (10.0.0.183) | Ubuntu 24.04.5 LTS, aarch64 | Docker 29.1.3 |

- **Kontenery na produkcji.** Na obu VM `docker inspect` i `/proc/1/status` potwierdziły to samo, co lokalnie: użytkownicy `app` (UID 999) i `caddy` (UID 10001), system plików tylko do odczytu, `CapDrop [ALL]`, `CapEff 0`, `NoNewPrivs 1`, `Seccomp 2`, profil AppArmor `docker-default`, limity 384 i 128 MiB, 128 procesów, rotacja logów 3 × 10 MB. Żaden kontener nie montuje `docker.sock`.
- **Poprawione 2 grudnia.** Wszystkie zmiany wykonaliśmy według procedur z sekcji [Jak poprawić ustawienia](#jak-poprawić-ustawienia-gdy-audyt-wykaże-problem), z kontrolą składni i nowym logowaniem kluczem przy otwartej sesji zapasowej.
  - `PermitRootLogin` miało wartość `without-password`. Teraz `no` (plik `00-questlog-l8.conf`).
  - Pozostałe ustawienia SSH z CIS 5.1.x (plik `01-questlog-cis.conf`) i `sshd_config` w trybie `600`.
  - `rpcbind` wyłączony i zamaskowany. Port 111 już nie nasłuchuje.
  - `unattended-upgrades` usuwa nieużywane pakiety i stare jądra. Po restarcie zostały tylko jądra 7.0.0-1017 i 6.17 (zapasowe).
  - Poprawki bezpieczeństwa: na app1 11 pakietów (m.in. python3.12, git, jq, libicu74), na app2 po restarcie pakiety util-linux.
  - Restart po kolei: app2, sprawdzenie load balancera, potem app1. Obie VM działają na jądrze 7.0.0-1017, wynik `REBOOT` (nowy w skrypcie audytu) to PASS, a w load balancerze oba serwery mają stan OK.
- **Po zmianach z zewnątrz.** Strona i `/api/health` zwracają 200, `/api/tags` 200, profil bez logowania 401, WAF blokuje `?q=<script>` (403). Połączenia prosto na IP load balancera i obu VM kończą się timeoutem.
- **Walidacja cloud-init.** `cloud-init schema -c tools/cloud-init.yaml --annotate` na app2 (cloud-init z Ubuntu 24.04) zwrócił `Valid schema`.
- **CI.** Przebieg GitHub Actions dla merge PR #22 zakończył się sukcesem we wszystkich zadaniach, łącznie z kontrolą hardeningu w `smoke` i wdrożeniem na obie VM. [Przebieg CI](https://github.com/frodz1/webowka/actions/runs/46847110538)

## Jak odnieśliśmy wyniki do CIS i STIG

Benchmark to lista ustawień do sprawdzenia. W tym laboratorium korzystamy z wybranych punktów. Numery dla Dockera wzięliśmy z **CIS Docker Benchmark v1.9.0**, który obejmuje Docker 29.x. Lokalnie używaliśmy wersji 29.5.3. Oficjalna strona CIS prowadzi do formularza pobrania, a numery porównaliśmy z kopią PDF tego wydania. [Ogłoszenie CIS](https://www.cisecurity.org/insights/blog/cis-benchmarks-november-2026-update) · [Katalog CIS Docker](https://www.cisecurity.org/benchmark/docker) · [Kopia PDF v1.9.0](https://itassets.ir/CIS/Server%20Software/Docker/CIS_Docker_Benchmark_v1.9.0%20PDF.pdf)

**CIS dla systemu i STIG dobraliśmy po odczycie `ID` i `VERSION_ID` na obu VM: Ubuntu 24.04.** CIS to Center for Internet Security, a STIG to przewodnik bezpieczeństwa publikowany przez DISA, agencję Departamentu Obrony USA. Dla systemu używamy:

- **CIS Ubuntu Linux 24.04 LTS Benchmark v1.0.0, profil Level 1 – Server.** Numery punktów porównaliśmy z publicznym wykazem kontroli tego wydania. CIS wydał w czerwcu 2026 wersję 2.0.0, dostępną przez formularz; jej numeracja może się różnić. Narzędzie Canonical USG obsługuje dla 24.04 profil 1.0.0. [Wykaz kontroli v1.0.0](https://www.tenable.com/audits/CIS_Ubuntu_Linux_24.04_LTS_v1.0.0_L1_Server) · [CIS Ubuntu Linux](https://www.cisecurity.org/benchmark/ubuntu_linux/) · [Ogłoszenie v2.0.0](https://www.cisecurity.org/insights/blog/cis-benchmarks-june-2026-update) · [Ubuntu USG i CIS](https://ubuntu.com/security/certifications/docs/cis)
- **DISA Canonical Ubuntu 24.04 LTS STIG, Ver 1 Rel 6 (14 maja 2026).** Podajemy identyfikator `UBTU-24-…` i numer `V-…`. [NIST NCP](https://ncp.nist.gov/checklist/1274) · [Lista reguł](https://cyber.trackr.live/stig/Canonical_Ubuntu_24.04_LTS/1/6)
- **STIG dla Dockera: `NOT_APPLICABLE`.** DISA nie publikuje STIG dla Docker Engine (CE) 29. Dla kontenerów stosujemy CIS Docker 1.9.0. [Katalog CIS](https://www.cisecurity.org/cis-benchmarks) · [Biblioteka STIG](https://www.cyber.mil/stigs/downloads/) · [Ogłoszenia o wydaniach STIG](https://www.cyber.mil/stigs/stig-announcements)

| Komponent | Standard i wersja | Kontrola | Konfiguracja | Jak sprawdziliśmy lub jak sprawdzić | Wynik | Dowód lub wyjątek |
| --- | --- | --- | --- | --- | --- | --- |
| Gunicorn i Caddy | CIS Docker 1.9.0 | 4.1 | Konta `app` i `caddy` | Lista procesów i status PID 1 | PASS lokalnie i na VM | UID 999 i 10001. Kontrolę dodano do CI |
| Backend i frontend | CIS Docker 1.9.0 | 5.4, 5.26 | `cap_drop: [ALL]` i `no-new-privileges` | Status PID 1 | PASS lokalnie i na VM | `CapEff 0`, `NoNewPrivs: 1` |
| Backend i frontend | CIS Docker 1.9.0 | 5.13 | `read_only` i katalogi `tmpfs` | Ustawienia kontenera i zapis próbny | PASS lokalnie i na VM | `ReadonlyRootfs=true` na obu VM |
| Backend i frontend | CIS Docker 1.9.0 | 5.11, 5.29 | Limity pamięci i liczby procesów | Odczyt ustawień działających kontenerów | PASS lokalnie i na VM | 384 i 128 MiB, po 128 procesów i wątków |
| Sekrety i obrazy | [cloud-init](https://docs.cloud-init.io/en/latest/explanation/hardening.html#no-plain-text-passwords), [GitHub](https://docs.github.com/en/actions/how-tos/write-workflows/choose-what-workflows-do/use-secrets), [Docker](https://docs.docker.com/build/concepts/context/#dockerignore-files) | Sekrety poza szablonem startowym i obrazem, tryb `600` w QuestLog | `.dockerignore` i zapis przez wdrożenie | Przegląd, budowa i zapis próbny | PASS lokalnie | Pierwszy zapis i aktualizacja pliku z trybem `600` |
| Plik `.env` | Ustawienie QuestLog | Właściciel i uprawnienia | Użytkownik `gha`, tryb `600` | Wyniki `ENV_*` | PASS na VM | `gha`, `600` na obu VM |
| Gniazdo i grupa Dockera | CIS Docker 1.9.0 | 1.1.2, 3.15, 3.16 | Gniazdo `root:docker`, tryb `660` lub węższy, dostęp dla uzasadnionych kont | Wyniki `DOCKER_SOCKET_*`, `DOCKER_GROUP` | PASS na VM | `root:docker 660`. W grupie `docker` jest tylko runner `gha` |
| Filtr wywołań systemowych | CIS Docker 1.9.0 | 5.22 | Wbudowany profil `seccomp` | Opcje Dockera i status PID 1 | PASS lokalnie i na VM | `profile=builtin` i `Seccomp: 2` w obu kontenerach |
| Dostęp do plików i zasobów | CIS Docker 1.9.0 | 5.2, 5.3 | AppArmor | Opcje Dockera i profile kontenerów | PASS na VM | Profil `docker-default` w obu kontenerach. Lokalny Docker Desktop nie ma AppArmor |
| Sieć kontenerów | CIS Docker 1.9.0 | 5.9, 5.10 | Osobna sieć Compose i publikacja portu frontendu | `NetworkMode`, `PortBindings`, wynik `DOCKER_PORTS` | PASS lokalnie i na VM | Backend bez publikacji. Na VM frontend `0.0.0.0:80->8080` |
| Gniazdo Dockera w kontenerze | CIS Docker 1.9.0 | 5.32 | Aplikacja nie montuje gniazda Dockera | Lista miejsc montowania | PASS lokalnie i na VM | Brak `docker.sock` we wszystkich kontenerach |
| Suricata | CIS Docker 1.9.0 | 5.10, 5.4 | Sieć hosta i dodatkowe uprawnienia | Przegląd Compose | Wyjątek | Monitoruje fizyczny interfejs VM przez AF_PACKET |
| Wersja systemu | STIG Ubuntu 24.04 V1R6 | UBTU-24-700400 (V-278917) | Wspierane wydanie | `/etc/lsb-release`, wynik `SYSTEM` | PASS | Ubuntu 24.04.5 LTS, wsparcie standardowe do 2029 |
| Poprawki systemu | CIS Ubuntu 24.04 1.0.0 | 1.2.2.1 | Zainstalowane poprawki bezpieczeństwa | Wyniki `APT_*` i `REBOOT` | PASS po poprawce | Przed: app1 11 pakietów, obie VM bez restartu do jądra 7.0. Po: 0 pakietów, jądro 7.0.0-1017 |
| Logowanie SSH | CIS Ubuntu 24.04 1.0.0 · STIG V1R6 | CIS 5.1.19, 5.1.20, 5.1.21, 5.1.22 · UBTU-24-300031 (V-270717, CAT I) | `PermitEmptyPasswords no`, `PermitRootLogin no`, `PermitUserEnvironment no`, `UsePAM yes`, bez haseł | `sshd -T -C`, wyniki `SSH_*` | PASS po poprawce | Było `PermitRootLogin without-password`. Poprawka w `00-questlog-l8.conf` |
| Konto root | STIG V1R6 | UBTU-24-400110 (V-270724) | Hasło roota zablokowane | `passwd -S root` | PASS | Stan `L`. Klucz roota z obrazu OCI kończy się komunikatem „login as ubuntu” |
| Pozostałe ustawienia SSH | CIS Ubuntu 24.04 1.0.0 | 5.1.1, 5.1.5, 5.1.7, 5.1.13, 5.1.16 | `sshd_config` w trybie `600`, baner, `ClientAlive*`, `LoginGraceTime` do 60 s, `MaxAuthTries` do 4 | `stat`, `sshd -T` | PASS po poprawce | Było `644`, `banner none`, `ClientAliveInterval 0`, `LoginGraceTime 120`, `MaxAuthTries 6`. Poprawka w [`01-questlog-cis.conf`](#pozostałe-ustawienia-ssh-z-cis) |
| AppArmor w systemie | CIS Ubuntu 24.04 1.0.0 · STIG V1R6 | CIS 1.3.1.1 · UBTU-24-100500, UBTU-24-100510 | AppArmor zainstalowany i aktywny | `aa-status` | PASS | 127 profili, 28 w trybie enforce, 9 w complain |
| Usługi sieciowe | CIS Ubuntu 24.04 1.0.0 | 2.1.12 | `rpcbind` nieużywany | `systemctl is-enabled`, `findmnt`, `ss` | PASS po poprawce | Był włączony jako zależność `nfs-common` bez montowań NFS. Teraz `masked`, port 111 nie nasłuchuje |
| Zapora hosta | STIG V1R6 · CIS Ubuntu 24.04 1.0.0 | UBTU-24-100310 (V-270655) · 4.1.1 | `ufw` albo inna aktywna zapora | `iptables -S`, `netfilter-persistent` | PASS, inna zapora | `ufw` nie jest zainstalowany. Reguły iptables z obrazu OCI: wejście 22, 80 i ICMP, reszta `REJECT` |
| Synchronizacja czasu | CIS Ubuntu 24.04 1.0.0 · STIG V1R6 | CIS 2.3.1.1, 2.3.2.2 · UBTU-24-100010, UBTU-24-100700 | Jeden demon czasu. STIG wymaga `chrony` zamiast `systemd-timesyncd` | `dpkg`, `systemctl`, wynik `TIME` | PASS CIS, wyjątek STIG | `systemd-timesyncd` z obrazu OCI, `NTPSynchronized=yes`. Zmiana na `chrony` nie jest potrzebna do działania usługi |
| Czyszczenie pakietów | STIG V1R6 | UBTU-24-700320 (V-270773) | `Remove-Unused-Dependencies` i `Remove-Unused-Kernel-Packages` w `50unattended-upgrades` | `grep` w `50unattended-upgrades` | PASS po poprawce | Oba ustawienia `true`. Stare jądra 7.0.0-1013 i -1016 usunięte |
| Firewall i porty | OCI Networking, Docker Engine | Filtrowanie ruchu | Reguły hosta i OCI | Wyniki `FIREWALL`, `PORTS`, `DOCKER_PORTS` | PASS | Z zewnątrz tylko 22 (2 adresy) w OCI i 80 z load balancera. Lokalnie nasłuchuje jeszcze tylko DNS na `127.0.0.53` |
| Oracle Cloud | Zalecenia Oracle dla Compute i Networking | Źródła ruchu, dostęp IAM i IMDSv2 | Ustawienia w OCI | Odczyt przez OCI CLI 2.12, [checklista poniżej](#co-sprawdzić-w-panelu-oracle-cloud) | PASS | Wszystkie 5 punktów checklisty spełnione |

UID to numer użytkownika, a PID to numer procesu. **PASS dotyczy tylko danego punktu i środowiska, w którym go sprawdziliśmy.**

## Opcjonalny pokaz w lokalnym Dockerze

Uruchomienie lokalnej kopii, odczyt stanu API, sprawdzenie użytkowników procesów i 32 testy backendu już wykonaliśmy. Poniższe polecenia przydadzą się do powtórzenia pokazu na zajęciach albo do sprawdzenia nowych zmian. Uruchom je z katalogu głównego repozytorium. Pokaz tworzy osobny projekt Docker Compose i testową bazę. Strona będzie dostępna pod adresem `127.0.0.1:18080` na Twoim komputerze.

```sh
export IMAGE_TAG=lab8-demo FRONTEND_PORT=127.0.0.1:18080

docker compose --env-file /dev/null -p questlog-l8-demo -f tools/docker-compose.yml up -d --build --wait
curl -fsS --retry 10 --retry-all-errors --retry-delay 1 http://127.0.0.1:18080/api/health
docker compose --env-file /dev/null -p questlog-l8-demo -f tools/docker-compose.yml top backend frontend
docker compose --env-file /dev/null -p questlog-l8-demo -f tools/docker-compose.yml --profile test run --rm --build tests

# Zatrzymanie pokazu i usunięcie jego testowej bazy.
docker compose --env-file /dev/null -p questlog-l8-demo -f tools/docker-compose.yml down -v
```

W zadaniu `smoke` GitHub Actions są też kontrole Compose, Caddy i Trivy. Osobną walidację `cloud-init` można wykonać narzędziem producenta. Ten krok pozostaje do sprawdzenia. [Kod kontroli kontenerów w CI](../.github/workflows/ci-cd.yml#L103) · [Walidacja cloud-init](https://docs.cloud-init.io/en/latest/howto/debug_user_data.html)

```sh
cloud-init schema -c tools/cloud-init.yaml --annotate
```

## Jak zebrać wyniki z app1 i app2

SSH służy do zdalnego logowania na serwer. Jeśli terminal nadal pokazuje nazwę MacBooka, polecenia uruchamiasz na swoim komputerze. W takiej sesji wersja Dockera dotyczy Docker Desktop. Wpisz działające adresy logowania albo aliasy SSH podane przez administratora. Jeśli łączysz się przez bastion, użyj zatwierdzonej konfiguracji SSH zespołu.

```sh
APP1_SSH='UZYTKOWNIK@ADRES_APP1'
APP2_SSH='UZYTKOWNIK@ADRES_APP2'

ssh "$APP1_SSH" 'cat /etc/os-release && uname -m'
ssh "$APP2_SSH" 'cat /etc/os-release && uname -m'
ssh "$APP1_SSH" 'sudo -n sh -s' < tools/audit-vm.sh
ssh "$APP2_SSH" 'sudo -n sh -s' < tools/audit-vm.sh
```

Dwie ostatnie komendy przesyłają aktualny skrypt do powłoki na serwerze bez zapisywania tam pliku. Z wyniku `SYSTEM` weź dystrybucję i wersję, a z `DOCKER_ACCESS` wersję Dockera. Jeżeli `sudo -n` wymaga hasła, zaloguj się zwykłą sesją SSH. Jeśli aktualny skrypt jest już w zatwierdzonej kopii repozytorium na serwerze, uruchom:

```sh
cd /opt/questlog && sudo sh tools/audit-vm.sh
```

Zapisz datę i wynik oddzielnie dla każdej VM. Przed udostępnieniem dowodów zamaskuj adresy i nazwy kont spoza zakresu prezentacji.

| Wynik | Co oznacza |
| --- | --- |
| `PASS` | Ustawienie jest zgodne z oczekiwaniem dla tego punktu. |
| `FAIL` | Odczytane ustawienie różni się od oczekiwanego. |
| `MANUAL` | Wynik wymaga sprawdzenia przez człowieka. |
| `NOT_CHECKED` | Brakuje danych, narzędzia lub dostępu do odczytu. |
| `NOT_APPLICABLE` | Punkt nie dotyczy wykrytego systemu. |

### Na co zwrócić uwagę przy odczycie

- **SSH.** Bez podania szczegółów połączenia skrypt pokazuje ustawienia ogólne jako `MANUAL`. Reguły `Match` mogą je zmienić dla konkretnego użytkownika lub adresu. Na VM użyj `sudo sh tools/audit-vm.sh "$ssh_context"`. Ustaw `ssh_context` w formacie `user=NAZWA,addr=IP_KLIENTA,host=NAZWA_KLIENTA,laddr=IP_VM,lport=22`, podstawiając dane połączenia. Powtórz sprawdzenie dla każdego dozwolonego sposobu logowania. [OpenSSH `sshd -T -C`](https://man.openbsd.org/sshd#C) · [Bezpieczeństwo instancji OCI](https://docs.oracle.com/en/solutions/oci-security-checklist/compute-security1.html)
- **Aktualizacje.** Na Ubuntu i Debianie skrypt sprawdza datę lokalnych list i symuluje instalację. Na potrzeby L8 przyjęliśmy siedem dni jako granicę świeżości list. Nawet przy świeżej liście sprawdź, czy są wstrzymane pakiety i czy nowszy pakiet z innego źródła nie zasłania dostępnej poprawki. Dla innego systemu wybierz instrukcję jego producenta. Jeśli instancja jest już zarejestrowana w OCI OS Management Hub, możesz odczytać raport **Security updates**. [Poprawki Ubuntu](https://documentation.ubuntu.com/security/security-updates/) · [Poprawki Debiana](https://www.debian.org/security/) · [Raport OCI](https://docs.oracle.com/en-us/iaas/osmh/doc/view-reports.htm)
- **Dostęp do Dockera.** Grupa `docker` w tej konfiguracji daje uprawnienia porównywalne z rootem. Sprawdź dodatkowych członków grupy i osoby, dla których jest to grupa podstawowa. Konto `gha` jest potrzebne obecnemu wdrożeniu. Sprawdź jego dostęp poleceniem `sudo -u gha docker --host unix:///var/run/docker.sock version --format '{{.Server.Version}}'`. [Uprawnienia grupy Docker](https://docs.docker.com/engine/install/linux-postinstall/#manage-docker-as-a-non-root-user)
- **Profile kontenerów.** Filtr `seccomp` ogranicza wywołania systemowe. AppArmor i SELinux ograniczają dostęp aplikacji do zasobów. Na VM sprawdź profile i stan filtra. Jeśli kontenery mają inne nazwy, odczytaj je przez `sudo docker ps`. [Docker seccomp](https://docs.docker.com/engine/security/seccomp/) · [Docker AppArmor](https://docs.docker.com/engine/security/apparmor/)

  ```sh
  sudo docker inspect --format '{{.AppArmorProfile}} {{.ProcessLabel}} {{json .HostConfig.SecurityOpt}}' questlog-frontend-1 questlog-backend-1
  sudo docker exec questlog-frontend-1 grep '^Seccomp:' /proc/1/status
  sudo docker exec questlog-backend-1 grep '^Seccomp:' /proc/1/status
  ```

- **Firewall.** `ss` pokazuje porty, na których nasłuchują procesy. `docker ps` pokazuje też porty przekazywane do kontenerów, oznaczone strzałką `->`. Reguły publikacji Dockera mogą przekazać ruch wcześniej, niż trafiłby on do reguł UFW lub `INPUT`. Na hoście z nftables odczytaj `sudo nft list ruleset`. Przy iptables użyj `sudo iptables -S` i `sudo iptables -t nat -S`. Przy włączonym IPv6 sprawdź także `sudo ip6tables -S`. Sprawdź reguły przekazywania ruchu i `DOCKER-USER`, jeśli Docker używa iptables. [Docker i firewall](https://docs.docker.com/engine/network/packet-filtering-firewalls/)
- **Zegar.** NTP synchronizuje czas serwera. Skrypt odczytuje `NTPSynchronized`. Jeśli brak wyniku, sprawdź usługę ustawioną na tym hoście. Dla chrony możesz użyć `chronyc tracking`. [systemd timedatectl](https://www.freedesktop.org/software/systemd/man/latest/timedatectl.html) · [OCI NTP](https://docs.oracle.com/en-us/iaas/Content/Compute/Tasks/configuringntpservice.htm)

## Jak poprawić ustawienia, gdy audyt wykaże problem

Najpierw zapisz wynik audytu i uzgodnij okno prac. Wykonaj odpowiednią poprawkę dopiero po potwierdzeniu problemu na danej maszynie. 2 grudnia 2026 na obu VM wykonaliśmy wszystkie poprawki z tej sekcji poza `.env`, której nie trzeba było zmieniać.

### Plik .env ma niewłaściwego właściciela lub uprawnienia

Plik zawiera sekrety, a runner GitHub Actions zapisuje go jako `gha`. Przed zmianą sprawdź, czy to zwykły plik, i zapisz jego obecnego właściciela, grupę i tryb.

```sh
f=/opt/questlog/tools/.env
sudo test -f "$f" && sudo test ! -L "$f" && sudo id gha
sudo stat -c 'UID:GID=%u:%g tryb=%a' "$f"
```

Jeśli potwierdzisz, że runner działa jako `gha`, ustaw właściciela i tryb. Sprawdź dostęp bez odczytywania zawartości.

```sh
sudo chown gha "$f"
sudo chmod 600 "$f"
sudo -u gha test -r "$f"
sudo stat -c 'właściciel=%U tryb=%a' "$f"
```

Do wycofania użyj zapisanych wartości jako `OLD_UID`, `OLD_GID` i `OLD_MODE`. Jeśli poprzedni tryb dawał dostęp obcym kontom, ustal bezpieczny sposób przywrócenia dostępu runnera, zanim go odtworzysz.

```sh
sudo chown "$OLD_UID:$OLD_GID" "$f"
sudo chmod "$OLD_MODE" "$f"
```

### SSH pozwala na logowanie hasłem lub jako root

Ten wariant dotyczy Ubuntu i Debiana z usługą `ssh.service` i wczytywaniem plików przez `Include /etc/ssh/sshd_config.d/*.conf`. Zostaw otwartą sesję administracyjną i jeszcze przed edycją potwierdź, że możesz zalogować się kluczem w drugim terminalu. Odczytaj ustawienia dla każdego konta i źródła, które ma zachować dostęp.

```sh
sudo /usr/sbin/sshd -T -C "$ssh_context" |
  grep -E '^(permitrootlogin|passwordauthentication|permitemptypasswords|kbdinteractiveauthentication|pubkeyauthentication) '
```

Jeśli uwierzytelnianie wieloskładnikowe wymaga `keyboard-interactive`, zachowaj tę metodę jako odnotowany wyjątek. W przeciwnym razie plik tworzony poleceniem `sudoedit /etc/ssh/sshd_config.d/00-questlog-l8.conf` może zawierać poniższe ustawienia. Użyj nazwy pliku, która wcześniej nie istniała.

```text
PermitRootLogin no
PasswordAuthentication no
PermitEmptyPasswords no
KbdInteractiveAuthentication no
PubkeyAuthentication yes
```

Sprawdź składnię poleceniem `sudo /usr/sbin/sshd -t` i ponownie odczytaj ustawienia dla rzeczywistych połączeń przez `sshd -T -C`. Jeśli wszystko się zgadza, przeładuj usługę poleceniem `sudo systemctl reload ssh.service` i sprawdź ponowne logowanie kluczem z drugiego terminala.

Żeby wycofać zmianę, w pozostawionej sesji przenieś dodany plik, sprawdź składnię i przeładuj usługę jeszcze raz. [Instrukcja OpenSSH](https://man.openbsd.org/sshd) · [Bezpieczeństwo instancji OCI](https://docs.oracle.com/en/solutions/oci-security-checklist/compute-security1.html)

```sh
sudo mv /etc/ssh/sshd_config.d/00-questlog-l8.conf /root/questlog-l8-sshd.conf.disabled
sudo /usr/sbin/sshd -t && sudo systemctl reload ssh.service
```

### Restart po aktualizacji jądra

Wynik `REBOOT | FAIL` oznacza, że zainstalowana poprawka jądra lub `libc6` jeszcze nie działa. Kontenery mają `restart: unless-stopped`, a Docker i runner GitHub Actions startują razem z systemem. Restartuj maszyny po kolei, żeby load balancer cały czas miał jeden sprawny serwer.

```sh
sudo reboot                     # najpierw app2
# po 2-3 minutach: oba serwery OK w Load Balancers → Backend Sets
curl -fsS https://questlog.com.pl/api/health
uname -r                        # na app2: 7.0.0-1017-oracle, potem to samo na app1
```

Wycofanie: w GRUB wybierz poprzednie jądro 6.17 (Advanced options).

### Pozostałe ustawienia SSH z CIS

Te punkty CIS 5.1.x nie wpływają na logowanie kluczem. Plik dodaj tak samo jak `00-questlog-l8.conf`, z tą samą kontrolą `sshd -t`, `sshd -T -C` i logowaniem z drugiego terminala.

```text
# /etc/ssh/sshd_config.d/01-questlog-cis.conf
LoginGraceTime 60
MaxAuthTries 4
ClientAliveInterval 15
ClientAliveCountMax 3
Banner /etc/ssh/questlog-banner
```

Plik `/etc/ssh/questlog-banner` zawiera tylko `Authorized access only. Connections are logged.`, bez wersji systemu. Dodatkowo `sudo chmod 600 /etc/ssh/sshd_config` (CIS 5.1.1). Wycofanie: usuń plik, przywróć tryb `644` i przeładuj `ssh.service`.

### rpcbind i czyszczenie starych pakietów

`rpcbind` jest potrzebny tylko do NFS, a na VM nie ma montowań NFS (CIS 2.1.12). Wyłączenie: `sudo systemctl disable --now rpcbind.socket rpcbind.service && sudo systemctl mask rpcbind.socket rpcbind.service`. Wycofanie: `unmask` i `enable --now`.

STIG UBTU-24-700320 wymaga, żeby `unattended-upgrades` usuwało nieużywane pakiety. W `/etc/apt/apt.conf.d/50unattended-upgrades` ustaw `Unattended-Upgrade::Remove-Unused-Dependencies "true";` i `Unattended-Upgrade::Remove-Unused-Kernel-Packages "true";`. Kopia oryginału jest w `/root/50unattended-upgrades.pre-l8`.

## Co sprawdzić w panelu Oracle Cloud

Odczyt wykonaliśmy 2 grudnia 2026 przez OCI CLI (Frankfurt). Wyniki są w ostatniej kolumnie tabeli. NSG to grupa reguł przypisana do wybranych zasobów, a Security List to lista przypisana do podsieci. Do kontroli zbierz wszystkie grupy i listy przypisane do maszyn oraz load balancera. Szersza reguła na jednej liście może dopuścić ruch, mimo że inna ogranicza go do konkretnego źródła. Sprawdź IPv4 i IPv6 oraz reguły bez śledzenia połączeń w obu kierunkach. [Jak OCI łączy reguły sieciowe](https://docs.oracle.com/en-us/iaas/Content/Network/Concepts/securityrules.htm)

| Gdzie w panelu | Czego oczekujemy | Co zapisać jako dowód | Wynik |
| --- | --- | --- | --- |
| Compute → Instances → app1/app2 → Attached VNICs oraz Networking → VCN → NSG i Security Lists | Dostęp SSH tylko z zatwierdzonych adresów lub bastionu. Brak szerokiej reguły obejmującej SSH | Przypisania kart sieciowych, podsieci i wszystkie odpowiednie reguły ze źródłami | PASS. Obie VM w jednej podsieci z `nsg-app`. SSH dopuszczają tylko 2 adresy `/32` w Default Security List (dom i uczelnia). Martwą regułę SSH z adresem prywatnym `192.168.100.87/32` usunęliśmy z `nsg-app` 2.12.2026. Zostały tylko port 80 z `nsg-lb` i ruch wychodzący |
| Networking → Load Balancers → Backend Sets oraz reguły load balancera i obu VM | Port 80 na VM dostępny dla load balancera. Oba serwery sprawne. Brak publicznego dostępu do portu 5000 aplikacji i bazy | Port i stan obu serwerów, reguły wejścia VM i wyjścia load balancera oraz porównanie z `DOCKER_PORTS` | PASS. Backend set: `10.0.0.63:80` i `10.0.0.183:80`, stan OK, kontrola `GET /api/health`. `nsg-app` przyjmuje port 80 tylko z `nsg-lb`. Bezpośrednie połączenie z internetu na port 80 VM kończy się timeoutem |
| Networking → Load Balancers → Listeners oraz wszystkie przypisane NSG i Security Lists | Ruch HTTPS na port 443 jest ograniczony do aktualnych zakresów Cloudflare zgodnie z L7. Pozostałe porty mają uzasadniony zakres | Ustawienia portów i reguły po porównaniu z listą Cloudflare | PASS. Listener 443 (TLS 1.2 i 1.3, certyfikat Cloudflare Origin CA) i 80 z przekierowaniem na HTTPS. `nsg-lb` przyjmuje 443 tylko z 15 zakresów, identycznych z cloudflare.com/ips-v4 z 2.12.2026. Load balancer nie ma IPv6 |
| Identity & Security → Policies oraz Identity Domains → Groups / Dynamic Groups | Konta mają tylko potrzebne uprawnienia w odpowiednim zakresie zasobów | Zasady i przypisania grup po zamaskowaniu identyfikatorów | PASS. Jedna polityka `ALLOW GROUP Administrators to manage all-resources IN TENANCY`, w grupie 1 użytkownik. Brak grup dynamicznych z uprawnieniami |
| Compute → Instances → Instance Details → Instance metadata service oraz Monitoring | Tylko IMDSv2 po potwierdzeniu, że obraz i oprogramowanie go obsługują i nie potrzebują v1 | Ustawienia obu instancji i metrykę `InstanceMetadataRequests` przed ewentualną zmianą | PASS. `are-legacy-imds-endpoints-disabled: true` na obu instancjach |

IAM oznacza zarządzanie tożsamościami i uprawnieniami. VNIC to wirtualna karta sieciowa, a VCN to sieć w OCI. IMDS udostępnia maszynie informacje o instancji. [Oracle Compute i IAM](https://docs.oracle.com/en-us/iaas/Content/Security/Reference/compute_security.htm) · [Oracle Networking](https://docs.oracle.com/en-us/iaas/Content/Security/Reference/networking_security.htm) · [Oracle IMDS](https://docs.oracle.com/en-us/iaas/Content/Compute/Tasks/gettingmetadata.htm) · [Zakresy IP Cloudflare](https://www.cloudflare.com/ips/)

## Krótki pokaz na zajęciach

1. Pokaż odpowiedź publicznego API i wyniki lokalnych sprawdzeń Caddy oraz Gunicorna. W tabeli wskaż punkty CIS Docker 4.1 i 5.13. Jeśli chcesz pokazać procesy na żywo, możesz skorzystać z opcjonalnego pokazu w Dockerze.
2. Pokaż wyniki z [lab8-wyniki](lab8-wyniki/): wersję systemu oraz `SSH_ROOT` i `APT_SECURITY` przed i po poprawce na app1, a także `ENV_MODE` i `TIME`.
3. Pokaż, który port publikuje Docker, i zestaw go z regułami w OCI albo z checklistą. Wyjaśnij, dlaczego na dostęp wpływają zarówno NSG, jak i Security Lists oraz po co konto `gha` ma dostęp do Dockera.
