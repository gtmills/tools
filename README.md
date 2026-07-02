# BMC Telemetry Tools

Scripts for creating, checking, and deleting Redfish MetricReportDefinitions on an OpenBMC system.

## Setup

**1. Install dependencies:**
```bash
pip install requests urllib3
```

**2. Create `secrets.py` at the repo root** (never committed — gitignored):
```python
HOST     = "https://<your-bmc-hostname>"
USERNAME = "<username>"
PASSWORD = "<password>"
```

---

## Scripts

All scripts live under `telemetry/` and are run from that directory.

### `telemetry/create_three_reports.py`
Discovers all available sensors from the live BMC and creates three Periodic MetricReportDefinitions:

| Report | CollectionFunction | Interval | Duration window |
|---|---|---|---|
| `AllMetrics_Max` | Maximum | 10 s | 5 min rolling |
| `AllMetrics_Avg` | Average | 10 s | 5 min rolling |
| `AllMetrics_Min` | Minimum | 10 s | 5 min rolling |

```bash
cd telemetry
python create_three_reports.py --dry-run   # preview bodies only, no POST
python create_three_reports.py             # live POST to BMC
```

---

### `telemetry/check_reports.py`
Fetches all three MetricReports and prints a sample of values for `Ambient_0_Temp`
to verify that the Max, Avg, and Min values are diverging correctly.

```bash
cd telemetry
python check_reports.py
```

---

### `telemetry/delete_reports.py`
Deletes all three MetricReportDefinitions from the BMC.

```bash
cd telemetry
python delete_reports.py
```

---

## Security

`secrets.py` is listed in `.gitignore` and must **never** be committed.
It holds the BMC hostname, username, and password for your target system.
Create it at the repo root before running any script.
