#!/bin/bash
# Push the extra protocol configuration (LLDP, OSPF MD5, BGP, DHCP) to every
# device through Salt, one file per device: validate/proto/<device>.cfg
for d in r1 r2 r3 r4 sw1 sw2; do
  echo "===== $d ====="
  salt "$d" napalm.netmiko_config config_file="salt://validate/proto/$d.cfg" --out=txt | tail -3
done
