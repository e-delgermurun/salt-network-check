#!/usr/bin/env python3
"""Run NAPALM compliance checks on all devices and print a summary."""
import json
import os
import sys
import time
from datetime import datetime

import salt.client

DEVICES = ["r1", "r2", "r3", "sw1", "r4", "sw2"]
REPORT_DIR = "/opt/reports"


def failures(node, path):
    """Walk a NAPALM compliance node and return readable failure lines."""
    lines = []
    for key, val in node.get("present", {}).items():
        if val.get("complies"):
            continue
        p = path + [str(key)]
        if val.get("nested"):
            lines += failures(val.get("diff", {}), p)
        else:
            lines.append(f"{'/'.join(p)}: expected={val.get('expected_value')} "
                         f"actual={val.get('actual_value')}")
    for key in node.get("missing", []):
        lines.append(f"{'/'.join(path + [str(key)])}: MISSING")
    return lines


def main():
    client = salt.client.LocalClient()
    start = time.time()
    rows, full = [], {}

    for dev in DEVICES:
        ret = client.cmd(dev, "napalm.compliance_report",
                         [f"salt://validate/{dev}.yml"], timeout=90)
        data = ret.get(dev)
        if not isinstance(data, dict):
            rows.append((dev, "ERROR", [f"no answer: {data}"]))
            continue
        report = data.get("out", data)
        full[dev] = report
        fails = []
        for getter, res in report.items():
            if isinstance(res, dict) and not res.get("complies", True):
                fails += failures(res, [getter])
        rows.append((dev, "PASS" if report.get("complies") else "FAIL", fails))

    elapsed = time.time() - start
    print(f"\n{'Device':<8}{'Result':<8}Details")
    print("-" * 72)
    for dev, status, fails in rows:
        print(f"{dev:<8}{status:<8}{fails[0] if fails else 'all checks passed'}")
        for line in fails[1:]:
            print(f"{'':<16}{line}")
    print("-" * 72)
    passed = sum(1 for r in rows if r[1] == "PASS")
    print(f"{passed}/{len(rows)} devices compliant, checked in {elapsed:.1f} s")

    os.makedirs(REPORT_DIR, exist_ok=True)
    name = datetime.now().strftime("report-%Y%m%d-%H%M%S.json")
    with open(os.path.join(REPORT_DIR, name), "w") as f:
        json.dump(full, f, indent=2, default=str)
    print(f"Full report saved: reports/{name}\n")
    sys.exit(0 if passed == len(rows) else 1)


if __name__ == "__main__":
    main()
