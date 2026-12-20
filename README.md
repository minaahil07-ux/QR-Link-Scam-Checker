# QR and Link Scam Checker

A desktop tool that checks a link or QR code before you open it and explains every warning in plain language.
Built for CY104 Introduction to Cyber Security, Air University (NCSA).

**Author:** Minahil [2501747]
**Instructor:** Dr. Muhammad Saad

## What it does
- Checks pasted links or uploaded QR images
- Gives a risk score from 0 to 100 (Low, Moderate, High, Critical)
- Explains each warning it finds
- Handles Wi-Fi QR codes (password hidden, warns on open networks)
- Keeps a scan history

## How it works
Seven rule-based checks add up points: lookalike domain, IP address,
@ symbol trick, shortened link, no HTTPS, misleading subdomain and suspicious keywords.

## Risk levels
Low 0–25 | Moderate 26–50 | High 51–75 | Critical 76–100

## Privacy
- Never opens or visits any link
- History saves only scheme, host and path (queries and logins removed)
- Wi-Fi passwords are never shown or saved

## Requirements
- Python 3.10 or newer (tested on 3.14)
- Packages listed in requirements.txt

## How to run
    pip install -r requirements.txt
    python app.py

## How to use
1. Run `python app.py`
2. Paste a link and click Check, or upload a QR image
3. Read the score and the warnings
4. Open the History tab to see past scans

## Sample QR codes
Test images are in the `samples/` folder.
To make new ones: `python make_samples.py`

## Evaluation
Tested on 20 safe and 20 suspicious made-up links:
accuracy 92.5%, precision 94.7%, recall 90.0%, false alarms 5.0%.
Results are in `evaluation_results.txt`. I wrote the test links myself, so real-world results may differ.

## Project files
| File | Purpose |
|---|---|
| app.py | Desktop interface (tkinter) |
| url_parser.py | Splits a link into parts |
| rules.py | The seven scam checks |
| rules.json | Rule weights, risk levels, keywords |
| trusted_domains.json | The 19 brand domains used for lookalike checks |
| scoring.py | Score and risk level |
| qr_reader.py | Reads QR images (links, Wi-Fi, text) |
| database.py | Scan history (SQLite, created on first run) |
| make_samples.py | Creates the sample QR images |
| samples/ | Sample QR images for testing |
| evaluate.py | Accuracy test |
| evaluation_results.txt | Test results |
| requirements.txt | Python packages needed |
| run_app.bat | Double-click launcher for Windows (optional) |

## Limitations
- Rule-based: a Low score does not guarantee a link is safe
- Lookalike detection covers 19 listed brands only
- Does not check live reputation databases
