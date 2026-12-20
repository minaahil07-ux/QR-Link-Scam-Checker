import json
import os
import re
from difflib import SequenceMatcher

from url_parser import parse_link

# Load settings from the JSON files that sit next to this file
BASE = os.path.dirname(os.path.abspath(__file__))


def _load(name):
    with open(os.path.join(BASE, name), encoding="utf-8") as f:
        return json.load(f)


CONFIG = _load("rules.json")
TRUSTED = _load("trusted_domains.json")
# Example: {"google": "google.com", "paypal": "paypal.com", ...}
TRUSTED_LABELS = {d.split(".")[0]: d for d in TRUSTED}


def _normalize(label):
    """Undo common letter tricks: paypa1 -> paypal, arnazon -> amazon."""
    label = label.lower()
    label = label.replace("rn", "m").replace("vv", "w")
    label = label.translate(str.maketrans("0135", "oles"))
    return label.replace("-", "")


def _words(text):
    """Split text into lowercase words: 'secure-login.example' -> secure, login, example."""
    return [w for w in re.split(r"[^a-z0-9]+", text.lower()) if w]


# ---------- One function per rule. Each returns a detail string, or None ----------

def check_lookalike(p):
    if p["is_ip"] or p["domain"] in TRUSTED:
        return None
    label = _normalize(p["domain"].split(".")[0])
    for t_label, t_domain in TRUSTED_LABELS.items():
        if label == t_label:
            return f"'{p['domain']}' imitates '{t_domain}' but is a different address"
        if len(t_label) >= 5 and t_label in label:
            return f"'{p['domain']}' contains the brand name '{t_label}' but is not '{t_domain}'"
        if SequenceMatcher(None, label, t_label).ratio() >= 0.85:
            return f"'{p['domain']}' is spelled very similarly to '{t_domain}'"
    return None


def check_ip(p):
    if p["is_ip"]:
        return f"The address is a raw IP number ({p['host']})"
    return None


def check_at(p):
    if p["has_at_symbol"]:
        return f"Text before the @ is ignored. The real site is '{p['host']}'"
    return None


def check_shortener(p):
    if p["domain"] in CONFIG["shorteners"]:
        return f"'{p['domain']}' is a link-shortening service"
    return None


def check_no_https(p):
    # Only counts if the user actually typed http (not when we added a scheme)
    if p["had_scheme"] and p["scheme"] == "http":
        return "The link uses http instead of https"
    return None


def check_misleading_subdomain(p):
    sub = p["subdomain"].lower()
    if not sub or p["is_ip"] or p["domain"] in TRUSTED:
        return None
    labels = sub.split(".")
    for t_label in TRUSTED_LABELS:
        if len(t_label) >= 5 and any(t_label in lab for lab in labels):
            return f"The name '{t_label}' appears in the subdomain, but the real site is '{p['domain']}'"
    if len(labels) >= 3:
        return f"Unusually many subdomain levels ('{sub}')"
    return None


def check_keywords(p):
    if p["domain"] in TRUSTED:
        return None
    words = _words(p["host"] + " " + p["path"])
    found = [k for k in CONFIG["keywords"] if k in words]
    if found:
        return "Found: " + ", ".join(found[:5])
    return None


RULE_FUNCTIONS = {
    "lookalike_domain": check_lookalike,
    "ip_address": check_ip,
    "at_symbol": check_at,
    "shortener": check_shortener,
    "no_https": check_no_https,
    "misleading_subdomain": check_misleading_subdomain,
    "suspicious_keywords": check_keywords,
}


def run_rules(parsed):
    """Run every rule and return the list of warnings that were triggered."""
    triggered = []
    for rule_id, func in RULE_FUNCTIONS.items():
        detail = func(parsed)
        if detail:
            info = CONFIG["rules"][rule_id]
            triggered.append({
                "id": rule_id,
                "name": info["name"],
                "points": info["points"],
                "explanation": info["explanation"],
                "detail": detail,
            })
    return triggered


if __name__ == "__main__":
    tests = [
        "https://www.paypa1.com/login",
        "http://bit.ly/3xYz",
        "https://secure-login.paypal.com.account-verify.net/update",
        "https://www.google.com/search?q=cats",
        "http://192.168.1.5/login",
        "https://www.google.com@evil-site.com/home",
        "https://amaz0n-support.com/refund",
    ]
    for t in tests:
        print(t)
        hits = run_rules(parse_link(t))
        if not hits:
            print("   No warning signs found")
        for h in hits:
            print(f"   + {h['name']} ({h['points']}): {h['detail']}")
        print()