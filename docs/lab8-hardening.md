# L8 — Zabezpieczenia infrastruktury QuestLog

QuestLog działa na dwóch maszynach wirtualnych (`app1` i `app2`) w Oracle Cloud Infrastructure (OCI). W L8 ograniczyliśmy uprawnienia kontenerów i przygotowaliśmy sposób sprawdzenia ustawień obu serwerów.

## Co zmieniliśmy

**Caddy działa na zwykłym koncie.** Wcześniej uruchamiał się jako root, czyli z uprawnieniami administratora. Teraz działa jako użytkownik `caddy` i odbiera ruch na porcie 8080 wewnątrz kontenera. Docker przekazuje tam ruch z portu 8080 na komputerze i z portu 80 na VM. Backend działa jako użytkownik `app`. [Konto Caddy i jego uprawnienia](../code/frontend/Dockerfile#L11) · [Port 8080 w Caddy](../code/frontend/Caddyfile#L19) · [Konto backendu](../code/backend/Dockerfile#L19)

**Kontenery mają mniej uprawnień i zapisują tylko tam, gdzie tego potrzebują.** Docker odbiera im dodatkowe uprawnienia systemowe (`cap_drop`) i blokuje uzyskanie nowych (`no-new-privileges`). Główny system plików jest tylko do odczytu. Gunicorn zapisuje pliki kontrolne procesów w `/tmp`, a Caddy może używać `/data` i `/config`. Te katalogi są montowane w pamięci jako `tmpfs`. Certyfikaty HTTPS są na load balancerze OCI, który rozdziela ruch między serwery. W obu plikach Compose wspólne ustawienia są w bloku `x-app-security`. [Zabezpieczenia lokalne](../tools/docker-compose.yml#L4) · [Zabezpieczenia na VM](../tools/docker-compose.cloud.yml#L9) · [Katalog tymczasowy Gunicorna](../code/backend/entrypoint.sh#L15) · [Wspólne fragmenty Compose](https://docs.docker.com/reference/compose-file/fragments/)

**Pamięć, procesy i logi mają limity.** Backend dostał 384 MiB pamięci, bo uruchamia kilka procesów Pythona. Caddy ma 128 MiB. Każdy z tych dwóch kontenerów ma limit 128 procesów i wątków. Docker przechowuje do trzech plików logów po około 10 MB na kontener i usuwa najstarszy, gdy potrzebuje miejsca na kolejny. Limity można zmienić w `tools/.env`. [Limit backendu](../tools/docker-compose.yml#L38) · [Limit Caddy](../tools/docker-compose.yml#L57) · [Rotacja logów](../tools/docker-compose.yml#L8) · [Zmienne do ustawiania limitów](../tools/.env.example#L12)

**Hasło do bazy i klucz aplikacji przekazuje GitHub Actions.** Szablon `cloud-init` pozwala przygotować VM bez wpisywania tam tych wartości. Podczas wdrożenia GitHub Actions zapisuje je w `.env` z trybem `600`, czyli z prawem odczytu i zapisu dla właściciela. Pliki `.dockerignore` wykluczają typowe pliki z sekretami przy budowaniu obrazów. [Przekazanie sekretów do GitHub Actions](../tools/cloud-init.yaml#L12) · [Zapis .env podczas wdrożenia](../.github/workflows/ci-cd.yml#L174) · [Wykluczenie .env z frontendu](../code/frontend/.dockerignore#L5) · [Wykluczenie .env z backendu](../code/backend/.dockerignore#L7)

**Dodaliśmy audyt serwerów.** Skrypt odczytuje wersję systemu, ustawienia SSH, aktualizacje, uprawnienia `.env`, dostęp do Dockera, reguły sieciowe, porty, ustawienia czasu i informacje o izolacji kontenerów. Wypisuje, czego oczekujemy i co udało się odczytać. [Kod skryptu `audit-vm.sh`](../tools/audit-vm.sh#L1)

### Dlaczego PostgreSQL i Suricata mają inne ustawienia

Lokalny PostgreSQL zapisuje dane i dziennik transakcji w wolumenie `pgdata`. Produkcja korzysta z osobnej, zarządzanej bazy. Suricata monitoruje ruch na interfejsie VM przez AF_PACKET. Dlatego korzysta z sieci hosta i ma uprawnienia do przechwytywania pakietów (`NET_RAW`), operacji sieciowych (`NET_ADMIN`) i zmiany priorytetu pracy (`SYS_NICE`). Zapisuje reguły i alerty w wolumenach. [Ustawienia Suricaty](../tools/docker-compose.cloud.yml#L55) · [Pliki PostgreSQL](https://www.postgresql.org/docs/16/storage-file-layout.html) · [Suricata AF_PACKET](https://docs.suricata.io/en/suricata-8.0.8/capture-hardware/af-packet.html) · [Uprawnienia systemowe w Linuksie](https://man7.org/linux/man-pages/man7/capabilities.7.html)

## Wyniki z produkcji

2 grudnia 2026 wykonaliśmy audyt na `app1` i `app2` w Oracle Cloud (OCI). Obie maszyny działały na **Ubuntu 24.04.5 LTS (ARM64)** z **Docker Engine 29.1.3**. Skrypt `audit-vm.sh` uruchomiliśmy przez SSH przed poprawkami i po nich. Odczytał ustawienia SSH, aktualizacje, dostęp do Dockera i otwarte porty. Potwierdził też właściciela `gha` i uprawnienia `600` pliku `.env` na obu VM. [Kod skryptu `audit-vm.sh`](../tools/audit-vm.sh#L1) · [app1 przed](lab8-wyniki/app1-audyt-przed.txt) i [po](lab8-wyniki/app1-audyt-po.txt) · [app2 przed](lab8-wyniki/app2-audyt-przed.txt) i [po](lab8-wyniki/app2-audyt-po.txt)

## Co sprawdziliśmy według CIS i STIG

Sprawdziliśmy wybrane punkty tych trzech benchmarków na produkcyjnych VM i w działających tam kontenerach.

| Benchmark | Co potwierdziliśmy na produkcji |
| --- | --- |
| **CIS Docker Benchmark v1.9.0** | Caddy i Gunicorn działały bez roota, z systemem plików tylko do odczytu, bez dodatkowych uprawnień i z blokadą uzyskiwania nowych. Sprawdziliśmy limity zasobów, filtr `seccomp` i profil AppArmor `docker-default`. Kontenery aplikacji nie montowały gniazda Dockera. Na obu VM gniazdo miało właściciela `root:docker` i tryb `660` (punkty 3.15 i 3.16). [Wydanie CIS](https://www.cisecurity.org/insights/blog/cis-benchmarks-november-2026-update) · [Kontrola kontenerów w CI](../.github/workflows/ci-cd.yml#L103) · [Kontrola gniazda](../tools/audit-vm.sh#L181) |
| **CIS Ubuntu Linux 24.04 LTS Benchmark v1.0.0, Level 1 – Server** | Sprawdziliśmy logowanie kluczem oraz wyłączenie logowania hasłem i na konto `root`. Plik `sshd_config` miał tryb `600`, limit prób logowania wynosił 4, a czas na zalogowanie 60 s. Po wyłączeniu `rpcbind` port 111 przestał nasłuchiwać. Po aktualizacji i restarcie APT pokazał 0 oczekujących poprawek bezpieczeństwa na obu VM. [Profil Ubuntu](https://documentation.ubuntu.com/security/compliance/usg/#available-profiles) · [Odczyt SSH](../tools/audit-vm.sh#L49) · [Kontrola aktualizacji](../tools/audit-vm.sh#L87) · [Kontrola restartu](../tools/audit-vm.sh#L156) |
| **DISA Canonical Ubuntu 24.04 LTS STIG V1R6** | Potwierdziliśmy wspieraną wersję systemu, zablokowane hasło konta `root`, aktywny AppArmor i automatyczne usuwanie zbędnych pakietów oraz starych jąder. Przy zaporze i synchronizacji czasu odnotowaliśmy odstępstwa od ustawień opisanych w STIG. Na VM działały `iptables` i `systemd-timesyncd`. [Wydanie STIG](https://cyber.trackr.live/stig/Canonical_Ubuntu_24.04_LTS/1/6) · [Kontrola zapory](../tools/audit-vm.sh#L242) · [Kontrola zegara](../tools/audit-vm.sh#L284) |

`PASS` w wyniku skryptu dotyczy pojedynczego punktu. Oznaczenie `MANUAL` przy ustawieniach SSH oznaczało, że trzeba było osobno sprawdzić, jakie reguły dotyczą rzeczywistego połączenia.

## Potwierdzone testy i wdrożenie

- **Oracle Cloud.** Sprawdziliśmy reguły SSH i HTTPS, uprawnienia kont oraz IMDSv2. Po restarcie obie maszyny miały stan OK w load balancerze. [Raport L8](../QuestLog_raport_L8.pdf)
- **Cloud-init.** Walidacja pliku na produkcyjnej VM `app2` zwróciła `Valid schema`. [Sprawdzony plik](../tools/cloud-init.yaml)
- **GitHub Actions.** Pełny przebieg po scaleniu PR #22 przeszedł, w tym testy, skany Trivy i wdrożenie na obie produkcyjne VM. [Zakończony przebieg CI](https://github.com/frodz1/webowka/actions/runs/46847110538)
- **Strona publiczna.** Potwierdziliśmy przekierowanie na HTTPS, odpowiedź `{"status":"ok"}` z API i kod `401` przy próbie odczytu profilu bez zalogowania. [Stan API](https://questlog.com.pl/api/health)

## Podsumowanie wymagań L8

| Wymóg | Status | Co zrobiliśmy |
| --- | --- | --- |
| CIS na maszynach wirtualnych | Sprawdzone wybrane punkty | Na produkcyjnych `app1` i `app2` sprawdziliśmy wybrane punkty CIS Ubuntu 24.04 v1.0.0, Level 1 Server, m.in. ustawienia SSH i aktualizacje. Sprawdziliśmy też wybrane punkty STIG i zapisaliśmy odstępstwa. [Wyniki audytu](#wyniki-z-produkcji) |
| Hardening obrazów / Docker Hardened Images / Chainguard | Utwardziliśmy własne obrazy | Zaktualizowaliśmy pakiety i uruchamiamy aplikację bez roota. CI skanuje obrazy Trivy i podpisuje je cosign. Bazą są `python:3.12-slim` i `caddy:2-alpine`. Gotowe obrazy DHI i Chainguard pozostały poza zakresem. [Backend](../code/backend/Dockerfile#L1) · [Frontend](../code/frontend/Dockerfile#L8) · [Docker Hardened Images](https://docs.docker.com/dhi/) |
| Hardening konfiguracji Oracle Cloud i kontenerów | Wykonane | Sprawdziliśmy reguły dostępu, load balancer, uprawnienia kont i IMDSv2. Kontenery aplikacji mają główny system plików tylko do odczytu, limity pamięci i procesów oraz rotację logów. [Wyniki OCI](#potwierdzone-testy-i-wdrożenie) · [Compose produkcyjny](../tools/docker-compose.cloud.yml#L9) |
| Capabilities przy uruchomieniu | Wykonane w Docker Compose | Frontend i backend mają `cap_drop: [ALL]`. Potwierdziliśmy to na działających procesach. Suricata dostaje `NET_ADMIN`, `NET_RAW` i `SYS_NICE`, bo monitoruje ruch na hoście. [Kontrola w CI](../.github/workflows/ci-cd.yml#L103) · [Ustawienia Suricaty](../tools/docker-compose.cloud.yml#L55) |
| Dobre praktyki Oracle dla aplikacji kontenerowych | Zastosowaliśmy wybrane zasady na VM OCI | QuestLog działa na maszynach OCI Compute. W Dockerfile ustawiliśmy konta bez roota, a w Compose ograniczyliśmy uprawnienia i ustawiliśmy główny system plików tylko do odczytu. [Compose produkcyjny](../tools/docker-compose.cloud.yml#L9) · [Zalecenia dla OCI Compute](https://docs.oracle.com/en-us/iaas/Content/Security/Reference/compute_security.htm) |
