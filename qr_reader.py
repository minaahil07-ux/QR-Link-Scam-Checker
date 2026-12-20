import os
import re

import cv2
import numpy as np

from scoring import analyze_link


def decode_qr(image_path):
    """Read a QR image and return the text inside it, or None if it can't be read."""
    # imdecode works even if the file path has special characters
    try:
        data = np.fromfile(image_path, dtype=np.uint8)
        img = cv2.imdecode(data, cv2.IMREAD_COLOR)
    except OSError:
        return None
    if img is None:
        return None

    detector = cv2.QRCodeDetector()
    text, _, _ = detector.detectAndDecode(img)
    if text:
        return text

    # Second try: enlarge the image (helps with small or low-quality codes)
    big = cv2.resize(img, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
    text, _, _ = detector.detectAndDecode(big)
    return text or None


def parse_wifi(content):
    """Pull the network name and security type out of a Wi-Fi QR. The password is never kept."""
    name = re.search(r"S:((?:\\.|[^;])*)", content)
    security = re.search(r"T:([^;]*)", content)
    ssid = name.group(1) if name else "(unknown)"
    sec = security.group(1).upper() if security else ""
    is_open = sec in ("", "NOPASS")
    return ssid, sec, is_open


def classify(content):
    """Decide what the QR contains: link, wifi or text."""
    lower = content.strip().lower()
    if lower.startswith("wifi:"):
        return "wifi"
    if lower.startswith(("http://", "https://", "www.")):
        return "link"
    # Looks like a bare web address, e.g. example.com/page
    if re.match(r"^[a-z0-9-]+(\.[a-z0-9-]+)+(/\S*)?$", lower):
        return "link"
    return "text"


def read_qr(image_path):
    """Full QR check. The app will call this function."""
    content = decode_qr(image_path)
    if content is None:
        return {"ok": False, "error": "Could not read a QR code in this image. Try a clearer, closer picture."}

    kind = classify(content)
    result = {"ok": True, "type": kind, "content": content}

    if kind == "link":
        result["analysis"] = analyze_link(content)
    elif kind == "wifi":
        ssid, sec, is_open = parse_wifi(content)
        result["ssid"] = ssid
        result["security"] = sec or "none"
        result["is_open"] = is_open
        if is_open:
            result["notice"] = ("This QR joins an OPEN Wi-Fi network. Others on the network may be able "
                                "to see your traffic. Avoid logging in or paying while connected.")
        else:
            result["notice"] = ("This QR joins a password-protected network. Only join networks "
                                "you trust, and never join one just because a QR code told you to.")
        # The password is deliberately removed so it is never shown or saved
        result["content"] = f"WIFI network '{ssid}' (password hidden)"
    else:
        result["notice"] = "This QR contains plain text, not a link. Nothing was opened."
    return result


def print_qr_result(res):
    if not res["ok"]:
        print("   ERROR:", res["error"])
        return
    print("   Type:", res["type"].upper())
    if res["type"] == "link":
        a = res["analysis"]
        print("   Content:", res["content"])
        if a["ok"]:
            print(f"   Risk: {a['score']}/100 -> {a['level'].upper()}")
            for w in a["warnings"]:
                print(f"   + {w['name']} ({w['points']}): {w['detail']}")
    elif res["type"] == "wifi":
        print("   Content:", res["content"])
        print("   Security:", res["security"], "| Open network:", res["is_open"])
        print("   Notice:", res["notice"])
    else:
        print("   Content:", res["content"])
        print("   Notice:", res["notice"])


if __name__ == "__main__":
    folder = "samples"
    for name in sorted(os.listdir(folder)):
        if name.lower().endswith((".png", ".jpg", ".jpeg")):
            print(name)
            print_qr_result(read_qr(os.path.join(folder, name)))
            print()