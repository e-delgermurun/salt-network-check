#!/usr/bin/env python3
"""Security compliance check (ISO/IEC 27002 subset) with Salt.

Reads the same validate/security.yml that the Ansible playbook uses,
runs the needed show commands (default 'show running-config') on every
device through the Salt proxy minions in ONE parallel call, and checks
every control with a regex.
"""
import re
import sys
import time

import salt.client
import yaml

CONTROLS = "/srv/salt/validate/security.yml"
DEFAULT_CMD = "show running-config"


def main():
    with open(CONTROLS) as f:
        spec = yaml.safe_load(f)
    devices, controls = spec["devices"], spec["controls"]
    commands = sorted({c.get("command", DEFAULT_CMD) for c in controls})

    client = salt.client.LocalClient()
    start = time.time()
    # one call, Salt sends it to all proxy minions at the same time
    ret = client.cmd(devices, "net.cli", commands,
                     tgt_type="list", timeout=90)

    rows = []
    for dev in devices:
        data = ret.get(dev)
        if not isinstance(data, dict) or not data.get("result"):
            rows.append((dev, None, [f"no answer: {data}"]))
            continue
        out = data["out"]
        failed = [c["name"] for c in controls
                  if not re.search(c["pattern"],
                                   out.get(c.get("command", DEFAULT_CMD), ""),
                                   re.M)]
        rows.append((dev, len(controls) - len(failed), failed))
    elapsed = time.time() - start

    total = len(controls)
    print(f"\n[SECURITY] {'Device':<8}{'Score':<9}{'%':<8}Failed controls")
    print("-" * 72)
    for dev, ok, failed in rows:
        if ok is None:
            print(f"{'':<11}{dev:<8}{'ERROR':<17}{failed[0]}")
            continue
        pct = 100 * ok / total
        print(f"{'':<11}{dev:<8}{f'{ok}/{total}':<9}{pct:<8.1f}"
              f"{', '.join(failed) if failed else 'all controls passed'}")
    print("-" * 72)
    compliant = sum(1 for r in rows if r[1] == total)
    print(f"{compliant}/{len(rows)} devices fully compliant, "
          f"checked in {elapsed:.1f} s\n")
    sys.exit(0 if compliant == len(rows) else 1)


if __name__ == "__main__":
    main()
