#!/bin/bash
# One-shot repair + boot for the farm box (runs as RDP inside the :99 desktop session).
set -u
export DISPLAY=:99
cd /home/RDP || exit 1
echo "=== 1. new farmctl ==="
curl -sfL https://raw.githubusercontent.com/iLondBlocks-t/Rdpv/main/scripts/farmctl.py -o /home/RDP/farmctl.py || echo "DOWNLOAD FAILED"
wc -c /home/RDP/farmctl.py
grep -c "POLL = 45" /home/RDP/farmctl.py
echo "=== 2. stop old supervisor + worker ==="
pkill -f 'farmctl.py >> /tmp/farmctl.out'
pkill -f 'while true; do python3'
sleep 1
pkill -f 'farmctl.py'
sleep 1
pgrep -af farmctl || echo "farmctl fully stopped"
echo "=== 3. start new supervisor ==="
setsid nohup bash -c 'while true; do python3 /home/RDP/farmctl.py >> /tmp/farmctl.out 2>&1; sleep 10; done' > /dev/null 2>&1 &
sleep 4
pgrep -af 'farmctl.py' | head -3
tail -3 /tmp/farmctl.log 2>/dev/null
echo "=== 4. boot minecraft with quickPlay ==="
cp -f /usr/local/bin/mcboot-farm.sh /home/RDP/mcboot.sh
sed -i 's|--server crack.restcraft.net --port 25566|--quickPlayMultiplayer crack.restcraft.net:25566|' /home/RDP/mcboot.sh
grep -o 'quickPlayMultiplayer [^ ]*' /home/RDP/mcboot.sh
pkill -f KnotClient
sleep 2
setsid nohup bash /home/RDP/mcboot.sh > /tmp/mc.log 2>&1 &
sleep 8
pgrep -af KnotClient | head -2
echo "=== 5. state ==="
tail -5 /tmp/mc.log 2>/dev/null
echo "BOOT-SCRIPT-DONE"
