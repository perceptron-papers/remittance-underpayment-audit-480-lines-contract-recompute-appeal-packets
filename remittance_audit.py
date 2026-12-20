"""Clinic remittance underpayment audit, run inside a Floo sandbox.

Phase 1 seeds simulated contracted fee schedules for 3 payers and 480
remittance claim lines, recomputes the contracted allowed amount per line
(fee x payer factor x units), and classifies every short payment. Phase 2,
after a simulated human approval file is copied in, writes one appeal
packet per payer and scores the audit against the planted truth.
Zero model calls. All data simulated; no patient data of any kind.
"""
import hashlib, json, os, random, sys, time
from collections import Counter, defaultdict

FEES = {"99213": 92.0, "99214": 131.0, "99215": 183.0, "93000": 18.0,
        "85025": 11.0, "80053": 15.0, "36415": 3.0, "96372": 16.0}  # simulated $
PAYER_FACTOR = {"payer_a": 1.00, "payer_b": 0.92, "payer_c": 1.08}
WORK = "/work"

def seed():
    rng = random.Random(20261221)
    payers, codes = sorted(PAYER_FACTOR), sorted(FEES)
    claims = []
    for i in range(480):
        claims.append({"claim": f"CLM-{i:04d}", "payer": payers[i % 3],
                       "code": codes[i % len(codes)], "units": 1 + (i % 3)})
    order = list(range(480)); rng.shuffle(order)
    planted = {}
    for idx in order[:34]: planted[idx] = "paid_below_contract"
    for idx in order[34:56]:
        planted[idx] = "units_short_paid"; claims[idx]["units"] = max(2, claims[idx]["units"])
    for idx in order[56:72]: planted[idx] = "denied_as_bundled"
    for idx in order[72:84]: planted[idx] = "paid_above_contract"
    remits = defaultdict(list)
    for i, c in enumerate(claims):
        allowed = round(FEES[c["code"]] * PAYER_FACTOR[c["payer"]] * c["units"], 2)
        kind = planted.get(i)
        paid, units_paid, status = allowed, c["units"], "paid"
        if kind == "paid_below_contract": paid = round(allowed * 0.85, 2)
        elif kind == "units_short_paid":
            units_paid = 1
            paid = round(FEES[c["code"]] * PAYER_FACTOR[c["payer"]], 2)
        elif kind == "denied_as_bundled":
            paid, units_paid, status = 0.0, 0, "denied_bundled"
        elif kind == "paid_above_contract": paid = round(allowed * 1.10, 2)
        remits[c["payer"]].append({"claim": c["claim"], "code": c["code"],
                                   "units_paid": units_paid, "status": status,
                                   "paid": paid})
    os.makedirs(f"{WORK}/remittances", exist_ok=True)
    json.dump(claims, open(f"{WORK}/claims.json", "w"), indent=1)
    json.dump({"fees": FEES, "payer_factor": PAYER_FACTOR},
              open(f"{WORK}/contract.json", "w"), indent=1)
    for payer, rows in remits.items():
        json.dump(rows, open(f"{WORK}/remittances/{payer}.json", "w"), indent=1)
    json.dump({claims[i]["claim"]: k for i, k in planted.items()},
              open(f"{WORK}/planted_truth.json", "w"), indent=1)
    return claims

def phase1():
    t0 = time.perf_counter()
    claims = seed()
    contract = json.load(open(f"{WORK}/contract.json"))
    remit = {}
    for fname in sorted(os.listdir(f"{WORK}/remittances")):
        for row in json.load(open(f"{WORK}/remittances/{fname}")):
            remit[row["claim"]] = row
    flagged = {}
    for c in claims:
        allowed = round(contract["fees"][c["code"]] *
                        contract["payer_factor"][c["payer"]] * c["units"], 2)
        row = remit[c["claim"]]
        if row["status"] == "denied_bundled":
            reason = "denied_as_bundled"
        elif row["units_paid"] < c["units"]:
            reason = "units_short_paid"
        elif row["paid"] < allowed - 0.01:
            reason = "paid_below_contract"
        elif row["paid"] > allowed + 0.01:
            reason = "paid_above_contract"
        else:
            continue
        flagged[c["claim"]] = {"claim": c["claim"], "payer": c["payer"],
                               "code": c["code"], "units": c["units"],
                               "reason": reason, "allowed": allowed,
                               "paid": row["paid"],
                               "difference": round(allowed - row["paid"], 2)}
    queue = {"lines_audited": len(claims), "flagged": flagged,
             "recoverable": round(sum(v["difference"] for v in flagged.values()
                                      if v["difference"] > 0), 2),
             "owed_back": round(-sum(v["difference"] for v in flagged.values()
                                     if v["difference"] < 0), 2),
             "by_reason": dict(Counter(v["reason"] for v in flagged.values()))}
    json.dump(queue, open(f"{WORK}/approval_queue.json", "w"), indent=1)
    print(json.dumps({"phase": 1, "lines": len(claims), "flagged": len(flagged),
                      "by_reason": queue["by_reason"],
                      "recoverable": queue["recoverable"],
                      "owed_back": queue["owed_back"],
                      "audit_s": round(time.perf_counter() - t0, 4)}))

def phase2():
    t0 = time.perf_counter()
    queue = json.load(open(f"{WORK}/approval_queue.json"))
    approval = json.load(open(f"{WORK}/approvals.json"))
    assert approval["decision"] == "appeal", approval
    packets = defaultdict(list)
    for v in queue["flagged"].values():
        packets[v["payer"]].append(v)
    os.makedirs(f"{WORK}/packets", exist_ok=True)
    manifest = {}
    for payer, rows in sorted(packets.items()):
        rows.sort(key=lambda r: r["claim"])
        body = json.dumps(rows, indent=1, sort_keys=True)
        open(f"{WORK}/packets/{payer}.json", "w").write(body)
        manifest[payer] = {"lines": len(rows),
                           "net_difference": round(sum(r["difference"] for r in rows), 2),
                           "sha256": hashlib.sha256(body.encode()).hexdigest()[:16]}
    truth = json.load(open(f"{WORK}/planted_truth.json"))
    found = {k: v["reason"] for k, v in queue["flagged"].items()}
    score = {"true_positives": sum(1 for k in truth if found.get(k) == truth[k]),
             "false_positives": sum(1 for k in found if k not in truth),
             "false_negatives": sum(1 for k in truth if k not in found),
             "reason_matches": sum(1 for k in truth if found.get(k) == truth[k])}
    print(json.dumps({"phase": 2, "packets": manifest, "score": score,
                      "phase2_s": round(time.perf_counter() - t0, 4)}))

if __name__ == "__main__":
    {"phase1": phase1, "phase2": phase2}[sys.argv[1]]()
