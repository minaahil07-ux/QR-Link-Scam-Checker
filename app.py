"""
QR and Link Scam Checker - desktop app (tkinter).

The window only collects input and shows results. All checking is done by
scoring.py (links) and qr_reader.py (QR images). History is kept by database.py.
This tool never opens or visits the links it checks.
"""
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from datetime import datetime

import database
from scoring import analyze_link
from qr_reader import read_qr

# Sharper text on high-resolution Windows screens (safe to ignore if it fails)
try:
    from ctypes import windll
    windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    pass

FONT = "Segoe UI"

COLORS = {
    "bg": "#f1f4f9",
    "card": "#ffffff",
    "navy": "#12263f",
    "accent": "#2563eb",
    "accent_dark": "#1d4ed8",
    "text": "#1f2937",
    "muted": "#6b7280",
    "border": "#dde2ea",
}

# Colours for each risk level: strong colour for text, pale colour for backgrounds
LEVEL_STYLE = {
    "Low": {"color": "#15803d", "bg": "#e3f6e9"},
    "Moderate": {"color": "#a16207", "bg": "#fdf1c7"},
    "High": {"color": "#c2410c", "bg": "#ffe6d0"},
    "Critical": {"color": "#b91c1c", "bg": "#fde0e0"},
}
INFO_STYLE = {"color": "#1d4ed8", "bg": "#e1ecff"}
NEUTRAL_STYLE = {"color": "#374151", "bg": "#e5e8ee"}

BAND_COLORS = {
    "Low": "#bbf7d0",
    "Moderate": "#fde68a",
    "High": "#fdba74",
    "Critical": "#fca5a5",
}


# ---------------------------------------------------------------------------
# Small reusable widgets
# ---------------------------------------------------------------------------
class Meter(tk.Canvas):
    """A 0-100 risk bar split into the four risk levels, with a marker at the score."""

    def __init__(self, parent):
        super().__init__(parent, height=54, highlightthickness=0, bg=COLORS["card"])
        self.score = None
        self.bind("<Configure>", lambda e: self.draw())

    def set_score(self, score):
        self.score = score
        self.draw()

    def draw(self):
        self.delete("all")
        width = max(self.winfo_width(), 120)
        left, right = 12, width - 12
        bar_w = right - left
        top, bottom = 14, 32
        bands = [("Low", 0, 25), ("Moderate", 25, 50), ("High", 50, 75), ("Critical", 75, 100)]
        for name, a, b in bands:
            x1 = left + bar_w * a / 100
            x2 = left + bar_w * b / 100
            fill = BAND_COLORS[name] if self.score is not None else "#e5e7eb"
            self.create_rectangle(x1, top, x2, bottom, fill=fill, outline="white", width=2)
            self.create_text((x1 + x2) / 2, 44, text=name, fill=COLORS["muted"], font=(FONT, 8))
        if self.score is not None:
            s = min(max(self.score, 0), 100)
            x = left + bar_w * s / 100
            self.create_line(x, 9, x, bottom + 3, fill=COLORS["navy"], width=3)
            self.create_polygon(x - 6, 2, x + 6, 2, x, 11, fill=COLORS["navy"], outline="")


class ScrollFrame(tk.Frame):
    """A frame whose contents scroll vertically. Put widgets inside self.inner."""

    def __init__(self, parent, bg, on_resize=None):
        super().__init__(parent, bg=bg)
        self.on_resize = on_resize
        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0)
        self.bar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=self.bar.set)
        self.bar.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)

        self.inner = tk.Frame(self.canvas, bg=bg)
        self.window = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.inner.bind("<Configure>", self._update_scrollregion)
        self.canvas.bind("<Configure>", self._on_canvas_resize)

    def _update_scrollregion(self, event):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _on_canvas_resize(self, event):
        self.canvas.itemconfigure(self.window, width=event.width)
        if self.on_resize:
            self.on_resize(event.width)

    def clear(self):
        for child in self.inner.winfo_children():
            child.destroy()
        self.canvas.yview_moveto(0)


# ---------------------------------------------------------------------------
# Main application
# ---------------------------------------------------------------------------
class App:
    def __init__(self, root):
        self.root = root
        root.title("QR and Link Scam Checker")
        root.geometry("1020x780")
        root.minsize(880, 660)
        root.configure(bg=COLORS["bg"])

        self.report_text = ""
        self.verdict_text = ""
        self.wrap_width = 700
        self.wrap_labels = []

        self.setup_styles()
        self.build_header()
        self.build_footer()

        self.tabs = ttk.Notebook(root)
        self.tabs.pack(fill="both", expand=True, padx=12, pady=(10, 4))
        self.build_scan_tab()
        self.build_history_tab()
        self.tabs.bind("<<NotebookTabChanged>>", lambda e: self.load_history())

        root.bind_all("<MouseWheel>", self.on_wheel)
        self.show_ready()
        self.entry.focus_set()

    # ---------------- styling and frame ----------------
    def setup_styles(self):
        s = ttk.Style()
        try:
            s.theme_use("clam")
        except tk.TclError:
            pass
        s.configure("Primary.TButton", font=(FONT, 10, "bold"), foreground="white",
                    background=COLORS["accent"], padding=(18, 8), borderwidth=0, relief="flat")
        s.map("Primary.TButton",
              background=[("active", COLORS["accent_dark"]), ("pressed", COLORS["accent_dark"])])
        s.configure("Secondary.TButton", font=(FONT, 10), foreground=COLORS["text"],
                    background="#e3e7ee", padding=(14, 8), borderwidth=0, relief="flat")
        s.map("Secondary.TButton", background=[("active", "#d3d9e3"), ("pressed", "#c4ccd9")])
        s.configure("TNotebook", background=COLORS["bg"], borderwidth=0)
        s.configure("TNotebook.Tab", font=(FONT, 10, "bold"), padding=(24, 9),
                    background="#dde2ea", foreground=COLORS["muted"], borderwidth=0)
        s.map("TNotebook.Tab",
              background=[("selected", COLORS["card"])],
              foreground=[("selected", COLORS["accent"])])
        s.configure("Treeview", font=(FONT, 10), rowheight=30, background="white",
                    fieldbackground="white", borderwidth=0)
        s.configure("Treeview.Heading", font=(FONT, 10, "bold"), background="#e3e7ee",
                    foreground=COLORS["text"], padding=6, relief="flat")

    def build_header(self):
        header = tk.Frame(self.root, bg=COLORS["navy"])
        header.pack(fill="x")
        tk.Label(header, text="QR and Link Scam Checker", font=(FONT, 18, "bold"),
                 bg=COLORS["navy"], fg="white").pack(anchor="w", padx=20, pady=(14, 0))
        tk.Label(header, text="Explainable risk analysis for suspicious links and QR codes",
                 font=(FONT, 10), bg=COLORS["navy"], fg="#b8c7dc").pack(anchor="w", padx=20, pady=(0, 14))

    def build_footer(self):
        footer = tk.Frame(self.root, bg="#e6eaf2")
        footer.pack(side="bottom", fill="x")
        tk.Label(footer, bg="#e6eaf2", fg=COLORS["muted"], font=(FONT, 9),
                 text="This tool never opens or visits the links it checks. "
                      "A Low score does not prove a link is safe.").pack(pady=6)

    # ---------------- Scan tab ----------------
    def build_scan_tab(self):
        tab = tk.Frame(self.tabs, bg=COLORS["bg"])
        self.tabs.add(tab, text="  Scan  ")

        # Input card
        card = tk.Frame(tab, bg=COLORS["card"], highlightthickness=1,
                        highlightbackground=COLORS["border"])
        card.pack(fill="x", padx=14, pady=(14, 10))
        inner = tk.Frame(card, bg=COLORS["card"])
        inner.pack(fill="x", padx=16, pady=14)

        tk.Label(inner, text="Check a link or a QR code", font=(FONT, 12, "bold"),
                 bg=COLORS["card"], fg=COLORS["text"]).pack(anchor="w")
        tk.Label(inner, text="Paste a web address, or upload a picture of a QR code. "
                             "Nothing is opened or visited.",
                 font=(FONT, 9), bg=COLORS["card"], fg=COLORS["muted"]).pack(anchor="w", pady=(2, 8))

        row = tk.Frame(inner, bg=COLORS["card"])
        row.pack(fill="x")
        self.link_var = tk.StringVar()
        self.entry = tk.Entry(row, textvariable=self.link_var, font=(FONT, 12), relief="flat",
                              bg="#f8fafc", fg=COLORS["text"], insertbackground=COLORS["text"],
                              highlightthickness=1, highlightbackground=COLORS["border"],
                              highlightcolor=COLORS["accent"])
        self.entry.pack(side="left", fill="x", expand=True, ipady=8)
        self.entry.bind("<Return>", lambda e: self.check_link())
        ttk.Button(row, text="Check link", style="Primary.TButton",
                   command=self.check_link).pack(side="left", padx=(10, 0))

        row2 = tk.Frame(inner, bg=COLORS["card"])
        row2.pack(fill="x", pady=(10, 0))
        ttk.Button(row2, text="Paste", style="Secondary.TButton",
                   command=self.paste_link).pack(side="left")
        ttk.Button(row2, text="Upload QR image", style="Secondary.TButton",
                   command=self.check_qr).pack(side="left", padx=8)
        ttk.Button(row2, text="Export report", style="Secondary.TButton",
                   command=self.export_report).pack(side="left")
        ttk.Button(row2, text="Clear", style="Secondary.TButton",
                   command=self.clear_all).pack(side="right")

        # Result area
        panel = tk.Frame(tab, bg=COLORS["bg"])
        panel.pack(fill="both", expand=True, padx=14, pady=(0, 10))

        self.banner = tk.Frame(panel, bg=NEUTRAL_STYLE["bg"])
        self.banner.pack(fill="x")
        self.banner.columnconfigure(0, weight=1)
        self.banner_title = tk.Label(self.banner, font=(FONT, 20, "bold"), anchor="w")
        self.banner_title.grid(row=0, column=0, sticky="w", padx=(18, 0), pady=(12, 0))
        self.banner_sub = tk.Label(self.banner, font=(FONT, 10), anchor="w",
                                   justify="left", wraplength=650)
        self.banner_sub.grid(row=1, column=0, sticky="w", padx=(18, 0), pady=(0, 12))
        self.banner_score = tk.Label(self.banner, font=(FONT, 22, "bold"), anchor="e")
        self.banner_score.grid(row=0, column=1, rowspan=2, sticky="e", padx=(0, 20))

        meter_box = tk.Frame(panel, bg=COLORS["card"], highlightthickness=1,
                             highlightbackground=COLORS["border"])
        meter_box.pack(fill="x", pady=(8, 8))
        self.meter = Meter(meter_box)
        self.meter.pack(fill="x", padx=6, pady=4)

        self.details = ScrollFrame(panel, COLORS["bg"], on_resize=self.on_details_resize)
        self.details.pack(fill="both", expand=True)

    def on_details_resize(self, width):
        self.wrap_width = max(width - 100, 300)
        for label in list(self.wrap_labels):
            try:
                label.configure(wraplength=self.wrap_width)
            except tk.TclError:
                pass

    def on_wheel(self, event):
        # Only scroll the results while the Scan tab is showing
        if self.tabs.index(self.tabs.select()) == 0:
            self.details.canvas.yview_scroll(-1 if event.delta > 0 else 1, "units")

    def set_banner(self, title, subtitle, style, score=None):
        self.verdict_text = title + (f" ({score}/100)" if score is not None else "")
        bg, fg = style["bg"], style["color"]
        self.banner.configure(bg=bg)
        self.banner_title.configure(text=title, bg=bg, fg=fg)
        self.banner_sub.configure(text=subtitle, bg=bg, fg=fg)
        self.banner_score.configure(text=(f"{score} / 100" if score is not None else ""),
                                    bg=bg, fg=fg)

    # ---------------- result building blocks ----------------
    def reset_details(self):
        self.details.clear()
        self.wrap_labels = []

    def text_label(self, parent, text, bg=None, fg=None, font=None):
        label = tk.Label(parent, text=text, bg=bg or COLORS["card"], fg=fg or COLORS["text"],
                         font=font or (FONT, 10), justify="left", anchor="w",
                         wraplength=self.wrap_width)
        label.pack(fill="x", anchor="w")
        self.wrap_labels.append(label)
        return label

    def card(self, accent=None):
        outer = tk.Frame(self.details.inner, bg=COLORS["card"], highlightthickness=1,
                         highlightbackground=COLORS["border"])
        outer.pack(fill="x", pady=(0, 8))
        if accent:
            tk.Frame(outer, bg=accent, width=6).pack(side="left", fill="y")
        body = tk.Frame(outer, bg=COLORS["card"])
        body.pack(side="left", fill="both", expand=True, padx=14, pady=10)
        return body

    def heading(self, text):
        tk.Label(self.details.inner, text=text, font=(FONT, 11, "bold"), bg=COLORS["bg"],
                 fg=COLORS["text"], anchor="w").pack(fill="x", pady=(6, 6))

    def field(self, body, title, text, text_color=None):
        tk.Label(body, text=title, font=(FONT, 9, "bold"), bg=COLORS["card"],
                 fg=COLORS["muted"], anchor="w").pack(fill="x", pady=(6, 0))
        self.text_label(body, text, fg=text_color)

    def info_card(self, title, text, accent=COLORS["accent"]):
        body = self.card(accent)
        tk.Label(body, text=title, font=(FONT, 10, "bold"), bg=COLORS["card"],
                 fg=COLORS["text"], anchor="w").pack(fill="x")
        self.text_label(body, text, fg=COLORS["text"])

    def warning_card(self, w):
        points = w["points"]
        accent = "#dc2626" if points >= 30 else ("#ea580c" if points >= 20 else "#d97706")
        body = self.card(accent)
        top = tk.Frame(body, bg=COLORS["card"])
        top.pack(fill="x")
        tk.Label(top, text=w["name"], font=(FONT, 11, "bold"), bg=COLORS["card"],
                 fg=COLORS["text"]).pack(side="left")
        tk.Label(top, text=f"+{points}", font=(FONT, 10, "bold"), bg=accent, fg="white",
                 padx=9, pady=1).pack(side="right")
        self.field(body, "WHAT WE FOUND", w["detail"])
        self.field(body, "WHY IT MATTERS", w["explanation"], COLORS["muted"])

    def advice_card(self, advice, style):
        box = tk.Frame(self.details.inner, bg=style["bg"])
        box.pack(fill="x", pady=(2, 10))
        inner = tk.Frame(box, bg=style["bg"])
        inner.pack(fill="x", padx=16, pady=12)
        tk.Label(inner, text="WHAT TO DO", font=(FONT, 9, "bold"), bg=style["bg"],
                 fg=style["color"], anchor="w").pack(fill="x")
        self.text_label(inner, advice, bg=style["bg"], fg=COLORS["text"], font=(FONT, 11))

    # ---------------- screens ----------------
    def show_ready(self):
        self.reset_details()
        self.report_text = ""
        self.set_banner("READY TO SCAN", "Paste a link or upload a QR image to begin.", NEUTRAL_STYLE)
        self.meter.set_score(None)
        self.info_card(
            "How the score works",
            "Each warning sign adds points. 0-25 Low, 26-50 Moderate, 51-75 High, "
            "76-100 Critical. Every warning is explained in plain language.")
        self.info_card(
            "Try a made-up example",
            "https://www.paypa1.com/login\nhttp://192.168.1.5/login\n"
            "https://www.google.com@evil-site.com/home",
            accent="#9ca3af")

    def show_link_result(self, result, source_lines):
        self.reset_details()
        if not result["ok"]:
            self.set_banner("NOT A VALID LINK", result["error"], NEUTRAL_STYLE)
            self.meter.set_score(None)
            self.info_card("What to try", "Paste a full web address such as "
                           "https://example.com/page, then press Check link.", accent="#9ca3af")
            self.report_text = "\n".join(source_lines + ["", result["error"]])
            return

        level = result["level"]
        style = LEVEL_STYLE[level]
        self.set_banner(f"{level.upper()} RISK", f"Real website: {result['domain']}",
                        style, result["score"])
        self.meter.set_score(result["score"])

        self.info_card("Link checked", result["link"], accent="#9ca3af")
        if result["warnings"]:
            self.heading(f"Warning signs found ({len(result['warnings'])})")
            for w in result["warnings"]:
                self.warning_card(w)
        else:
            self.heading("No warning signs found")
            self.info_card("Result", "None of the rules were triggered. "
                           "This does not prove the link is safe.", accent=style["color"])
        self.advice_card(result["advice"], style)

        lines = list(source_lines) + [
            "", f"Link checked: {result['link']}",
            f"Real website: {result['domain']}",
            f"Risk: {level.upper()} ({result['score']}/100)", ""]
        if result["warnings"]:
            lines.append("WARNING SIGNS FOUND")
            for w in result["warnings"]:
                lines.append(f"- {w['name']} (+{w['points']})")
                lines.append(f"    What we found: {w['detail']}")
                lines.append(f"    Why it matters: {w['explanation']}")
        else:
            lines.append("No warning signs were found by the rules.")
        lines += ["", "WHAT TO DO", result["advice"]]
        self.report_text = "\n".join(lines)

    # ---------------- actions ----------------
    def paste_link(self):
        try:
            text = self.root.clipboard_get()
        except tk.TclError:
            messagebox.showinfo("Clipboard empty", "There is no text on the clipboard.")
            return
        self.link_var.set(text.strip())
        self.entry.focus_set()

    def clear_all(self):
        self.link_var.set("")
        self.show_ready()
        self.entry.focus_set()

    def check_link(self):
        raw = self.link_var.get().strip()
        if not raw:
            messagebox.showinfo("Nothing to check", "Please paste a link first.")
            return
        result = analyze_link(raw)
        self.show_link_result(result, ["Source: pasted link"])
        if result["ok"]:
            database.save_scan("link", "link", database.sanitize_link(raw),
                               result["score"], result["level"])

    def check_qr(self):
        path = filedialog.askopenfilename(
            title="Choose a QR code image",
            filetypes=[("Images", "*.png *.jpg *.jpeg *.bmp"), ("All files", "*.*")])
        if not path:
            return

        res = read_qr(path)
        self.link_var.set("")

        if not res["ok"]:
            self.reset_details()
            self.set_banner("COULD NOT READ QR CODE", res["error"], NEUTRAL_STYLE)
            self.meter.set_score(None)
            self.info_card("Tips", "Use a clear, well-lit picture taken straight on, "
                           "with all four corners of the code visible.", accent="#9ca3af")
            self.report_text = "Source: QR code image\n\n" + res["error"]
            return

        kind = res["type"]

        if kind == "link":
            a = res["analysis"]
            self.show_link_result(a, ["Source: QR code image",
                                      "The QR code contains a web link."])
            if a["ok"]:
                database.save_scan("qr", "link", database.sanitize_link(res["content"]),
                                   a["score"], a["level"])

        elif kind == "wifi":
            style = LEVEL_STYLE["High"] if res["is_open"] else INFO_STYLE
            title = "OPEN WI-FI NETWORK" if res["is_open"] else "WI-FI QR CODE"
            self.reset_details()
            self.set_banner(title, "This QR code holds Wi-Fi details, not a web link.", style)
            self.meter.set_score(None)
            body = self.card(style["color"])
            tk.Label(body, text="Wi-Fi details", font=(FONT, 10, "bold"), bg=COLORS["card"],
                     fg=COLORS["text"], anchor="w").pack(fill="x")
            self.field(body, "NETWORK NAME", res["ssid"])
            self.field(body, "SECURITY", res["security"])
            self.advice_card(res["notice"], style)
            self.info_card("Privacy", "Nothing was joined. The Wi-Fi password is never "
                           "shown or saved.", accent="#9ca3af")
            self.report_text = "\n".join([
                "Source: QR code image", "The QR code contains Wi-Fi details, not a web link.", "",
                f"Network name: {res['ssid']}", f"Security: {res['security']}", "",
                "NOTICE", res["notice"], "",
                "Nothing was joined. The Wi-Fi password is never shown or saved."])
            database.save_scan("qr", "wifi", res["content"])

        else:
            shown = res["content"][:500]
            self.reset_details()
            self.set_banner("PLAIN TEXT QR CODE", "This QR code holds text, not a link.", NEUTRAL_STYLE)
            self.meter.set_score(None)
            self.info_card("Content", shown, accent="#9ca3af")
            self.info_card("Notice", res["notice"], accent=COLORS["accent"])
            self.report_text = "\n".join([
                "Source: QR code image", "", "Content:", shown, "", res["notice"]])
            database.save_scan("qr", "text", f"(plain text, {len(res['content'])} characters)")

    def export_report(self):
        if not self.report_text:
            messagebox.showinfo("Nothing to export", "Run a scan first, then export the report.")
            return
        default = "scam_check_report_" + datetime.now().strftime("%Y%m%d_%H%M%S") + ".txt"
        path = filedialog.asksaveasfilename(
            defaultextension=".txt", initialfile=default,
            filetypes=[("Text file", "*.txt")])
        if not path:
            return
        with open(path, "w", encoding="utf-8") as f:
            f.write("QR AND LINK SCAM CHECKER - REPORT\n")
            f.write("Created: " + datetime.now().strftime("%Y-%m-%d %H:%M") + "\n")
            f.write("=" * 50 + "\n\n")
            f.write("RESULT: " + self.verdict_text + "\n\n")
            f.write(self.report_text)
            f.write("\n\n" + "=" * 50 + "\n")
            f.write("Note: this tool never opens the links it checks. "
                    "A low score does not prove a link is safe.\n")
        messagebox.showinfo("Report saved", "Your report was saved.")

    # ---------------- History tab ----------------
    def build_history_tab(self):
        tab = tk.Frame(self.tabs, bg=COLORS["bg"])
        self.tabs.add(tab, text="  History  ")

        bar = tk.Frame(tab, bg=COLORS["bg"])
        bar.pack(fill="x", padx=14, pady=(14, 8))
        ttk.Button(bar, text="Refresh", style="Secondary.TButton",
                   command=self.load_history).pack(side="left")
        ttk.Button(bar, text="Clear history", style="Secondary.TButton",
                   command=self.clear_history_clicked).pack(side="left", padx=8)
        self.count_label = tk.Label(bar, text="", bg=COLORS["bg"], fg=COLORS["muted"],
                                    font=(FONT, 10))
        self.count_label.pack(side="right")

        box = tk.Frame(tab, bg=COLORS["card"], highlightthickness=1,
                       highlightbackground=COLORS["border"])
        box.pack(fill="both", expand=True, padx=14, pady=(0, 10))

        cols = ("time", "source", "type", "item", "score", "level")
        titles = {"time": "Time", "source": "Source", "type": "Type",
                  "item": "Item (query strings removed)", "score": "Score", "level": "Level"}
        widths = {"time": 150, "source": 70, "type": 70, "item": 400, "score": 70, "level": 90}

        self.tree = ttk.Treeview(box, columns=cols, show="headings")
        for c in cols:
            self.tree.heading(c, text=titles[c])
            self.tree.column(c, width=widths[c], anchor="w", stretch=(c == "item"))
        for level, style in LEVEL_STYLE.items():
            self.tree.tag_configure(level, background=style["bg"])
        scroll = ttk.Scrollbar(box, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.tree.pack(side="left", fill="both", expand=True)

    def load_history(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        rows = database.get_history()
        for row in rows:
            shown = ["-" if v is None else v for v in row]
            level = row[5] if row[5] in LEVEL_STYLE else ""
            self.tree.insert("", "end", values=shown, tags=(level,) if level else ())
        self.count_label.configure(text=f"{len(rows)} scan(s) saved on this computer")

    def clear_history_clicked(self):
        if messagebox.askyesno("Clear history", "Delete all saved scans?"):
            database.clear_history()
            self.load_history()


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()