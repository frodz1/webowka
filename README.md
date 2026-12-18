# QuestLog

[![CI/CD](https://github.com/frodz1/webowka/actions/workflows/ci-cd.yml/badge.svg)](https://github.com/frodz1/webowka/actions/workflows/ci-cd.yml)

Tablica znalezisk (lekki klon Reddita i Wykopu): użytkownicy dodają linki i krótkie teksty, głosują w górę/w dół, a pod każdym wpisem toczy się dyskusja w drzewku komentarzy.

- **Front-end:** React (Vite)
- **Back-end:** Python (Flask), zwykły SQL (psycopg)
- **Baza danych:** PostgreSQL w kontenerze Docker

## Struktura repozytorium

```
code/backend    API Flask, schemat SQL, testy
code/frontend   aplikacja React
tools/          docker-compose i instrukcje uruchomienia
```

## Uruchomienie

```bash
cd tools
docker compose up -d --build
```

Aplikacja: http://localhost:8080 — szczegóły, dane demo i testy w [tools/README.md](tools/README.md).

[Laboratorium L8 — hardening infrastruktury](docs/lab8-hardening.md)

Dokumentacja końcowa i prezentacja: [QuestLog_dokumentacja.pdf](QuestLog_dokumentacja.pdf) · [Final-Questlog.pdf](Final-Questlog.pdf) · [questlog-deployment.tgz](questlog-deployment.tgz) · [scenariusz i lista zadań](docs/prezentacja-final.md) · pokaz ataków: `bash tools/attack-demo.sh`
