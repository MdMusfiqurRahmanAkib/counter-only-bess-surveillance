"""Stage 1: integrity audit, commissioning detection and causal feature construction.

Reads the vendor-portal export (columns Date, Device_ID, eChargeToday_kWh, eDischargeToday_kWh,
eChargeTotal_kWh, eDischargeTotal_kWh), names the units U1, U2, ... in order of commissioning,
reconciles the daily and cumulative registers and writes the feature tables.

Outputs (in outputs/): raw.pkl, feat.pkl, feat_masked.pkl, commissioning.json, families.json,
tables/T_audit.csv
"""

import json

import numpy as np
import pandas as pd

from settings import data_file, ensure_dirs
from common import build_features, build_unit_features_masked, families

OUT = ensure_dirs()
src = data_file()
print("input:", src)
raw = pd.read_excel(src) if src.suffix.lower() in (".xlsx", ".xls") else pd.read_csv(src)
raw["Date"] = pd.to_datetime(raw["Date"])
raw = raw.rename(
    columns={
        "eChargeToday_kWh": "Ec",
        "eDischargeToday_kWh": "Ed",
        "eChargeTotal_kWh": "EcTot",
        "eDischargeTotal_kWh": "EdTot",
    }
)

# units are numbered by their commissioning date (first day with non-zero charge or discharge)
first_active = raw[(raw.Ec > 0) | (raw.Ed > 0)].groupby("Device_ID").Date.min().sort_values()
UNIT = {dev: f"U{i + 1}" for i, dev in enumerate(first_active.index)}
raw["Unit"] = raw["Device_ID"].map(UNIT)
raw = raw.sort_values(["Unit", "Date"]).reset_index(drop=True)

# ---------------- integrity audit ----------------
rows = []
for u, g in raw.groupby("Unit"):
    full_cal = pd.date_range(g.Date.min(), g.Date.max(), freq="D")
    act = g[(g.Ec > 0) | (g.Ed > 0)]
    comm = act.Date.min()
    rc = (g.EcTot.diff() - g.Ec).iloc[1:].abs()  # reconciliation residual, charge
    rd = (g.EdTot.diff() - g.Ed).iloc[1:].abs()  # reconciliation residual, discharge
    post = g[g.Date >= comm]
    rows.append(
        dict(
            Unit=u,
            Serial=g.Device_ID.iloc[0],
            Days=len(g),
            CalendarComplete=int(len(full_cal) == len(g)),
            Duplicates=int(g.duplicated(["Date"]).sum()),
            Negatives=int((g[["Ec", "Ed", "EcTot", "EdTot"]] < 0).sum().sum()),
            CounterResets=int(((g.EcTot.diff() < -1e-9) | (g.EdTot.diff() < -1e-9)).sum()),
            MaxRecon_Ec=float(rc.max()),
            MaxRecon_Ed=float(rd.max()),
            Commissioning=comm.date().isoformat(),
            ActiveWindowDays=len(post),
            ActiveDays=len(act),
            IdleDaysPost=int(((post.Ec == 0) & (post.Ed == 0)).sum()),
            TotalCharge_kWh=float(g.Ec.sum()),
            TotalDischarge_kWh=float(g.Ed.sum()),
            ERR_lifetime=float(g.Ed.sum() / g.Ec.sum()),
            MeanEc_active=float(post.Ec.mean()),
            MeanEd_active=float(post.Ed.mean()),
            MaxEc=float(g.Ec.max()),
            MaxEd=float(g.Ed.max()),
            DischargeOnlyDays=int(((post.Ed > 0) & (post.Ec == 0)).sum()),
        )
    )
audit = pd.DataFrame(rows)
audit.to_csv(OUT / "tables/T_audit.csv", index=False)
comm = dict(zip(audit.Unit, pd.to_datetime(audit.Commissioning)))

# ---------------- causal features ----------------
feat = build_features(raw, comm)
feat_masked = build_features(raw, comm, builder=build_unit_features_masked)
fam = families(feat)
json.dump(fam, open(OUT / "families.json", "w"), indent=1)
json.dump({k: str(v.date()) for k, v in comm.items()}, open(OUT / "commissioning.json", "w"))
feat.to_pickle(OUT / "feat.pkl")
feat_masked.to_pickle(OUT / "feat_masked.pkl")
raw.to_pickle(OUT / "raw.pkl")

pl = feat[feat.Active == 1].groupby("Unit").Plateau.agg(["sum", "size"])
print(audit.T.to_string())
print("plateau days per unit:", pl["sum"].to_dict(), f"share {pl['sum'].sum() / pl['size'].sum():.3f}")
print({k: len(v) for k, v in fam.items()}, "total", sum(len(v) for v in fam.values()))
