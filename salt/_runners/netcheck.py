"""Salt runner: run all network checks and append results to a history log."""
import datetime
import subprocess

LOG = "/opt/reports/history.log"
SCRIPTS = [
    "/opt/scripts/check_interfaces.py",
    "/opt/scripts/check_protocols.py",
    "/opt/scripts/check_security.py",
]


def run():
    results = {}
    with open(LOG, "a") as log:
        log.write(f"\n===== {datetime.datetime.now():%Y-%m-%d %H:%M:%S} =====\n")
        for script in SCRIPTS:
            proc = subprocess.run(["python3", script], capture_output=True, text=True)
            log.write(proc.stdout + proc.stderr)
            results[script.split("/")[-1]] = "PASS" if proc.returncode == 0 else "FAIL"
    return results
