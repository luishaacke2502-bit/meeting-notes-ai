#!/usr/bin/env python3
"""
Meeting Notes Processor – GUI
Einfach Notizen eintippen, Knopf drücken, PDF erhalten.
"""

import sys
import io
import os
import threading
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from pathlib import Path
from datetime import datetime

if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

# meeting_processor aus demselben Ordner importieren
sys.path.insert(0, str(Path(__file__).parent))
from meeting_processor import ki_verarbeite, erstelle_pdf, beispiel_daten


FARBEN = {
    "bg":        "#F8F9FA",
    "sidebar":   "#1A2E4A",
    "accent":    "#2D7DD2",
    "weiss":     "#FFFFFF",
    "text":      "#111827",
    "grau":      "#6B7280",
    "border":    "#D1D5DB",
    "gruen":     "#2E7D32",
    "gruen_bg":  "#E8F5E9",
    "rot":       "#C62828",
    "rot_bg":    "#FFEBEE",
}

MODELLE = ["llama3", "llama3.2", "mistral", "gemma3", "phi4", "deepseek-r1", "qwen2.5"]


class MeetingApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Meeting Notes Processor")
        self.geometry("900x660")
        self.minsize(780, 560)
        self.configure(bg=FARBEN["bg"])
        self._baue_ui()
        self._zentriere()

    def _zentriere(self):
        self.update_idletasks()
        w = self.winfo_width()
        h = self.winfo_height()
        x = (self.winfo_screenwidth()  - w) // 2
        y = (self.winfo_screenheight() - h) // 2
        self.geometry(f"{w}x{h}+{x}+{y}")

    def _baue_ui(self):
        # ── Sidebar ───────────────────────────────────────────────────────
        sidebar = tk.Frame(self, bg=FARBEN["sidebar"], width=220)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        tk.Label(sidebar, text="MN", font=("Helvetica", 22, "bold"),
                 bg=FARBEN["accent"], fg="white",
                 width=3, height=1, relief="flat").pack(pady=(28, 0))

        tk.Label(sidebar, text="Meeting Notes\nProcessor",
                 font=("Helvetica", 12, "bold"), bg=FARBEN["sidebar"],
                 fg="white", justify="center").pack(pady=(10, 30))

        tk.Label(sidebar, text="MODELL (Ollama)",
                 font=("Helvetica", 8, "bold"), bg=FARBEN["sidebar"],
                 fg="#B0C8E8").pack(anchor="w", padx=18)

        self.modell_var = tk.StringVar(value=MODELLE[0])
        modell_cb = ttk.Combobox(sidebar, textvariable=self.modell_var,
                                  values=MODELLE, state="readonly", width=18)
        modell_cb.pack(padx=18, pady=(4, 20), anchor="w")

        tk.Label(sidebar, text="AUSGABE-PDF",
                 font=("Helvetica", 8, "bold"), bg=FARBEN["sidebar"],
                 fg="#B0C8E8").pack(anchor="w", padx=18)

        self.ausgabe_var = tk.StringVar(value="")
        ausgabe_entry = tk.Entry(sidebar, textvariable=self.ausgabe_var,
                                  width=18, bg="#243D5A", fg="white",
                                  insertbackground="white", relief="flat",
                                  font=("Helvetica", 9))
        ausgabe_entry.pack(padx=18, pady=(4, 4), anchor="w")
        tk.Label(sidebar, text="(leer = automatisch)",
                 font=("Helvetica", 7), bg=FARBEN["sidebar"],
                 fg="#6B8FAF").pack(anchor="w", padx=18)

        tk.Button(sidebar, text="  Speicherort wählen",
                  font=("Helvetica", 9), bg=FARBEN["sidebar"],
                  fg="#B0C8E8", relief="flat", cursor="hand2",
                  command=self._waehle_ausgabe).pack(anchor="w", padx=14, pady=(6, 24))

        # Trennlinie
        tk.Frame(sidebar, bg="#2D4A6A", height=1).pack(fill="x", padx=18, pady=4)

        tk.Button(sidebar, text="Demo-PDF (ohne KI)",
                  font=("Helvetica", 9), bg=FARBEN["sidebar"],
                  fg="#B0C8E8", relief="flat", cursor="hand2",
                  command=self._demo).pack(anchor="w", padx=18, pady=(12, 4))

        tk.Button(sidebar, text="Eingabe leeren",
                  font=("Helvetica", 9), bg=FARBEN["sidebar"],
                  fg="#B0C8E8", relief="flat", cursor="hand2",
                  command=self._leeren).pack(anchor="w", padx=18)

        # Ollama-Status unten
        self.status_dot = tk.Label(sidebar, text="●", font=("Helvetica", 10),
                                    bg=FARBEN["sidebar"], fg="#6B8FAF")
        self.status_dot.pack(side="bottom", pady=(0, 6))
        self.status_label = tk.Label(sidebar, text="Ollama: unbekannt",
                                      font=("Helvetica", 7), bg=FARBEN["sidebar"],
                                      fg="#6B8FAF")
        self.status_label.pack(side="bottom")
        tk.Button(sidebar, text="Verbindung prüfen",
                  font=("Helvetica", 8), bg=FARBEN["sidebar"],
                  fg="#B0C8E8", relief="flat", cursor="hand2",
                  command=self._pruefe_ollama).pack(side="bottom", pady=(0, 4))

        # ── Hauptbereich ──────────────────────────────────────────────────
        haupt = tk.Frame(self, bg=FARBEN["bg"])
        haupt.pack(side="left", fill="both", expand=True, padx=0)

        # Header
        kopf = tk.Frame(haupt, bg=FARBEN["weiss"],
                         relief="flat", bd=0)
        kopf.pack(fill="x")
        tk.Frame(kopf, bg=FARBEN["border"], height=1).pack(fill="x", side="bottom")

        tk.Label(kopf, text="Deine Meeting-Notizen",
                 font=("Helvetica", 15, "bold"), bg=FARBEN["weiss"],
                 fg=FARBEN["text"]).pack(anchor="w", padx=24, pady=(16, 2))
        tk.Label(kopf, text="Schreib oder füge deine Notizen ein – ganz frei, kein bestimmtes Format nötig.",
                 font=("Helvetica", 10), bg=FARBEN["weiss"],
                 fg=FARBEN["grau"]).pack(anchor="w", padx=24, pady=(0, 14))

        # Textbereich
        text_frame = tk.Frame(haupt, bg=FARBEN["bg"])
        text_frame.pack(fill="both", expand=True, padx=20, pady=(14, 0))

        scrollbar = tk.Scrollbar(text_frame)
        scrollbar.pack(side="right", fill="y")

        self.textfeld = tk.Text(
            text_frame,
            font=("Helvetica", 11),
            bg=FARBEN["weiss"],
            fg=FARBEN["text"],
            insertbackground=FARBEN["accent"],
            relief="flat",
            bd=0,
            wrap="word",
            yscrollcommand=scrollbar.set,
            padx=16, pady=14,
            spacing1=2, spacing3=2,
        )
        self.textfeld.pack(fill="both", expand=True)
        scrollbar.config(command=self.textfeld.yview)

        tk.Frame(text_frame, bg=FARBEN["border"], height=1).pack(fill="x")

        # Platzhaltertext
        self._platzhalter_text = (
            "Beispiel:\n\n"
            "Meeting: Wochenplanung Team\n"
            "Datum: heute, 10 Uhr\n"
            "Teilnehmer: Anna, Tom, ich\n\n"
            "- Sprint läuft gut, 80% fertig\n"
            "- Anna macht das Design bis Freitag\n"
            "- Nächstes Meeting: Montag 9 Uhr\n\n"
            "Schreib einfach drauflos – die KI versteht alles!"
        )
        self._zeige_platzhalter()
        self.textfeld.bind("<FocusIn>",  self._entferne_platzhalter)
        self.textfeld.bind("<FocusOut>", self._zeige_platzhalter_wenn_leer)

        # Statusleiste + Button
        unten = tk.Frame(haupt, bg=FARBEN["bg"])
        unten.pack(fill="x", padx=20, pady=14)

        self.info_label = tk.Label(unten, text="",
                                    font=("Helvetica", 9),
                                    bg=FARBEN["bg"], fg=FARBEN["grau"],
                                    anchor="w")
        self.info_label.pack(side="left", fill="x", expand=True)

        self.btn = tk.Button(
            unten,
            text="  PDF erstellen  ",
            font=("Helvetica", 12, "bold"),
            bg=FARBEN["accent"], fg="white",
            activebackground="#1A5FA8", activeforeground="white",
            relief="flat", cursor="hand2", pady=10, padx=22,
            command=self._starte_verarbeitung,
        )
        self.btn.pack(side="right")

        # Fortschrittsbalken (versteckt)
        self.progress = ttk.Progressbar(haupt, mode="indeterminate")

    # ── Hilfsmethoden ──────────────────────────────────────────────────────

    def _zeige_platzhalter(self, event=None):
        if not self.textfeld.get("1.0", "end-1c").strip():
            self.textfeld.config(fg="#9CA3AF")
            self.textfeld.delete("1.0", "end")
            self.textfeld.insert("1.0", self._platzhalter_text)

    def _zeige_platzhalter_wenn_leer(self, event=None):
        if not self.textfeld.get("1.0", "end-1c").strip():
            self._zeige_platzhalter()

    def _entferne_platzhalter(self, event=None):
        if self.textfeld.cget("fg") == "#9CA3AF":
            self.textfeld.delete("1.0", "end")
            self.textfeld.config(fg=FARBEN["text"])

    def _leeren(self):
        self.textfeld.config(fg=FARBEN["text"])
        self.textfeld.delete("1.0", "end")
        self._zeige_platzhalter()
        self._set_info("")

    def _waehle_ausgabe(self):
        pfad = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            filetypes=[("PDF-Dateien", "*.pdf")],
            title="PDF speichern unter …",
            initialfile=f"protokoll_{datetime.now().strftime('%Y%m%d')}.pdf",
        )
        if pfad:
            self.ausgabe_var.set(pfad)

    def _pruefe_ollama(self):
        import urllib.request, urllib.error
        try:
            urllib.request.urlopen("http://localhost:11434", timeout=3)
            self.status_dot.config(fg="#4CAF50")
            self.status_label.config(text="Ollama: verbunden")
        except Exception:
            self.status_dot.config(fg="#F44336")
            self.status_label.config(text="Ollama: nicht erreichbar")

    def _set_info(self, text, farbe=None):
        self.info_label.config(text=text, fg=farbe or FARBEN["grau"])

    def _set_busy(self, busy: bool):
        if busy:
            self.btn.config(state="disabled", text="  Wird verarbeitet …  ")
            self.progress.pack(fill="x", padx=20, pady=(0, 8))
            self.progress.start(12)
        else:
            self.progress.stop()
            self.progress.pack_forget()
            self.btn.config(state="normal", text="  PDF erstellen  ")

    # ── Hauptaktion ────────────────────────────────────────────────────────

    def _demo(self):
        ausgabe = self._ausgabe_pfad("beispiel_protokoll.pdf")
        self._set_busy(True)
        self._set_info("Erstelle Demo-PDF …")
        def run():
            try:
                erstelle_pdf(beispiel_daten(), ausgabe)
                self.after(0, lambda: self._fertig(ausgabe))
            except Exception as e:
                self.after(0, lambda: self._fehler(str(e)))
        threading.Thread(target=run, daemon=True).start()

    def _starte_verarbeitung(self):
        notizen = self.textfeld.get("1.0", "end-1c").strip()
        if not notizen or notizen == self._platzhalter_text.strip():
            messagebox.showwarning("Keine Notizen", "Bitte gib zuerst deine Meeting-Notizen ein.")
            return

        modell  = self.modell_var.get()
        ausgabe = self._ausgabe_pfad(f"protokoll_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf")

        self._set_busy(True)
        self._set_info(f"KI analysiert Notizen mit {modell} …")

        def run():
            try:
                daten = ki_verarbeite(notizen, modell)
                self.after(0, lambda: self._set_info("PDF wird erstellt …"))
                erstelle_pdf(daten, ausgabe)
                self.after(0, lambda: self._fertig(ausgabe))
            except SystemExit as e:
                self.after(0, lambda: self._fehler(str(e)))
            except Exception as e:
                self.after(0, lambda: self._fehler(str(e)))

        threading.Thread(target=run, daemon=True).start()

    def _ausgabe_pfad(self, standard: str) -> str:
        pfad = self.ausgabe_var.get().strip()
        if pfad:
            return pfad
        return str(Path.home() / "Desktop" / standard)

    def _fertig(self, pfad: str):
        self._set_busy(False)
        self._set_info(f"Gespeichert: {pfad}", FARBEN["gruen"])
        os.startfile(pfad)

    def _fehler(self, msg: str):
        self._set_busy(False)
        self._set_info("Fehler aufgetreten.", FARBEN["rot"])
        messagebox.showerror("Fehler", msg)


if __name__ == "__main__":
    app = MeetingApp()
    app.mainloop()
