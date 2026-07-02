#!/usr/bin/env python3
"""
Creates three Periodic MetricReportDefinitions on the BMC:
  - AllMetrics_Max  — CollectionFunction: Maximum
  - AllMetrics_Avg  — CollectionFunction: Average
  - AllMetrics_Min  — CollectionFunction: Minimum

Each report:
  - Collects all MetricProperties discovered from the live MetricDefinitions
  - RecurrenceInterval : PT10S  (new entry every 10 seconds)
  - CollectionDuration : PT5M   (compute function over a 5-minute rolling window)
  - AppendLimit        : 1000   (~2.8 hours before wrap)
  - ReportUpdates      : AppendWrapsWhenFull

Credentials are read from secrets.py (gitignored).

Usage:
    python create_three_reports.py            # live run
    python create_three_reports.py --dry-run  # print bodies, no POST
"""

import argparse
import json
import os
import sys

import requests
import urllib3

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from secrets import HOST, USERNAME, PASSWORD

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

TELEMETRY_BASE    = "/redfish/v1/TelemetryService"
METRIC_DEF_PATH   = f"{TELEMETRY_BASE}/MetricDefinitions"
METRIC_REPORT_DEF = f"{TELEMETRY_BASE}/MetricReportDefinitions"
METRIC_REPORT     = f"{TELEMETRY_BASE}/MetricReports"

APPEND_LIMIT   = 1000
REPORT_ACTIONS = ["LogToMetricReportsCollection", "RedfishEvent"]

REPORTS = [
    ("AllMetrics_Max", "Maximum"),
    ("AllMetrics_Avg", "Average"),
    ("AllMetrics_Min", "Minimum"),
]


# ---------------------------------------------------------------------------
# Redfish client (session-token auth)
# ---------------------------------------------------------------------------

class RedfishClient:
    def __init__(self, host, username, password):
        self.host  = host
        self.token = self._get_token(host, username, password)
        print("  Session token acquired.")

    def _get_token(self, host, username, password):
        r = requests.post(
            host + "/redfish/v1/SessionService/Sessions",
            json={"UserName": username, "Password": password},
            verify=False, timeout=30,
        )
        r.raise_for_status()
        token = r.headers.get("X-Auth-Token")
        if not token:
            sys.exit("ERROR: No X-Auth-Token in session response.")
        return token

    @property
    def _headers(self):
        return {"X-Auth-Token": self.token, "Content-Type": "application/json"}

    def get(self, path):
        r = requests.get(self.host + path, headers=self._headers, verify=False, timeout=30)
        r.raise_for_status()
        return r.json()

    def post(self, path, body):
        return requests.post(self.host + path, headers=self._headers, verify=False, json=body, timeout=30)


# ---------------------------------------------------------------------------
# Collect MetricProperties from all MetricDefinitions
# ---------------------------------------------------------------------------

def collect_all_metric_properties(client):
    print("Fetching MetricDefinitions collection ...")
    col     = client.get(METRIC_DEF_PATH)
    members = col.get("Members", [])
    print(f"  Found {len(members)} MetricDefinition entries.")

    seen, all_props = set(), []
    for i, member in enumerate(members, 1):
        defn = client.get(member["@odata.id"])
        for prop in defn.get("MetricProperties", []):
            if prop not in seen:
                seen.add(prop)
                all_props.append(prop)
        print(f"  [{i}/{len(members)}] {defn.get('Id')}  ({len(defn.get('MetricProperties', []))} props)", end="\r")

    print(f"\nTotal unique MetricProperties: {len(all_props)}")
    return all_props


# ---------------------------------------------------------------------------
# Build POST body
# ---------------------------------------------------------------------------

def build_body(report_id, collection_function, metric_properties):
    return {
        "Id":                          report_id,
        "Name":                        report_id,
        "MetricReportDefinitionType":  "Periodic",
        "Schedule": {
            "RecurrenceInterval": "PT10S",
        },
        "ReportActions":  REPORT_ACTIONS,
        "AppendLimit":    APPEND_LIMIT,
        "ReportUpdates":  "AppendWrapsWhenFull",
        "Metrics": [
            {
                "MetricProperties":    metric_properties,
                "CollectionFunction":  collection_function,
                "CollectionTimeScope": "Interval",
                "CollectionDuration":  "PT5M",
            }
        ],
    }


# ---------------------------------------------------------------------------
# Create a single report
# ---------------------------------------------------------------------------

def create_report(client, report_id, body, dry_run):
    print(f"\n{'='*60}")
    print(f"Report: {report_id}")
    print(f"Body:\n{json.dumps(body, indent=2)}")

    if dry_run:
        print("[DRY RUN] Skipping POST.")
        return True

    resp = client.post(METRIC_REPORT_DEF, body)
    print(f"\nHTTP {resp.status_code}")
    try:
        print(json.dumps(resp.json(), indent=2))
    except Exception:
        print(resp.text)

    if resp.status_code == 201:
        print(f"OK '{report_id}' created.")
        print(f"  Definition : {HOST}{METRIC_REPORT_DEF}/{report_id}")
        print(f"  Report     : {HOST}{METRIC_REPORT}/{report_id}")
        return True

    print(f"FAILED '{report_id}' (HTTP {resp.status_code})")
    return False


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true",
                        help="Print bodies without POSTing.")
    args = parser.parse_args()

    client           = RedfishClient(HOST, USERNAME, PASSWORD)
    metric_properties = collect_all_metric_properties(client)
    if not metric_properties:
        sys.exit("ERROR: No MetricProperties found.")

    results = {}
    for report_id, fn in REPORTS:
        body = build_body(report_id, fn, metric_properties)
        results[report_id] = create_report(client, report_id, body, args.dry_run)

    print(f"\n{'='*60}\nSummary:")
    for rid, ok in results.items():
        status = "created" if ok else "FAILED"
        if args.dry_run:
            status = "dry run"
        print(f"  [{status}]  {rid}")


if __name__ == "__main__":
    main()
