#!/usr/bin/env python3
"""
HANARO Judge — License Key Generator  (Admin use only)
Run: python generate_license.py

Key format : HANARO-{TIER}-{YYYYMMDD}-{HMAC16}
SECRET      : HANAROJudge2025_Scoring_License_v1
Tiers       : PRO (50 judges / 1 yr)  |  PREMIUM (100 judges / 1 yr)
"""
import hmac, hashlib, sys
from datetime import datetime, date

# ── Must match server.py _LICENSE_SECRET exactly ──
SECRET = b"HANAROJudge2025_Scoring_License_v1"

TIERS = {
    "1": ("PRO",     "Professional — $149  /  50 judges   /  1 year"),
    "2": ("PREMIUM", "Premium      — $299  /  100 judges  /  1 year"),
}

def _sign(payload: str) -> str:
    return hmac.new(SECRET, payload.encode(), hashlib.sha256).hexdigest()[:16].upper()

def generate(tier: str, expiry: str) -> str:
    """Return a HANARO-{TIER}-{YYYYMMDD}-{HMAC16} key string."""
    tier   = tier.upper()
    expiry = expiry.replace("-", "").upper()   # YYYYMMDD
    payload = f"HANARO-{tier}-{expiry}"
    return f"{payload}-{_sign(payload)}"

def default_expiry() -> str:
    """1 year from today."""
    d = date.today()
    try:
        exp = d.replace(year=d.year + 1)
    except ValueError:                         # Feb 29 → Feb 28
        exp = d.replace(year=d.year + 1, day=28)
    return exp.strftime("%Y-%m-%d")

def main():
    print("\n  ╔══════════════════════════════════════════════╗")
    print("  ║   HANARO Judge — License Key Generator      ║")
    print("  ╚══════════════════════════════════════════════╝\n")

    print("  License Tier:")
    for k, (_, label) in TIERS.items():
        print(f"    {k}. {label}")

    choice = input("\n  Select [1/2]: ").strip()
    if choice not in TIERS:
        print("  Invalid selection."); sys.exit(1)

    tier_code, tier_label = TIERS[choice]

    suggested = default_expiry()
    print(f"\n  Expiry date (YYYY-MM-DD) [default: {suggested}]")
    expiry_input = input("  Date (Enter to use default): ").strip()
    expiry = expiry_input if expiry_input else suggested
    try:
        datetime.strptime(expiry.replace("-", ""), "%Y%m%d")
    except ValueError:
        print("  Invalid date format."); sys.exit(1)

    email   = input("\n  Customer email               : ").strip()
    company = input("  Company / DoJang name        : ").strip()

    key = generate(tier_code, expiry)

    pad = 50
    print(f"\n  ╔{'═'*pad}╗")
    print(f"  ║  License Key Generated{' '*(pad-23)}║")
    print(f"  ╠{'═'*pad}╣")
    print(f"  ║  Tier    : {tier_label:<{pad-12}}║")
    print(f"  ║  Expiry  : {expiry:<{pad-12}}║")
    print(f"  ║  Email   : {email:<{pad-12}}║")
    print(f"  ║  Company : {company:<{pad-12}}║")
    print(f"  ╠{'═'*pad}╣")
    print(f"  ║{' '*pad}║")
    print(f"  ║  {key:<{pad-2}}║")
    if company:
        print(f"  ║  {company:<{pad-2}}║")
    print(f"  ║{' '*pad}║")
    print(f"  ╚{'═'*pad}╝")
    print(f"\n  → Place license.key next to server.py and restart.")
    print(f"    Contents of license.key (2 lines):")
    print(f"      {key}")
    if company:
        print(f"      {company}")
    print()

    save = input("  Write to license.key now? [y/N]: ").strip().lower()
    if save == "y":
        with open("license.key", "w", encoding="utf-8") as f:
            f.write(key + "\n")
            if company:
                f.write(company + "\n")
        print("  ✓ Saved to license.key\n")

if __name__ == "__main__":
    main()
