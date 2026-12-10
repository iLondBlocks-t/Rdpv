#!/bin/bash
# Restart the farm control service without killing its supervisor by accident,
# then hand the client /server survival (pause menu is currently open -> one Escape).
export DISPLAY=:99
cd /home/RDP || exit 1
cat > /home/RDP/sup.sh <<'EOS'
#!/bin/bash
while true; do python3 /home/RDP/farmctl.py >> /tmp/farmctl.out 2>&1; sleep 10; done
EOS
chmod +x /home/RDP/sup.sh
echo "=== kill old workers/supervisors ==="
pkill -f '^python3 /home/RDP/farmctl.py'
pkill -f '^python3 /usr/local/bin/farmctl.py'
pkill -f 'while true; do python3'
pkill -f '/home/RDP/sup.sh'
sleep 1
pgrep -af 'farmctl|sup.sh' || echo "all stopped"
echo "=== refresh farmctl ==="
curl -sfL https://raw.githubusercontent.com/iLondBlocks-t/Rdpv/main/scripts/farmctl.py -o /home/RDP/farmctl.py && wc -c < /home/RDP/farmctl.py
echo "=== start supervisor ==="
setsid nohup bash /home/RDP/sup.sh > /dev/null 2>&1 &
sleep 3
pgrep -af 'sup.sh|farmctl.py' | head -4
echo "=== windows ==="
for w in $(xdotool search --name 'Minecraft'); do echo "$w [$(xdotool getwindowname $w)] $(xdotool getwindowgeometry $w | tr '\n' ' ')"; done
echo "=== send /server survival ==="
W=$(xdotool search --name 'Minecraft' | head -1)
echo "using window $W"
xdotool windowactivate --sync "$W" 2>/dev/null
sleep 0.6
xdotool key --clearmodifiers Escape; sleep 0.8
xdotool key --clearmodifiers t; sleep 0.8
xdotool type --delay 50 --clearmodifiers '/server survival'; sleep 0.6
xdotool key Return
sleep 10
echo "=== log tail ==="
tail -3 /tmp/mc.log
echo "BOXFIX-DONE"
