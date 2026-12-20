from scoring import analyze_link
from rules import CONFIG

# A link counts as "suspicious" when its score is above the Low limit (25)
THRESHOLD = CONFIG["levels"][0]["max"]

# 20 genuine links (made-up paths on real, well-known sites)
SAFE = [
    "https://www.google.com/maps",
    "https://www.facebook.com/help",
    "https://www.microsoft.com/en-us/windows",
    "https://github.com/python/cpython",
    "https://au.edu.pk/admissions",
    "https://en.wikipedia.org/wiki/Cybersecurity",
    "https://www.python.org/downloads",
    "https://www.bbc.co.uk/news",
    "https://stackoverflow.com/questions/1234",
    "https://www.dawn.com/news",
    "https://www.nust.edu.pk/admissions",
    "https://www.who.int/health-topics",
    "https://www.mozilla.org/firefox",
    "https://www.nasa.gov/missions",
    "https://docs.python.org/3/library/urllib.html",
    "https://www.netflix.com/account",
    "http://www.example.org/",
    "https://accounts.spotify.com/login",
    "https://gitlab.com/explore",
    "https://login.microsoftonline.com/",
]

# 20 made-up scam-style links (invented for testing; never visited)
SUSPICIOUS = [
    "https://paypal-secure-login.net/signin",
    "http://amazonn-prizes.com/claim",
    "https://faceb00k-security.net/verify",
    "http://192.168.50.12/bank/login",
    "https://bit.ly/free-prize",
    "http://tinyurl.com/a8Xk2",
    "https://www.microsoft.com@secure-update.biz/login",
    "https://login.microsoft.com.verify-account.xyz/",
    "http://jazzcash-bonus.com/claim",
    "https://easypaisa-rewards.net/claim",
    "https://nadra-verification.org/update",
    "https://g00gle-login.com/signin",
    "https://appleid-locked.info/unlock",
    "http://secure.paypal.com.billing-check.top/confirm",
    "https://whatsapp-gold-free.com/download",
    "http://hbl-online-banking.net/login",
    "https://youtube.com.watch-video.ru/free",
    "http://wallet-recover.xyz/otp",
    "https://linkedin-jobs-offer.com/apply",
    "https://instagram-verified-badge.com/claim",
]


def evaluate(links, is_really_suspicious):
    rows = []
    for link in links:
        r = analyze_link(link)
        score = r["score"] if r["ok"] else 0
        flagged = score > THRESHOLD
        names = [w["name"] for w in r["warnings"]] if r["ok"] else []
        rows.append((link, score, flagged, is_really_suspicious, names))
    return rows


safe_rows = evaluate(SAFE, False)
bad_rows = evaluate(SUSPICIOUS, True)

TN = sum(1 for r in safe_rows if not r[2])   # safe, correctly passed
FP = sum(1 for r in safe_rows if r[2])       # safe, wrongly flagged (false alarm)
TP = sum(1 for r in bad_rows if r[2])        # scam, correctly flagged
FN = sum(1 for r in bad_rows if not r[2])    # scam, missed

total = TP + TN + FP + FN
accuracy = (TP + TN) / total * 100
precision = TP / (TP + FP) * 100 if (TP + FP) else 0
recall = TP / (TP + FN) * 100 if (TP + FN) else 0
false_alarm_rate = FP / (FP + TN) * 100 if (FP + TN) else 0

lines = []
lines.append("EVALUATION RESULTS - QR and Link Scam Checker")
lines.append(f"A link is flagged as suspicious when its score is above {THRESHOLD}.")
lines.append("")
lines.append(f"Safe links tested:       {len(SAFE)}")
lines.append(f"Suspicious links tested: {len(SUSPICIOUS)}")
lines.append("")
lines.append("                      Flagged     Not flagged")
lines.append(f"Actually suspicious   {TP:^7}     {FN:^11}")
lines.append(f"Actually safe         {FP:^7}     {TN:^11}")
lines.append("")
lines.append(f"Accuracy:          {accuracy:.1f}%")
lines.append(f"Precision:         {precision:.1f}%   (of flagged links, how many were really suspicious)")
lines.append(f"Recall:            {recall:.1f}%   (of suspicious links, how many were caught)")
lines.append(f"False alarm rate:  {false_alarm_rate:.1f}%   (safe links wrongly flagged)")
lines.append("")

lines.append("MISTAKES")
mistakes = 0
for link, score, flagged, really_bad, names in safe_rows + bad_rows:
    if flagged != really_bad:
        mistakes += 1
        kind = "FALSE ALARM (safe link flagged)" if flagged else "MISSED SCAM (suspicious link passed)"
        lines.append(f"- {kind}")
        lines.append(f"    {link}")
        lines.append(f"    score {score}; warnings: {', '.join(names) if names else 'none'}")
if mistakes == 0:
    lines.append("None")

lines.append("")
lines.append("ALL RESULTS")
for link, score, flagged, really_bad, names in safe_rows + bad_rows:
    expected = "suspicious" if really_bad else "safe"
    got = "flagged" if flagged else "passed"
    mark = "OK " if flagged == really_bad else "ERR"
    lines.append(f"{mark} [{expected:10}] score {score:3} {got:8} {link}")

text = "\n".join(lines)
print(text)
with open("evaluation_results.txt", "w", encoding="utf-8") as f:
    f.write(text)
print("\nSaved to evaluation_results.txt")
