#!/usr/bin/env python3
"""
Deletes all three MetricReportDefinitions (AllMetrics_Max/Avg/Min) from the BMC.

Credentials are read from secrets.py (gitignored).

Usage:
    python delete_reports.py
"""

import requests
import urllib3

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from secrets import HOST, USERNAME, PASSWORD

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

TELEMETRY_BASE    = "/redfish/v1/TelemetryService"
METRIC_REPORT_DEF = f"{TELEMETRY_BASE}/MetricReportDefinitions"
REPORTS           = ["AllMetrics_Max", "AllMetrics_Avg", "AllMetrics_Min"]


def get_token():
    r = requests.post(
        HOST + "/redfish/v1/SessionService/Sessions",
        json={"UserName": USERNAME, "Password": PASSWORD},
        verify=False,
    )
    r.raise_for_status()
    return r.headers["X-Auth-Token"]


def main():
    headers = {"X-Auth-Token": get_token()}

    for report in REPORTS:
        r = requests.delete(
            HOST + METRIC_REPORT_DEF + "/" + report,
            headers=headers,
            verify=False,
        )
        status = "OK deleted" if r.status_code == 204 else f"FAILED (HTTP {r.status_code})"
        print(f"  DELETE {report}: {status}")


if __name__ == "__main__":
    main()
