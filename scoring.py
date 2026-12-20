import sys

from url_parser import parse_link
from rules import run_rules, CONFIG

# Plain-language advice for each risk level
ADVICE = {
    "Low": "Few warning signs were found, but this does not prove the link is safe. "
           "Only enter passwords or payment details on sites you opened yourself.",
    "Moderate": "Some warning signs were found. Do not enter personal details. "
                "Find the organisation's official website yourself instead of using this link.",
    "High": "Several serious warning signs were found. Do not open this link. "
            "If it came from a message, verify with the sender using a number you already know.",
    "Critical": "This link shows strong signs of a scam. Do not open it or scan it again. "
                "Delete the message and report it if it was sent to you.",
}


def get_level(score):
    """Turn a numeric score into Low / Moderate / High / Critical."""
    for level in CONFIG["levels"]:
        if score <= level["max"]:
            return level["label"]
    return CONFIG["levels"][-1]["label"]


def analyze_link(raw):
    """Full analysis of one link. This is the main function the app will call."""
    parsed = parse_link(raw)
    if parsed is None:
        return {"ok": False, "error": "This does not look like a valid link."}

    warnings = run_rules(parsed)
    total = sum(w["points"] for w in warnings)
    score = min(total, CONFIG["max_score"])
    level = get_level(score)

    return {
        "ok": True,
        "link": raw.strip(),
        "domain": parsed["domain"],
        "score": score,
        "level": level,
        "warnings": warnings,
        "advice": ADVICE[level],
    }


def print_result(result):
    """Show a result in the terminal."""
    if not result["ok"]:
        print("   ERROR:", result["error"])
        return
    print(f"   Real site: {result['domain']}")
    print(f"   Risk score: {result['score']}/100  ->  {result['level'].upper()}")
    if not result["warnings"]:
        print("   No warning signs found")
    for w in result["warnings"]:
        print(f"   + {w['name']} ({w['points']}): {w['detail']}")
    print("   Advice:", result["advice"])


if __name__ == "__main__":
    if len(sys.argv) > 1:
        # Analyse a link typed after the command
        link = sys.argv[1]
        print(link)
        print_result(analyze_link(link))
    else:
        tests = [
            "https://www.paypa1.com/login",
            "http://bit.ly/3xYz",
            "https://secure-login.paypal.com.account-verify.net/update",
            "https://www.google.com/search?q=cats",
            "http://192.168.1.5/login",
            "https://www.google.com@evil-site.com/home",
            "https://amaz0n-support.com/refund",
            "hello world",
        ]
        for t in tests:
            print(t)
            print_result(analyze_link(t))
            print()