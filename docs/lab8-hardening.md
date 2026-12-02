# L8 — Zabezpieczenia infrastruktury QuestLog

QuestLog działa na dwóch maszynach wirtualnych (`app1` i `app2`) w Oracle Cloud Infrastructure (OCI). W L8 ograniczyliśmy uprawnienia kontenerów i przygotowaliśmy sposób sprawdzenia ustawień obu serwerów.

## Co zmieniliśmy i gdzie jest kod

W podglądzie Markdown kliknij link pod opisem zmiany, żeby przejść do wskazanej linii. W edytorze VS Code na Macu użyj `Cmd` + kliknięcie.

**Caddy działa na zwykłym koncie.** Wcześniej uruchamiał się jako root, czyli z uprawnieniami administratora. Teraz działa jako użytkownik `caddy` i odbiera ruch na porcie 8080 wewnątrz kontenera. Docker przekazuje tam ruch z portu 8080 na komputerze i z portu 80 na VM. Backend działa jako użytkownik `app`. [Konto Caddy i jego uprawnienia](../code/frontend/Dockerfile#L11) · [Port 8080 w Caddy](../code/frontend/Caddyfile#L19) · [Konto backendu](../code/backend/Dockerfile#L19)

**Kontenery mają mniej uprawnień i zapisują tylko tam, gdzie tego potrzebują.** Docker odbiera im dodatkowe uprawnienia systemowe (`cap_drop`) i blokuje uzyskanie nowych (`no-new-privileges`). Główny system plików jest tylko do odczytu. Gunicorn zapisuje pliki kontrolne procesów w `/tmp`, a Caddy może używać `/data` i `/config`. Te katalogi są montowane w pamięci jako `tmpfs`. Certyfikaty HTTPS są na load balancerze OCI, który rozdziela ruch między serwery. W obu plikach Compose wspólne ustawienia są w bloku `x-app-security`. [Zabezpieczenia lokalne](../tools/docker-compose.yml#L4) · [Zabezpieczenia na VM](../tools/docker-compose.cloud.yml#L9) · [Katalog tymczasowy Gunicorna](../code/backend/entrypoint.sh#L15) · [Wspólne fragmenty Compose](https://docs.docker.com/reference/compose-file/fragments/)

**Pamięć, procesy i logi mają limity.** Backend dostał 384 MiB pamięci, bo uruchamia kilka procesów Pythona. Caddy ma 128 MiB. Każdy z tych dwóch kontenerów ma limit 128 procesów i wątków. Docker przechowuje do trzech plików logów po około 10 MB na kontener i usuwa najstarszy, gdy potrzebuje miejsca na kolejny. Limity można zmienić w `tools/.env`. [Limit backendu](../tools/docker-compose.yml#L38) · [Limit Caddy](../tools/docker-compose.yml#L57) · [Rotacja logów](../tools/docker-compose.yml#L8) · [Zmienne do ustawiania limitów](../tools/.env.example#L12)

**Hasło do bazy i klucz aplikacji przekazuje GitHub Actions.** Szablon `cloud-init` pozwala przygotować VM bez wpisywania tam tych wartości. Podczas wdrożenia GitHub Actions zapisuje je w `.env` z trybem `600`, czyli z prawem odczytu i zapisu dla właściciela. Pliki `.dockerignore` wykluczają typowe pliki z sekretami przy budowaniu obrazów. [Przekazanie sekretów do GitHub Actions](../tools/cloud-init.yaml#L12) · [Zapis .env podczas wdrożenia](../.github/workflows/ci-cd.yml#L174) · [Wykluczenie .env z frontendu](../code/frontend/.dockerignore#L5) · [Wykluczenie .env z backendu](../code/backend/.dockerignore#L7)

**Dodaliśmy audyt serwerów.** Skrypt odczytuje wersję systemu, ustawienia SSH, aktualizacje, uprawnienia `.env`, dostęp do Dockera, reguły sieciowe, porty, ustawienia czasu i informacje o izolacji kontenerów. Wypisuje, czego oczekujemy i co udało się odczytać. [Początek skryptu audytu VM](../tools/audit-vm.sh#L10)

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

### Co pozostaje do sprawdzenia

Audyt `app1` i `app2`, odczyt panelu OCI, pełny przebieg CI (automatycznych testów w GitHub Actions) dla tych zmian oraz osobna walidacja narzędziem cloud-init pozostają do wykonania. Logi wdrożenia obu VM z 28 listopada 2026 nie podają w kroku startowym wersji systemu ani Dockera. W dostępnym środowisku nie ma skonfigurowanego połączenia SSH z tymi VM ani klienta OCI. [Logi wdrożenia](https://github.com/frodz1/webowka/actions/runs/46188228482)

## Jak odnieśliśmy wyniki do CIS i STIG

Benchmark to lista ustawień do sprawdzenia. W tym laboratorium korzystamy z wybranych punktów. Numery dla Dockera wzięliśmy z **CIS Docker Benchmark v1.9.0**, który obejmuje Docker 29.x. Lokalnie używaliśmy wersji 29.5.3. Oficjalna strona CIS prowadzi do formularza pobrania, a numery porównaliśmy z kopią PDF tego wydania. [Ogłoszenie CIS](https://www.cisecurity.org/insights/blog/cis-benchmarks-november-2026-update) · [Katalog CIS Docker](https://www.cisecurity.org/benchmark/docker) · [Kopia PDF v1.9.0](https://itassets.ir/CIS/Server%20Software/Docker/CIS_Docker_Benchmark_v1.9.0%20PDF.pdf)

**CIS dla systemu i STIG dobieramy po odczycie `ID` i `VERSION_ID` na każdej VM.** CIS to Center for Internet Security, a STIG to przewodnik bezpieczeństwa publikowany przez DISA, agencję Departamentu Obrony USA. W obu katalogach szukamy dokładnie tej dystrybucji i wersji. Do tabeli wpisujemy nazwę dokumentu, wydanie i numery punktów z jego treści. Do czasu odczytu systemu wpisujemy `NOT_CHECKED`. Jeśli dla potwierdzonego systemu nie ma pasującego STIG, wpisujemy `NOT_APPLICABLE`. [Katalog CIS](https://www.cisecurity.org/cis-benchmarks) · [Biblioteka STIG](https://www.cyber.mil/stigs/downloads/) · [Ogłoszenia o wydaniach STIG](https://www.cyber.mil/stigs/stig-announcements)

| Komponent | Standard i wersja | Kontrola | Konfiguracja | Jak sprawdziliśmy lub jak sprawdzić | Wynik | Dowód lub wyjątek |
| --- | --- | --- | --- | --- | --- | --- |
| Gunicorn i Caddy | CIS Docker 1.9.0 | 4.1 | Konta `app` i `caddy` | Lista procesów i status PID 1 | PASS lokalnie | UID 999 i 10001. Kontrolę dodano do CI |
| Backend i frontend | CIS Docker 1.9.0 | 5.4, 5.26 | `cap_drop: [ALL]` i `no-new-privileges` | Status PID 1 | PASS lokalnie | Brak dodatkowych uprawnień, `NoNewPrivs: 1` |
| Backend i frontend | CIS Docker 1.9.0 | 5.13 | `read_only` i katalogi `tmpfs` | Ustawienia kontenera i zapis próbny | PASS lokalnie | Udał się zapis w wyznaczonych katalogach |
| Backend i frontend | CIS Docker 1.9.0 | 5.11, 5.29 | Limity pamięci i liczby procesów | Odczyt ustawień działających kontenerów | PASS lokalnie | 384 i 128 MiB, po 128 procesów i wątków |
| Sekrety i obrazy | [cloud-init](https://docs.cloud-init.io/en/latest/explanation/hardening.html#no-plain-text-passwords), [GitHub](https://docs.github.com/en/actions/how-tos/write-workflows/choose-what-workflows-do/use-secrets), [Docker](https://docs.docker.com/build/concepts/context/#dockerignore-files) | Sekrety poza szablonem startowym i obrazem, tryb `600` w QuestLog | `.dockerignore` i zapis przez wdrożenie | Przegląd, budowa i zapis próbny | PASS lokalnie | Pierwszy zapis i aktualizacja pliku z trybem `600` |
| SSH i poprawki systemu | OCI Compute Security, OpenSSH i dokumentacja dystrybucji | Dostęp kluczem i aktualizacje | Oczekiwania wypisuje skrypt | Wyniki `SSH_*` i `APT_*` | NOT_CHECKED na VM | Reguły `Match` zależą od konkretnego połączenia |
| Plik `.env` | Ustawienie QuestLog | Właściciel i uprawnienia | Użytkownik `gha`, tryb `600` | Wyniki `ENV_*` | NOT_CHECKED na VM | Sprawdzamy metadane pliku |
| Gniazdo i grupa Dockera | CIS Docker 1.9.0 | 1.1.2, 3.15, 3.16 | Gniazdo `root:docker`, tryb `660` lub węższy, dostęp dla uzasadnionych kont | Wyniki `DOCKER_SOCKET_*`, `DOCKER_GROUP` i próba jako `gha` | NOT_CHECKED na VM | Listę kont ocenia administrator |
| Filtr wywołań systemowych | CIS Docker 1.9.0 | 5.22 | Wbudowany profil `seccomp` | Opcje Dockera i status PID 1 | PASS lokalnie | `profile=builtin` i `Seccomp: 2` w obu kontenerach |
| Dostęp do plików i zasobów | CIS Docker 1.9.0 | 5.2, 5.3 | AppArmor lub SELinux, zależnie od systemu | Opcje Dockera i profile kontenerów | NOT_CHECKED na VM | W lokalnym Docker Desktop pola profili były puste |
| Sieć kontenerów | CIS Docker 1.9.0 | 5.9, 5.10 | Osobna sieć Compose i publikacja portu frontendu | Odczyt `NetworkMode` i `PortBindings` | PASS lokalnie dla aplikacji | Backend bez publikacji. Frontend lokalnie na `127.0.0.1:18082` |
| Gniazdo Dockera w kontenerze | CIS Docker 1.9.0 | 5.32 | Aplikacja nie montuje gniazda Dockera | Lista miejsc montowania | PASS lokalnie dla aplikacji | Gniazda nie było w kontenerach Caddy i Gunicorna |
| Firewall, porty i zegar | OCI Networking, Docker Engine, systemd | Filtrowanie ruchu i synchronizacja czasu | Reguły hosta i OCI, synchronizacja NTP | Wyniki `FIREWALL`, `PORTS`, `DOCKER_PORTS` i `TIME` | NOT_CHECKED na VM | Wyniki z hosta trzeba porównać z regułami w OCI |
| Suricata | CIS Docker 1.9.0 | 5.10, 5.4 | Sieć hosta i dodatkowe uprawnienia | Przegląd Compose | Wyjątek | Monitoruje fizyczny interfejs VM przez AF_PACKET |
| Oracle Cloud | Zalecenia Oracle dla Compute i Networking | Źródła ruchu, dostęp IAM i IMDSv2 | Ustawienia w panelu OCI | Porównanie z checklistą poniżej | NOT_CHECKED | Opis z L7 jest punktem odniesienia |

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

Najpierw zapisz wynik audytu i uzgodnij okno prac. Wykonaj odpowiednią poprawkę dopiero po potwierdzeniu problemu na danej maszynie. Poniższe czynności nie zostały wykonane na `app1` ani na `app2`.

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

## Co sprawdzić w panelu Oracle Cloud

NSG to grupa reguł przypisana do wybranych zasobów, a Security List to lista przypisana do podsieci. Do kontroli zbierz wszystkie grupy i listy przypisane do maszyn oraz load balancera. Szersza reguła na jednej liście może dopuścić ruch, mimo że inna ogranicza go do konkretnego źródła. Sprawdź IPv4 i IPv6 oraz reguły bez śledzenia połączeń w obu kierunkach. [Jak OCI łączy reguły sieciowe](https://docs.oracle.com/en-us/iaas/Content/Network/Concepts/securityrules.htm)

| Gdzie w panelu | Czego oczekujemy | Co zapisać jako dowód | Wynik |
| --- | --- | --- | --- |
| Compute → Instances → app1/app2 → Attached VNICs oraz Networking → VCN → NSG i Security Lists | Dostęp SSH tylko z zatwierdzonych adresów lub bastionu. Brak szerokiej reguły obejmującej SSH | Przypisania kart sieciowych, podsieci i wszystkie odpowiednie reguły ze źródłami | NOT_CHECKED |
| Networking → Load Balancers → Backend Sets oraz reguły load balancera i obu VM | Port 80 na VM dostępny dla load balancera. Oba serwery sprawne. Brak publicznego dostępu do portu 5000 aplikacji i bazy | Port i stan obu serwerów, reguły wejścia VM i wyjścia load balancera oraz porównanie z `DOCKER_PORTS` | NOT_CHECKED |
| Networking → Load Balancers → Listeners oraz wszystkie przypisane NSG i Security Lists | Ruch HTTPS na port 443 jest ograniczony do aktualnych zakresów Cloudflare zgodnie z L7. Pozostałe porty mają uzasadniony zakres | Ustawienia portów i reguły po porównaniu z listą Cloudflare | NOT_CHECKED |
| Identity & Security → Policies oraz Identity Domains → Groups / Dynamic Groups | Konta mają tylko potrzebne uprawnienia w odpowiednim zakresie zasobów | Zasady i przypisania grup po zamaskowaniu identyfikatorów | NOT_CHECKED |
| Compute → Instances → Instance Details → Instance metadata service oraz Monitoring | Tylko IMDSv2 po potwierdzeniu, że obraz i oprogramowanie go obsługują i nie potrzebują v1 | Ustawienia obu instancji i metrykę `InstanceMetadataRequests` przed ewentualną zmianą | NOT_CHECKED |

IAM oznacza zarządzanie tożsamościami i uprawnieniami. VNIC to wirtualna karta sieciowa, a VCN to sieć w OCI. IMDS udostępnia maszynie informacje o instancji. [Oracle Compute i IAM](https://docs.oracle.com/en-us/iaas/Content/Security/Reference/compute_security.htm) · [Oracle Networking](https://docs.oracle.com/en-us/iaas/Content/Security/Reference/networking_security.htm) · [Oracle IMDS](https://docs.oracle.com/en-us/iaas/Content/Compute/Tasks/gettingmetadata.htm) · [Zakresy IP Cloudflare](https://www.cloudflare.com/ips/)

## Krótki pokaz na zajęciach

1. Pokaż odpowiedź publicznego API i wyniki lokalnych sprawdzeń Caddy oraz Gunicorna. W tabeli wskaż punkty CIS Docker 4.1 i 5.13. Jeśli chcesz pokazać procesy na żywo, możesz skorzystać z opcjonalnego pokazu w Dockerze.
2. Jeśli masz wyniki obu VM, porównaj wersję systemu oraz wpisy `SSH_ROOT`, `ENV_MODE` i `TIME`. Bez danych z VM pokaż wynik przykładowy oznaczony jako symulacja.
3. Pokaż, który port publikuje Docker, i zestaw go z regułami w OCI albo z checklistą. Wyjaśnij, dlaczego na dostęp wpływają zarówno NSG, jak i Security Lists oraz po co konto `gha` ma dostęp do Dockera.
