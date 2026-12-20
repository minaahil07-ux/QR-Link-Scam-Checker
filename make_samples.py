import os
import qrcode

# All sample data below is made up for testing
SAMPLES = {
    "01_safe_google.png": "https://www.google.com/search?q=cats",
    "02_fake_paypal.png": "https://www.paypa1.com/login",
    "03_short_link.png": "http://bit.ly/3xYz",
    "04_ip_address.png": "http://192.168.1.5/login",
    "05_wifi_open.png": "WIFI:T:nopass;S:CafeFreeWifi;;",
    "06_wifi_secured.png": "WIFI:T:WPA;S:HomeNetwork;P:fake-password-123;;",
    "07_plain_text.png": "Meeting at 5 pm in room 204",
    "08_at_trick.png": "https://www.google.com@evil-site.com/home",
}

os.makedirs("samples", exist_ok=True)

for filename, data in SAMPLES.items():
    img = qrcode.make(data)
    img.save(os.path.join("samples", filename))
    print("Created", filename)

print("Done. Check the 'samples' folder in the left panel.")