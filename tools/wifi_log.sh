#!/usr/bin/env bash
# wifi_log.sh — ping the router once a second, around the clock, and log it.
# Author: Pito Salas and Claude Code
# Open Source Under MIT license
#
# Cron starts this every minute; the lock makes every start but the first exit
# at once, so the logger comes back within a minute of a crash or a reboot.
#
# Writes ~/wifi-log/YYYY-MM-DD.log, one line per event:
#   HH:MM:SS <ping reply, "no answer yet", or ping error>
#   HH:MM:SS LINK <access point, frequency, signal, bit rate>   (every 10 s)
# Ping numbers its requests, so a late reply can be matched to its request.
# Older days are compressed; logs are deleted after KEEP_DAYS.

PATH=/usr/sbin:/usr/bin:/sbin:/bin  # cron's own PATH has no iw
LOG_DIR="$HOME/wifi-log"
IFACE=wlan0
LINK_EVERY_S=10
KEEP_DAYS=30

mkdir -p "$LOG_DIR"
exec 9>"$LOG_DIR/.lock"
flock -n 9 || exit 0

router=$(ip -4 route show default dev "$IFACE" | awk '{print $3; exit}')
[ -n "$router" ] || exit 0

log_link() {
  while kill -0 $$ 2>/dev/null; do
    echo "LINK $(iw dev "$IFACE" link | grep -E 'Connected|Not connected|freq|signal|tx bitrate' | tr -s '\t\n ' ' ')"
    sleep "$LINK_EVERY_S"
  done
}

tidy() {
  while kill -0 $$ 2>/dev/null; do
    find "$LOG_DIR" -name '*.log' ! -name "$(date +%F).log" -mmin +60 -exec gzip -q {} +
    find "$LOG_DIR" -name '*.log.gz' -mtime +"$KEEP_DAYS" -delete
    sleep 3600
  done
}

# ping and gawk keep the lock, so if only this script is killed they go on
# logging and cron does not start a second logger. The helpers drop it (9>&-).
tidy 9>&- &
{
  log_link 9>&- &
  link_pid=$!
  ping -O "$router" 2>&1
  kill "$link_pid"
} | gawk -v dir="$LOG_DIR" '{
  file = dir "/" strftime("%Y-%m-%d") ".log"
  if (file != last) { if (last) close(last); last = file }
  print strftime("%H:%M:%S"), $0 >> file
  fflush(file)
}'
