#!/usr/bin/env python3
"""Check OSPF neighbours, VLANs, trunks, LLDP cabling, OSPF authentication,
BGP neighbours and DHCP pools against validate/protocols.yml."""
import re
import sys
import time

import salt.client
import yaml

EXPECTED = "/srv/salt/validate/protocols.yml"
OSPF_RE = re.compile(r"^\s*(\d+\.\d+\.\d+\.\d+)\s+\d+\s+(\S+)", re.M)
VLAN_RE = re.compile(r"^\s*(\d+)\s+(\S+)\s+(?:active|act/\S+|suspended)", re.M)
TRUNK_RE = re.compile(r"^\s*(\S+)\s+\S+\s+\S+\s+trunking", re.M)
# Device ID / Local Intf / Hold-time / Capability (optional) / Port ID
LLDP_RE = re.compile(r"^(\S+)\s+((?:Et|Gi|Fa)\S+)\s+\d+\s+(?:[A-Z,]+\s+)?(\S+)\s*$", re.M)
# Neighbor  V  AS  MsgRcvd ... Up/Down  State/PfxRcd (a number = Established)
BGP_RE = re.compile(r"^(\d+\.\d+\.\d+\.\d+)\s+4\s+\d+\s.*\s(\S+)\s*$", re.M)
DHCP_RE = re.compile(r"^Pool (\S+) :", re.M)
OSPF_IF_HDR = re.compile(r"^(\S+) is (?:up|down|administratively down), line protocol", re.M)


def ospf_auth_interfaces(text):
    """Return the interfaces whose OSPF block says MD5 authentication is on."""
    heads = list(OSPF_IF_HDR.finditer(text))
    found = set()
    for i, h in enumerate(heads):
        end = heads[i + 1].start() if i + 1 < len(heads) else len(text)
        if re.search(r"(Message digest|Cryptographic) authentication enabled",
                     text[h.start():end]):
            found.add(h.group(1))
    return found


def cli(client, dev, cmd):
    ret = client.cmd(dev, "net.cli", [cmd], timeout=60).get(dev)
    if not isinstance(ret, dict) or not ret.get("result"):
        raise RuntimeError(f"no answer: {ret}")
    return ret["out"][cmd]


def check(client, dev, exp):
    fails = []
    if "ospf_neighbors" in exp:
        actual = dict(OSPF_RE.findall(cli(client, dev, "show ip ospf neighbor")))
        for nid in exp["ospf_neighbors"]:
            state = actual.get(nid)
            if state is None:
                fails.append(f"ospf neighbor {nid}: MISSING")
            elif not state.startswith("FULL"):
                fails.append(f"ospf neighbor {nid}: state={state}, expected FULL")
    if "vlans" in exp:
        actual = {int(v): n for v, n in VLAN_RE.findall(cli(client, dev, "show vlan brief"))}
        for vid, name in exp["vlans"].items():
            if vid not in actual:
                fails.append(f"vlan {vid}: MISSING")
            elif actual[vid] != name:
                fails.append(f"vlan {vid}: name={actual[vid]}, expected {name}")
    if "trunks" in exp:
        actual = set(TRUNK_RE.findall(cli(client, dev, "show interfaces trunk")))
        for port in exp["trunks"]:
            if port not in actual:
                fails.append(f"trunk {port}: NOT TRUNKING")
    if "lldp_neighbors" in exp:
        actual = {}
        for dev_id, local, _port in LLDP_RE.findall(cli(client, dev, "show lldp neighbors")):
            actual[local] = dev_id.split(".")[0]          # r2.lab -> r2
        for local, name in exp["lldp_neighbors"].items():
            seen = actual.get(local)
            if seen is None:
                fails.append(f"lldp {local}: NO NEIGHBOR, expected {name}")
            elif seen != name:
                fails.append(f"lldp {local}: neighbor={seen}, expected {name}")
    if "ospf_auth" in exp:
        actual = ospf_auth_interfaces(cli(client, dev, "show ip ospf interface"))
        for intf in exp["ospf_auth"]:
            if intf not in actual:
                fails.append(f"ospf auth {intf}: NOT ENABLED")
    if "bgp_neighbors" in exp:
        actual = dict(BGP_RE.findall(cli(client, dev, "show ip bgp summary")))
        for nbr in exp["bgp_neighbors"]:
            state = actual.get(nbr)
            if state is None:
                fails.append(f"bgp neighbor {nbr}: MISSING")
            elif not state.isdigit():
                fails.append(f"bgp neighbor {nbr}: state={state}, expected Established")
    if "dhcp_pools" in exp:
        actual = set(DHCP_RE.findall(cli(client, dev, "show ip dhcp pool")))
        for pool in exp["dhcp_pools"]:
            if pool not in actual:
                fails.append(f"dhcp pool {pool}: MISSING")
    return fails


def main():
    with open(EXPECTED) as f:
        expected = yaml.safe_load(f)
    client = salt.client.LocalClient()
    start = time.time()
    rows = []
    for dev, exp in expected.items():
        try:
            fails = check(client, dev, exp)
            rows.append((dev, "FAIL" if fails else "PASS", fails))
        except RuntimeError as err:
            rows.append((dev, "ERROR", [str(err)]))

    print(f"\n[PROTOCOLS] {'Device':<8}{'Result':<8}Details")
    print("-" * 72)
    for dev, status, fails in rows:
        print(f"{'':<12}{dev:<8}{status:<8}{fails[0] if fails else 'all checks passed'}")
        for line in fails[1:]:
            print(f"{'':<28}{line}")
    print("-" * 72)
    passed = sum(1 for r in rows if r[1] == "PASS")
    print(f"{passed}/{len(rows)} devices compliant, checked in {time.time() - start:.1f} s\n")
    sys.exit(0 if passed == len(rows) else 1)


if __name__ == "__main__":
    main()
