#!/bin/bash
# Run the same security check N times with Salt and with Ansible and
# record how long each run takes.   Usage:  bash /opt/scripts/bench.sh 5
N=${1:-5}
export ANSIBLE_CONFIG=/opt/ansible/ansible.cfg
OUT=/opt/reports/bench.txt
now() { python3 -c 'import time; print(time.time())'; }
diff() { python3 -c "print(f'{$2 - $1:.2f}')"; }

echo "===== $(date '+%Y-%m-%d %H:%M:%S')  runs=$N =====" | tee -a "$OUT"
for i in $(seq 1 "$N"); do
  s=$(now); python3 /opt/scripts/check_security.py > /dev/null; e=$(now)
  echo "salt     run $i: $(diff "$s" "$e") s" | tee -a "$OUT"
done
for i in $(seq 1 "$N"); do
  s=$(now); ansible-playbook -i /opt/ansible/inventory.yml /opt/ansible/security_check.yml > /dev/null; e=$(now)
  echo "ansible  run $i: $(diff "$s" "$e") s" | tee -a "$OUT"
done
