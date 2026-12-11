"""
One-time test: can eBay's search filter raw cards by Card Condition (Near Mint or Better /
Excellent / Very Good / Poor), and what share of each player's raw listings is in each?

  python tools/condition_test.py "Aaron Judge" "LeBron James" ...
"""
import json, os, sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from ebay import Ebay  # noqa: E402
from tools.check_item import _NoStore  # noqa: E402

CAT = "261328"
BASE = "conditionIds:{4000},buyingOptions:{FIXED_PRICE|AUCTION},deliveryCountry:US"


def main():
    e = Ebay(os.environ["EBAY_CLIENT_ID"], os.environ["EBAY_CLIENT_SECRET"], _NoStore(), budget=40)
    S = "/buy/browse/v1/item_summary/search"
    for q in sys.argv[1:]:
        print(f"\n=== {q}")
        j = e._get(S, {"q": q, "category_ids": CAT, "filter": BASE, "limit": 1,
                       "fieldgroups": "ASPECT_REFINEMENTS,CONDITION_REFINEMENTS"}) or {}
        total = int(j.get("total", 0))
        print("raw listings:", total)
        ref = j.get("refinement") or {}
        names = [a.get("localizedAspectName") for a in ref.get("aspectDistributions") or []]
        print("aspects offered:", names)
        cond = None
        for a in ref.get("aspectDistributions") or []:
            if "condition" in (a.get("localizedAspectName") or "").lower():
                cond = a["localizedAspectName"]
                print(f"  {cond}:")
                for v in a.get("aspectValueDistributions") or []:
                    n = int(v.get("matchCount", 0))
                    print(f"    {v.get('localizedAspectValue'):28} {n:>7}  {100 * n / max(1, total):5.1f}%")
        for c in (ref.get("conditionDistributions") or []):
            print("  condition", c.get("condition"), c.get("conditionId"), c.get("matchCount"))
        if cond:
            for vals in ("Near Mint or Better|Excellent", "Near mint or better|Excellent"):
                j2 = e._get(S, {"q": q, "category_ids": CAT, "filter": BASE, "limit": 1,
                                "aspect_filter": f"categoryId:{CAT},{cond}:{{{vals}}}"}) or {}
                print(f"  filtered to {{{vals}}}: {j2.get('total')} of {total}")
        # What one listing's own detail looks like (condition descriptors)
        k = e._get(S, {"q": q, "category_ids": CAT, "filter": BASE, "limit": 3}) or {}
        for it in (k.get("itemSummaries") or [])[:1]:
            full = e.item(it["itemId"]) or {}
            print("  item conditionDescriptors:", json.dumps(full.get("conditionDescriptors"))[:400])
            print("  item aspects with 'condition':",
                  [a for a in full.get("localizedAspects") or [] if "ondition" in a.get("name", "")])
    print("\neBay calls used:", e.used)


if __name__ == "__main__":
    main()
