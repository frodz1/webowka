#!/bin/sh
# Audyt tylko do odczytu. Argument opcjonalny: kontekst połączenia dla sshd -T -C.
export LC_ALL=C

result() {
  printf '%s | %s | oczekiwano=%s | zaobserwowano=%s | odniesienie=%s\n' \
    "$1" "$2" "$3" "$4" "$5"
}

kernel=$(uname -s 2>/dev/null) || kernel=
if [ "$kernel" != Linux ]; then
  result SYSTEM NOT_CHECKED 'Linux na app1 lub app2' "${kernel:-brak odczytu}" \
    'zaloguj się przez SSH na właściwą VM i uruchom audyt tam'
  exit 1
fi

compare() (
  status=NOT_CHECKED
  if [ -n "$3" ]; then
    status=FAIL
    [ "$2" = "$3" ] && status=PASS
  fi
  result "$1" "$status" "$2" "${3:-brak odczytu}" "$4"
)

os_field() {
  awk -F= -v key="$1" '$1 == key { gsub(/^"|"$/, "", $2); print $2; exit }' /etc/os-release
}

os_id=$(os_field ID 2>/dev/null)
os_version=$(os_field VERSION_ID 2>/dev/null)
arch=$(uname -m 2>/dev/null)
system="${os_id:-?} ${os_version:-?} / ${arch:-?}"
if [ -z "$os_id" ] || [ -z "$os_version" ] || [ -z "$arch" ]; then
  system_status=NOT_CHECKED
elif [ "$arch" = aarch64 ] || [ "$arch" = arm64 ]; then
  system_status=PASS
else
  system_status=FAIL
fi
result SYSTEM "$system_status" 'znana dystrybucja, wersja i ARM64' "$system" 'inwentaryzacja L8'

ssh_ref='Oracle OCI Compute Security, OpenSSH sshd(8)'
ssh_context=${1:-}
ssh_value() {
  printf '%s\n' "$ssh_config" | awk -v key="$1" '$1 == key { print $2; exit }'
}

ssh_check() (
  actual=$(ssh_value "$2")
  if [ -z "$ssh_context" ] && [ -n "$actual" ]; then
    result "$1" MANUAL "$3" "$actual (ustawienie globalne, bez Match)" "$ssh_ref"
  else
    compare "$1" "$3" "$actual" "$ssh_ref"
  fi
)

if [ -n "$ssh_context" ]; then
  scope='podany kontekst połączenia'
  set -- -C "$ssh_context"
else
  scope='ustawienia globalne'
  set --
fi
ssh_config=$(/usr/sbin/sshd -T "$@" 2>/dev/null) || ssh_config=
ssh_check SSH_ROOT permitrootlogin no
ssh_check SSH_PASSWORD passwordauthentication no
ssh_check SSH_EMPTY_PASSWORD permitemptypasswords no
ssh_check SSH_INTERACTIVE kbdinteractiveauthentication no
ssh_check SSH_KEY pubkeyauthentication yes
if [ -n "$ssh_config" ]; then
  access_lists=$(printf '%s\n' "$ssh_config" | awk '
    $1 ~ /^(allow|deny)(users|groups)$/ { printf "%s; ", $0 }
  ')
  result SSH_ACCESS MANUAL 'dozwolone konta i źródła, sprawdzone reguły Match' \
    "port=$(ssh_value port), metody=$(ssh_value authenticationmethods), $scope, ${access_lists:-brak list Allow/Deny}" "$ssh_ref"
else
  result SSH_ACCESS NOT_CHECKED 'dozwolone konta i źródła' 'brak wyniku sshd -T' "$ssh_ref"
fi

apt_read() {
  tool=$1
  shift
  "$tool" -o Dir::Cache::pkgcache= -o Dir::Cache::srcpkgcache= "$@"
}

audit_apt() {
  apt_ref='Oracle OCI Compute Security, Ubuntu/Debian Security'
  index_expected='wszystkie odczytane listy security z ostatnich 7 dni'
  package_expected='0 kandydatów security w symulacji APT'
  case "$os_id" in
    ubuntu|debian) ;;
    '')
      result APT_INDEX NOT_CHECKED "$index_expected" 'nie ustalono systemu' "$apt_ref"
      result APT_SECURITY NOT_CHECKED "$package_expected" 'nie ustalono systemu' "$apt_ref"
      return ;;
    *)
      result APT_INDEX NOT_APPLICABLE 'listy APT dla Ubuntu/Debiana' "$system" "$apt_ref"
      result APT_SECURITY MANUAL 'sprawdź poprawki narzędziem wykrytego systemu' "$system" "$apt_ref"
      return ;;
  esac

  now=$(date +%s 2>/dev/null) || now=
  indexes=0
  oldest=0
  incomplete=
  stale=
  for index in /var/lib/apt/lists/*-security_InRelease /var/lib/apt/lists/*-security_Release; do
    [ -e "$index" ] || continue
    if [ ! -r "$index" ] || ! stamp=$(stat -c %Y "$index" 2>/dev/null) || [ -z "$now" ]; then
      incomplete=yes
      continue
    fi
    indexes=$((indexes + 1))
    age=$((now - stamp))
    [ "$age" -le "$oldest" ] || oldest=$age
    if [ "$age" -lt 0 ] || [ "$age" -gt 604800 ]; then
      stale=yes
    fi
  done

  if [ "$indexes" -eq 0 ] || [ -n "$incomplete" ]; then
    result APT_INDEX NOT_CHECKED "$index_expected" "odczytane listy=$indexes, brak pełnego odczytu" "$apt_ref"
    result APT_SECURITY NOT_CHECKED "$package_expected" 'brak pełnego odczytu list security' "$apt_ref"
    return
  fi

  freshness=PASS
  [ -z "$stale" ] || freshness=FAIL
  result APT_INDEX "$freshness" "$index_expected" \
    "listy=$indexes, najstarsza ma $((oldest / 86400)) dni; zegar lub wiek spoza zakresu: ${stale:-nie}" "$apt_ref"

  if ! policy=$(apt_read apt-cache policy 2>/dev/null) ||
    ! printf '%s\n' "$policy" | grep -Eq '^[[:space:]]+release .*a=[^,]+-security(,|$)'; then
    result APT_SECURITY NOT_CHECKED "$package_expected" 'APT nie widzi źródła security w lokalnej pamięci' "$apt_ref"
    return
  fi
  if ! upgrades=$(apt_read apt-get -s --with-new-pkgs upgrade 2>/dev/null); then
    result APT_SECURITY NOT_CHECKED "$package_expected" 'symulacja APT niedostępna' "$apt_ref"
    return
  fi
  if ! packages=$(printf '%s\n' "$upgrades" | awk '
    /^Inst / && / (Ubuntu[^ ]*|Debian(-Security)?):[^ ]*-security([ \/,)]|$)/ { printf "%s ", $2 }
  '); then
    result APT_SECURITY NOT_CHECKED "$package_expected" 'nie udało się odczytać wyniku APT' "$apt_ref"
  elif [ -n "$stale" ]; then
    result APT_SECURITY MANUAL "$package_expected" "stare listy lub niewłaściwy zegar, kandydaci: ${packages:-brak w symulacji}" "$apt_ref"
  elif [ -n "$packages" ]; then
    result APT_SECURITY FAIL "$package_expected" "$packages" "$apt_ref"
  else
    result APT_SECURITY PASS "$package_expected" '0 w lokalnej symulacji' "$apt_ref"
  fi
}
audit_apt

# Zainstalowana poprawka jądra lub libc działa dopiero po restarcie.
case "$os_id" in
  ubuntu|debian)
    if [ -e /var/run/reboot-required ]; then
      pkgs=$(sort -u /var/run/reboot-required.pkgs 2>/dev/null | tr '\n' ' ')
      result REBOOT FAIL 'brak oczekującego restartu' "wymagany przez: ${pkgs:-brak listy}; jądro $(uname -r)" \
        'CIS Ubuntu 24.04, 1.2.2.1'
    else
      result REBOOT PASS 'brak oczekującego restartu' "brak; jądro $(uname -r)" 'CIS Ubuntu 24.04, 1.2.2.1'
    fi ;;
esac

# Od poprawki F-01 (L9) sekrety zapisuje tylko skrypt roota questlog-deploy.
env_file=/etc/questlog/.env
env_ref='QuestLog, L9 F-01'
env_metadata=
if [ -f "$env_file" ] && [ ! -L "$env_file" ]; then
  env_metadata=$(stat -c '%a %U' "$env_file" 2>/dev/null) || env_metadata=
fi
compare ENV_MODE 600 "${env_metadata%% *}" "$env_ref"
compare ENV_OWNER root "${env_metadata#* }" "$env_ref"
if [ -e /opt/questlog/tools/.env ]; then
  result ENV_LEGACY FAIL 'brak starego .env w checkoucie runnera' 'istnieje /opt/questlog/tools/.env' "$env_ref"
else
  result ENV_LEGACY PASS 'brak starego .env w checkoucie runnera' 'brak' "$env_ref"
fi
gha_sudo=$(sudo -l -U gha 2>/dev/null | sed -n '/may run/,$p' | sed '1d; s/^ *//' | tr '\n' ';')
compare GHA_SUDO '(root) NOPASSWD: /usr/local/sbin/questlog-deploy;' "$gha_sudo" "$env_ref"

docker_local() {
  docker --host unix:///var/run/docker.sock "$@"
}

socket_ref='CIS Docker v1.9.0, 3.15 i 3.16'
socket=
if [ -S /var/run/docker.sock ]; then
  socket=$(stat -Lc '%a %U:%G' /var/run/docker.sock 2>/dev/null) || socket=
fi
compare DOCKER_SOCKET_OWNER root:docker "${socket#* }" "$socket_ref"
socket_mode=${socket%% *}
case "$socket_mode" in
  '') socket_status=NOT_CHECKED ;;
  [0246][0246]0) socket_status=PASS ;;
  *) socket_status=FAIL ;;
esac
result DOCKER_SOCKET_MODE "$socket_status" '660 lub węższy tryb' "${socket_mode:-brak odczytu}" "$socket_ref"

group_expected='runner gha poza grupą docker (F-01), inni członkowie tylko zatwierdzeni'
group_ref='CIS Docker v1.9.0, 1.1.2; L9 F-01'
if group=$(getent group docker 2>/dev/null) && runner_groups=$(id -Gn gha 2>/dev/null); then
  case " $runner_groups " in
    *' docker '*) group_status=FAIL ;;
    *) [ -z "${group##*:}" ] && group_status=PASS || group_status=MANUAL ;;
  esac
  result DOCKER_GROUP "$group_status" "$group_expected" \
    "dodatkowi członkowie: ${group##*:}; grupy gha: $runner_groups" "$group_ref"
else
  result DOCKER_GROUP NOT_CHECKED "$group_expected" 'brak pełnego odczytu grupy lub konta gha' "$group_ref"
fi

docker_version=$(docker_local version --format '{{.Server.Version}}' 2>/dev/null) || docker_version=
if [ -n "$docker_version" ]; then
  result DOCKER_ACCESS PASS 'lokalny Docker odpowiada kontu audytu' "wersja $docker_version" "$group_ref"
else
  result DOCKER_ACCESS NOT_CHECKED 'lokalny Docker odpowiada kontu audytu' 'brak odczytu wersji demona' "$group_ref"
fi

docker_security=$(docker_local info --format '{{range .SecurityOptions}}{{println .}}{{end}}' 2>/dev/null) || docker_security=
docker_option() {
  printf '%s\n' "$docker_security" | awk -v names="$1" '
    $0 ~ "^name=(" names ")(,|$)" { printf "%s%s", sep, $0; sep="," }
  '
}

seccomp=
lsm=
if [ -z "$docker_security" ] || ! seccomp=$(docker_option seccomp 2>/dev/null) ||
  ! lsm=$(docker_option 'apparmor|selinux' 2>/dev/null); then
  seccomp_status=NOT_CHECKED
  lsm_status=NOT_CHECKED
else
  seccomp_status=FAIL
  lsm_status=FAIL
  case "$seccomp" in
    *profile=unconfined*) ;;
    name=seccomp*) seccomp_status=PASS ;;
  esac
  [ -z "$lsm" ] || lsm_status=PASS
fi
result SECCOMP "$seccomp_status" 'Docker zgłasza obsługę filtra seccomp' \
  "${seccomp:-brak wpisu lub odczytu}" 'CIS Docker v1.9.0, 5.22 (sprawdzenie częściowe)'
result DOCKER_LSM "$lsm_status" 'Docker zgłasza AppArmor lub SELinux' \
  "${lsm:-brak wpisu lub odczytu}" 'CIS Docker v1.9.0, 5.2 i 5.3 (sprawdzenie częściowe)'

firewall_state() (
  pattern=$1
  shift
  if values=$("$@" 2>/dev/null); then
    if printf '%s\n' "$values" | grep -Eq "$pattern"; then
      printf 'aktywny lub ma reguły'
    else
      printf 'bez aktywnych reguł'
    fi
  else
    printf 'brak odczytu'
  fi
)

ufw=$(firewall_state '^Status: active$' ufw status)
firewalld=$(firewall_state '^running$' firewall-cmd --state)
nftables=$(firewall_state 'hook (input|forward|prerouting)' nft list ruleset)
iptables4=$(firewall_state '^(-A |:[^ ]+ (DROP|REJECT) )' iptables-save)
iptables6=$(firewall_state '^(-A |:[^ ]+ (DROP|REJECT) )' ip6tables-save)
fw_status=NOT_CHECKED
for observation in "$ufw" "$firewalld" "$nftables" "$iptables4" "$iptables6"; do
  [ "$observation" = 'brak odczytu' ] || fw_status=MANUAL
done
result FIREWALL "$fw_status" 'sprawdzone reguły wejścia i przekazywania ruchu Dockera' \
  "UFW=$ufw, firewalld=$firewalld, nftables=$nftables, iptables IPv4=$iptables4, iptables IPv6=$iptables6" \
  'Oracle OCI Networking Security, Docker Packet filtering and firewalls'

list_result() (
  check=$1 expected=$2 reference=$3
  shift 3
  if items=$("$@" 2>/dev/null) && listing=$(printf '%s\n' "$items" | paste -sd ';' - 2>/dev/null); then
    result "$check" MANUAL "$expected" "${listing:-brak wpisów}" "$reference"
  else
    result "$check" NOT_CHECKED "$expected" 'brak odczytu' "$reference"
  fi
)

list_result PORTS 'SSH i tylko potrzebne usługi, sprawdź źródła w OCI' \
  'Oracle OCI Networking Security' ss -H -lntu
list_result DOCKER_PORTS 'tylko frontend publikuje port 80 w QuestLog na VM' \
  'CIS Docker v1.9.0, 5.9' docker_local ps --format '{{.Names}} {{.Ports}}'

clock_sync=$(timedatectl show -p NTPSynchronized --value 2>/dev/null) || clock_sync=
time_ref='systemd timedatectl, Oracle OCI NTP Service'
case "$clock_sync" in
  yes|no) compare TIME yes "$clock_sync" "$time_ref" ;;
  *) result TIME NOT_CHECKED 'zegar zsynchronizowany (NTPSynchronized=yes)' \
    "${clock_sync:-brak odczytu}" "$time_ref" ;;
esac
