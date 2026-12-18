#!/usr/bin/env bash
# Pokaz ataków i zabezpieczeń QuestLog (tylko własny system, żądania odwracalne).
# Użycie: bash tools/attack-demo.sh [BASE_URL]      (domyślnie https://questlog.com.pl)
# Zmienne: LB_IP=138.2.185.106 (adres load balancera do testu obejścia Cloudflare)
# Każda linia: PASS = obrona działa, FAIL = luka (część FAIL to znane, otwarte punkty z L9).
BASE=${1:-https://questlog.com.pl}
LB_IP=${LB_IP:-138.2.185.106}
pass=0; fail=0
chk() { # opis, oczekiwany kod (lub kilka: 401/429), faktyczny kod [, uwaga]
  if case "/$2/" in *"/$3/"*) true ;; *) false ;; esac; then pass=$((pass+1)); r=PASS; else fail=$((fail+1)); r=FAIL; fi
  printf '%-4s %-52s oczekiwano %-4s jest %-4s %s\n' "$r" "$1" "$2" "$3" "$4"
}
code() { curl -s -o /dev/null -m 10 -w '%{http_code}' "$@" || true; }
login() { code -X POST "$BASE/api/auth/login" -H 'Content-Type: application/json' -d "$1"; }

echo "== Cel: $BASE =="
echo "-- WAF (Cloudflare)"
chk "zwykłe zapytanie" 200 "$(code "$BASE/?q=kot")"
chk "XSS w adresie  ?q=<script>" 403 "$(code -G "$BASE/" --data-urlencode 'q=<script>alert(1)</script>')"
chk "SQLi w adresie  UNION SELECT" 403 "$(code -G "$BASE/" --data-urlencode 'q=1 union select password from users')"

echo "-- Aplikacja"
sqli='{"login":"'"'"' or '"'"'1'"'"'='"'"'1","password":"x"}'
chk "SQLi w body logowania" 401 "$(login "$sqli")"
chk "profil bez tokenu" 401 "$(code "$BASE/api/auth/me")"
chk "konto demo ada / Ada!2026 (P-01)" 401/429 "$(login '{"login":"ada","password":"Ada!2026"}')" "(200 = konta demo na produkcji; 429 = konto zablokowane po próbach)"
chk "JSON niebędący obiektem (P-03)" 400 "$(login '[1,2,3]')" "(500 = luka otwarta)"
chk "page=999999999999999999 (P-05)" 200 "$(code "$BASE/api/posts?page=999999999999999999")" "(500 = luka otwarta)"

echo "-- Rate limit logowania (nieistniejący login, nikogo nie blokuje)"
sleep 11   # okno Cloudflare 10 s
codes=""; for i in 1 2 3 4 5 6 7; do codes="$codes $(login '{"login":"nie_ma_takiego","password":"zlehaslo123"}')"; done
echo "     kody:$codes"
case "$codes" in *429*) pass=$((pass+1)); echo "PASS po serii 429";; *) fail=$((fail+1)); echo "FAIL brak 429";; esac

echo "-- Nagłówki bezpieczeństwa"
h=$(curl -sI -m 10 "$BASE/")
for n in content-security-policy strict-transport-security x-frame-options x-content-type-options; do
  if echo "$h" | grep -qi "^$n:"; then pass=$((pass+1)); echo "PASS $n"; else fail=$((fail+1)); echo "FAIL brak $n"; fi
done

echo "-- Obejście Cloudflare (curl prosto na load balancer)"
for s in http https; do
  chk "$s://$LB_IP (timeout = 000)" 000 "$(curl -sk -o /dev/null -m 5 -w '%{http_code}' "$s://$LB_IP/" || true)"
done

echo; echo "Razem: PASS=$pass FAIL=$fail"
