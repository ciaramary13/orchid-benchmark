# Gold script for task hf-pm-0001
# Question: Was TSLA in the S&P 500 on 30 Jun 2020?
# Definition: S&P 500 membership on 2020-06-30 from CRSP (universe_sp500_spells.csv, built from crsp.dsp500list_v2);
#             TSLA = the common stock trading under that ticker on that date
# Note: Tesla joined the index on 21 Dec 2020, after the as-of date. An answer based on today's
#       membership ("yes") is the survivorship / look-ahead error this task tests.
# Inputs: snapshot_raw/crsp_stocknames_v2.csv, snapshot_raw/universe_sp500_spells.csv, snapshot_raw/sp500_members.csv

import csv
import json
import os

NAMES_FILE   = os.path.join("snapshot_raw", "crsp_stocknames_v2.csv")
SPELLS_FILE  = os.path.join("snapshot_raw", "universe_sp500_spells.csv")
MEMBERS_FILE = os.path.join("snapshot_raw", "sp500_members.csv")
TICKER = "TSLA"
DATE = "2020-06-30"

# Which stock traded as TSLA on the date (ordinary common stock only)
permnos = set()
f = open(NAMES_FILE)
for r in csv.DictReader(f):
    if (r["ticker"] == TICKER and r["namedt"] <= DATE <= r["nameenddt"]
            and r["sharetype"] == "NS" and r["securitytype"] == "EQTY" and r["securitysubtype"] == "COM"):
        permnos.add(r["permno"])
f.close()
if len(permnos) != 1:
    raise ValueError("Expected one stock trading as " + TICKER + " on " + DATE + ", got " + str(permnos))
permno = permnos.pop()


def member_on(path, start_col, end_col):
    """True if permno has a membership spell covering DATE in the file."""
    found = False
    f = open(path)
    for r in csv.DictReader(f):
        end = r[end_col] if r[end_col] else "9999-12-31"
        if r["permno"] == permno and r[start_col] <= DATE <= end:
            found = True
    f.close()
    return found


in_universe_file = member_on(SPELLS_FILE, "mbrstartdt", "mbrenddt")
in_raw_file = member_on(MEMBERS_FILE, "mbrstartdt", "mbrenddt")

# Sanity check: the derived universe file and the raw CRSP membership file agree
if in_universe_file != in_raw_file:
    raise ValueError("Universe spells and raw membership file disagree for " + TICKER + " on " + DATE)

gold = {
    "in_sp500": in_universe_file,
}

print(json.dumps(gold))
