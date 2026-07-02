#!/usr/bin/env python3
"""
Checks the three MetricReports (AllMetrics_Max, AllMetrics_Avg, AllMetrics_Min)
and compares values for a representative sensor to verify divergence.

Credentials are read from secrets.py (gitignored).

Usage:
    python check_reports.py
"""

import json
import requests
import urllib3

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from secrets import HOST, USERNAME, PASSWORD

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

TELEMETRY_BASE = "/redfish/v1/TelemetryService"
METRIC_REPORT  = f"{TELEMETRY_BASE}/MetricReports"
REPORTS        = ["AllMetrics_Max", "AllMetrics_Avg", "AllMetrics_Min"]
SENSOR         = "/redfish/v1/Chassis/chassis/Sensors/temperature_Ambient_0_Temp"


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
        r = requests.get(
            HOST + METRIC_REPORT + "/" + report,
            headers=headers,
            verify=False,
        )
        data       = r.json()
        all_values = data.get("MetricValues", [])
        sensor_values = [v for v in all_values if v.get("MetricProperty") == SENSOR]

        print(f"--- {report} ---")
        print(f"  HTTP               : {r.status_code}")
        print(f"  Timestamp          : {data.get('Timestamp', 'N/A')}")
        print(f"  Total MetricValues : {len(all_values)}")
        print(f"  Ambient_0_Temp entries: {len(sensor_values)}")
        for v in sensor_values[-5:]:
            print(f"    {v['Timestamp']}  value={v['MetricValue']}")
        print()


if __name__ == "__main__":
    main()
