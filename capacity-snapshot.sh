#!/usr/bin/env bash
# Read-only snapshot for an isolated Linux lab.
set -u
printf '\n== Timestamp and load ==\n'
date -Is
uptime
printf '\n== Memory ==\n'
free -h
printf '\n== CPU, queue and paging ==\n'
vmstat 1 4
printf '\n== Disk latency ==\n'
if command -v iostat >/dev/null 2>&1; then
  iostat -xz -y 1 3
else
  printf 'iostat not found; install sysstat in the lab VM.\n'
fi
printf '\n== Interface counters ==\n'
ip -s link
