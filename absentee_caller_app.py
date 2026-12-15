import os, re, json, time, subprocess, threading
from datetime import datetime
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext
import openpyxl
from openpyxl.styles import Font, PatternFill
import pyttsx3
import sounddevice as sd
from scipy.io.wavfile import write as wav_write

DEFAULT_MASTER_XLSX = "students_master.xlsx"
REPORT_XLSX = "Parent_Call_Report.xlsx"
CONFIG_JSON = "caller_config.json"
REC_DIR = "call_recordings"
os.makedirs(REC_DIR, exist_ok=True)

DEFAULT_CONFIG = {
    "roster_path": DEFAULT_MASTER_XLSX,
    "college": "Anurag University",
    "department": "Computer Science Department",
    "class_section": "Third Year CSE Section P",
}

def load_config() -> dict:
    cfg = dict(DEFAULT_CONFIG)
    if os.path.exists(CONFIG_JSON):
        try:
            with open(CONFIG_JSON, "r", encoding="utf-8") as f:
                cfg.update(json.load(f))
        except Exception:
            pass
    return cfg

def save_config(cfg: dict):
    with open(CONFIG_JSON, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2, ensure_ascii=False)

def normalize_gender(val) -> str:
    s = str(val or "").strip().lower()
    if s in ("m", "male", "boy", "son"):
        return "M"
    if s in ("f", "female", "girl", "daughter"):
        return "F"
    return ""

def normalize_gender(val) -> str:
    s = str(val or "").strip().lower()
    if s in ("m", "male", "boy", "son"): return "M"
    if s in ("f", "female", "girl", "daughter"): return "F"
    return ""

def create_sample_excel(filepath: str):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Students"
    ws.append(["Last2Digits", "FullRollNo", "StudentName", "Gender", "FatherName", "FatherPhone", "MotherName", "MotherPhone"])
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="1F4E78")
    ws.append(["01", "24EG105P01", "Sample Student", "M", "Sample Father", "9876543210", "Sample Mother", "9876543211"])
    wb.save(filepath)

def load_student_list(filepath: str) -> list:
    if not os.path.exists(filepath): create_sample_excel(filepath)
    wb = openpyxl.load_workbook(filepath)
    ws = wb.active
    hdr = [str(c or "").strip().lower() for c in next(ws.iter_rows(min_row=1, max_row=1, values_only=True))]
    g_idx = next((i for i, h in enumerate(hdr) if h in ("gender", "sex")), None)
    has_l2 = len(hdr) >= 7 and ("last2" in hdr[0] or "digit" in hdr[0])
    rows = []
    for r in ws.iter_rows(min_row=2, values_only=True):
        if not r: continue
        gender = normalize_gender(r[g_idx]) if (g_idx is not None and g_idx < len(r)) else ""
        ng = [v for i, v in enumerate(r) if i != g_idx]
        if has_l2:
            if len(ng) < 2 or not ng[1]: continue
            roll = str(ng[1]).strip().upper()
            last2 = str(ng[0] or roll[-2:]).strip().zfill(2)
            st, fa, fp, mo, mp = [str(x or "").strip() for x in (list(ng[2:7]) + [""]*5)[:5]]
        else:
            if not ng or not ng[0]: continue
            roll = str(ng[0]).strip().upper()
            last2 = roll[-2:].zfill(2)
            st, fa, fp, mo, mp = [str(x or "").strip() for x in (list(ng[1:6]) + [""]*5)[:5]]
        rows.append({"last2": last2, "roll": roll, "student": st, "gender": gender, "father": fa, "f_phone": fp, "mother": mo, "m_phone": mp})
    return rows

def adb_cmd(args: list) -> str:
    adb_exe = os.path.join("platform-tools", "adb.exe") if os.path.exists(os.path.join("platform-tools", "adb.exe")) else "adb"
    try:
        res = subprocess.run([adb_exe] + args, capture_output=True, text=True, timeout=10)
        return res.stdout.strip()
    except Exception as e:
        return f"ADB_ERR: {e}"

def get_call_state() -> int:
    out = adb_cmd(["shell", "dumpsys", "telephony.registry"])
    states = [int(x) for x in re.findall(r"mCallState=(\d)", out)]
    return 2 if 2 in states else (1 if 1 in states else 0)

def generate_telugu_mp3(text: str) -> str:
    import asyncio, edge_tts, tempfile
    tmp_mp3 = os.path.join(tempfile.gettempdir(), "parent_notice_te.mp3")
    if os.path.exists(tmp_mp3):
        try:
            os.remove(tmp_mp3)
        except Exception:
            pass
    async def _gen():
        for voice_id, rate_val, pitch_val in [
            ("te-IN-ShrutiNeural", "-7%", "-2Hz"),
            ("te-IN-MohanNeural", "-6%", "-1Hz"),
        ]:
            try:
                communicate = edge_tts.Communicate(text, voice=voice_id, rate=rate_val, pitch=pitch_val)
                await communicate.save(tmp_mp3)
                if os.path.exists(tmp_mp3) and os.path.getsize(tmp_mp3) > 1000:
                    return
            except Exception:
                continue
    asyncio.run(_gen())
    return tmp_mp3

def play_telugu_mp3(mp3_path: str, fallback_text: str):
    try:
        import pygame
        pygame.mixer.quit()
        pygame.mixer.init(frequency=24000)
        pygame.mixer.music.load(mp3_path)
        pygame.mixer.music.set_volume(1.0)
        pygame.mixer.music.play()
        while pygame.mixer.music.get_busy():
            time.sleep(0.1)
        pygame.mixer.music.unload()
        pygame.mixer.quit()
    except Exception:
        engine = pyttsx3.init()
        engine.setProperty("rate", 150)
        engine.say(fallback_text)
        engine.runAndWait()

def record_parent_reply(filepath: str, seconds: int = 12, fs: int = 16000):
    import numpy as np
    from scipy.signal import butter, filtfilt
    audio = sd.rec(int(seconds * fs), samplerate=fs, channels=1, dtype="float32")
    sd.wait()
    sig = audio.flatten()
    sig = sig - np.mean(sig)
    b, a = butter(3, [120 / (fs / 2), 5500 / (fs / 2)], btype="band")
    sig = filtfilt(b, a, sig)
    win = int(0.35 * fs)
    rms = np.sqrt(np.convolve(sig**2, np.ones(win) / win, mode="same") + 1e-8)
    noise_floor = np.percentile(rms, 25)
    target_rms = 0.14
    gain = np.clip(target_rms / np.maximum(rms, max(noise_floor * 2.2, 0.025)), 1.0, 4.5)
    smooth_win = int(0.20 * fs)
    gain = np.convolve(gain, np.ones(smooth_win) / smooth_win, mode="same")
    sig = sig * gain
    peak = np.max(np.abs(sig)) + 1e-8
    if peak > 0.90:
        sig = (sig / peak) * 0.90
    wav_write(filepath, fs, (sig * 32767).astype(np.int16))


_WHISPER_MODEL = None
def _translate_telugu_to_english(raw_text: str) -> str:
    import urllib.request, urllib.parse
    # 1. Try local Ollama first (if running on laptop) for context-aware college attendance translation
    try:
        tags_req = urllib.request.urlopen("http://localhost:11434/api/tags", timeout=0.8)
        models = json.loads(tags_req.read().decode("utf-8")).get("models", [])
        if models:
            model_name = models[0]["name"]
            prompt = (
                "Translate this parent's phone reply (which may be in Telugu, English, or mixed Telugu-English) "
                "about why their college student was absent today into one short, clear, accurate English sentence. "
                "Output ONLY the English translation, nothing else:\n\n" + raw_text
            )
            payload = json.dumps({"model": model_name, "prompt": prompt, "stream": False}).encode("utf-8")
            req = urllib.request.Request("http://localhost:11434/api/generate", data=payload, headers={"Content-Type": "application/json"})
            resp = urllib.request.urlopen(req, timeout=8)
            ans = json.loads(resp.read().decode("utf-8")).get("response", "").strip()
            if ans:
                return ans
    except Exception:
        pass
    # 2. Try free Google Translate endpoint (no API key required)
    try:
        q = urllib.parse.quote(raw_text)
        url = f"https://googleapis.com{q}"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        resp = urllib.request.urlopen(req, timeout=4)
        data = json.loads(resp.read().decode("utf-8"))
        translated = "".join(part[0] for part in data[0] if part and part[0]).strip()
        if translated:
            return translated
    except Exception:
        pass
    return ""

def transcribe_reply(filepath: str, default_note: str = "Auto-Log") -> str:
    global _WHISPER_MODEL
    if not filepath or not os.path.exists(filepath):
        return default_note
    try:
        from faster_whisper import WhisperModel
        if _WHISPER_MODEL is None:
            _WHISPER_MODEL = WhisperModel("small", device="cpu", compute_type="int8")
        # Step A: Transcribe exact spoken words with Silero VAD enabled (prevents silence hallucinations)
        segments, info = _WHISPER_MODEL.transcribe(
            filepath,
            beam_size=5,
            task="transcribe",
            vad_filter=True,
            vad_parameters={"min_silence_duration_ms": 400},
            condition_on_previous_text=False,
            no_speech_threshold=0.55,
            initial_prompt="Parent explaining student absence reason: fever, health issue, hospital, out of station, function, bus missed, personal work."
        )
        raw_text = " ".join(s.text.strip() for s in segments).strip()
        if not raw_text:
            return "No clear speech detected"
        if info.language == "en" and all(ord(ch) < 128 for ch in raw_text):
            return f"[EN] {raw_text}"
        # Step B: Translate Telugu / mixed speech to clean English
        eng = _translate_telugu_to_english(raw_text)
        if eng:
            return f"{eng} (Raw: {raw_text})"
        # Step C: Offline fallback using Whisper's built-in translate task with VAD
        seg_en, _ = _WHISPER_MODEL.transcribe(
            filepath,
            beam_size=5,
            task="translate",
            vad_filter=True,
            vad_parameters={"min_silence_duration_ms": 400},
            condition_on_previous_text=False
        )
        en_fallback = " ".join(s.text.strip() for s in seg_en).strip()
        return f"{en_fallback} (Raw: {raw_text})" if en_fallback else raw_text
    except Exception as e:
        return f"Recorded (Whisper error: {e})"

def append_to_excel_log(row_data: list):
    if not os.path.exists(REPORT_XLSX):
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "CallLog"
        headers = ["Date", "Time", "ClassSection", "RollNo", "StudentName", "CalledParent", "PhoneCalled", "CallStatus", "AudioFile", "Notes"]
        ws.append(headers)
        for cell in ws[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="1F4E78")
    else:
        wb = openpyxl.load_workbook(REPORT_XLSX)
        ws = wb.active
    ws.append(row_data)
    wb.save(REPORT_XLSX)

def export_daily_summary(cfg: dict, target_date: str = None) -> str:
    if not os.path.exists(REPORT_XLSX):
        return ""
    target_date = target_date or datetime.now().strftime("%Y-%m-%d")
    wb_in = openpyxl.load_workbook(REPORT_XLSX)
    ws_in = wb_in.active
    by_roll, order = {}, []
    for row in ws_in.iter_rows(min_row=2, values_only=True):
        if not row or str(row[0]) != target_date:
            continue
        roll = str(row[3] or "")
        key = f"{roll}_{row[6]}" if roll == "DIRECT-TEST" else roll
        if key not in by_roll:
            by_roll[key] = list(row)
            order.append(key)
        else:
            if str(row[7]).startswith("Answered") or not str(by_roll[key][7]).startswith("Answered"):
                by_roll[key] = list(row)
    if not order:
        return ""
    out_file = f"Daily_Summary_{target_date}.xlsx"
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = f"Summary_{target_date}"
    ws.append([cfg.get("college", "Institution")])
    ws["A1"].font = Font(size=13, bold=True, color="1F4E78")
    ws.append([f"Department: {cfg.get('department', '')} | Class & Section: {cfg.get('class_section', '')} | Date: {target_date}"])
    ws["A2"].font = Font(size=10, bold=True)
    ans = sum(1 for k in order if str(by_roll[k][7]).startswith("Answered"))
    ws.append([f"Total Absentees: {len(order)} | Parents Reached: {ans} | Unanswered: {len(order) - ans}"])
    ws["A3"].font = Font(size=10, italic=True)
    ws.append([])
    ws.append(["S.No", "Roll No", "Student Name", "Parent Contacted", "Phone Number", "Final Status", "Parent Reason / Notes"])
    for c in ws[5]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="1F4E78")
    for idx, k in enumerate(order, 1):
        r = by_roll[k]
        st = str(r[7])
        ws.append([idx, r[3], r[4], r[5], r[6], st, r[9]])
        sc = ws.cell(row=5 + idx, column=6)
        sc.fill = PatternFill("solid", fgColor="E2EFDA" if st.startswith("Answered") else "FCE4D6")
        sc.font = Font(bold=True, color="274E13" if st.startswith("Answered") else "9C0006")
    for ci, w in enumerate([7, 16, 24, 22, 15, 22, 48], 1):
        ws.column_dimensions[openpyxl.utils.get_column_letter(ci)].width = w
    wb.save(out_file)
    return out_file

def export_daily_summary(cfg: dict, target_date: str = None) -> str:
    if not os.path.exists(REPORT_XLSX):
        return ""
    target_date = target_date or datetime.now().strftime("%Y-%m-%d")
    wb_in = openpyxl.load_workbook(REPORT_XLSX)
    ws_in = wb_in.active
    by_roll = {}
    order = []
    for row in ws_in.iter_rows(min_row=2, values_only=True):
        if not row or str(row[0]) != target_date:
            continue
        roll = str(row[3] or "")
        key = f"{roll}_{row[6]}" if roll == "DIRECT-TEST" else roll
        if key not in by_roll:
            by_roll[key] = list(row)
            order.append(key)
        else:
            prev_ans = str(by_roll[key][7]).startswith("Answered")
            curr_ans = str(row[7]).startswith("Answered")
            if curr_ans or not prev_ans:
                by_roll[key] = list(row)
    if not order:
        return ""
    out_file = f"Daily_Summary_{target_date}.xlsx"
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = f"Summary_{target_date}"
    ws.append([cfg.get("college", "Institution"), "", "", "", "", "", ""])
    ws["A1"].font = Font(size=13, bold=True, color="1F4E78")
    ws.append([f"Department: {cfg.get('department', '')}   |   Class & Section: {cfg.get('class_section', '')}   |   Date: {target_date}"])
    ws["A2"].font = Font(size=10, bold=True)
    answered_cnt = sum(1 for k in order if str(by_roll[k][7]).startswith("Answered"))
    unans_cnt = len(order) - answered_cnt
    ws.append([f"Total Absentees Processed: {len(order)}   |   Parents Reached: {answered_cnt}   |   Unanswered: {unans_cnt}"])
    ws["A3"].font = Font(size=10, italic=True, color="333333")
    ws.append([])
    headers = ["S.No", "Roll No", "Student Name", "Parent Contacted", "Phone Number", "Final Status", "Parent Reason / Notes"]
    ws.append(headers)
    for cell in ws[5]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="1F4E78")
    for idx, k in enumerate(order, start=1):
        r = by_roll[k]
        status_str = str(r[7])
        ws.append([idx, r[3], r[4], r[5], r[6], status_str, r[9]])
        st_cell = ws.cell(row=5 + idx, column=6)
        if status_str.startswith("Answered"):
            st_cell.fill = PatternFill("solid", fgColor="E2EFDA")
            st_cell.font = Font(bold=True, color="274E13")
        else:
            st_cell.fill = PatternFill("solid", fgColor="FCE4D6")
            st_cell.font = Font(bold=True, color="9C0006")
    widths = [7, 16, 24, 22, 15, 22, 48]
    for col_i, w in enumerate(widths, start=1):
        ws.column_dimensions[openpyxl.utils.get_column_letter(col_i)].width = w
    wb.save(out_file)
    return out_file

class AbsenteeCallerGUI:
    def __init__(self, root):
        self.root = root
        self.cfg = load_config()
        self.root.title("Absentee Parent Auto-Caller (Multi-Section Edition)")
        self.root.geometry("860x620")
        self.root.minsize(860, 600)
        self.root.configure(padx=16, pady=12)

        meta_frame = tk.LabelFrame(root, text="Institution & Section Details (Editable & Auto-Saved)", font=("Segoe UI", 9, "bold"), padx=10, pady=8)
        meta_frame.pack(fill="x", pady=(0, 10))

        tk.Label(meta_frame, text="Roster Excel File:", font=("Segoe UI", 9)).grid(row=0, column=0, sticky="w", pady=2)
        self.roster_var = tk.StringVar(value=self.cfg["roster_path"])
        tk.Entry(meta_frame, textvariable=self.roster_var, font=("Consolas", 9), width=46).grid(row=0, column=1, sticky="we", padx=6)
        tk.Button(meta_frame, text="Browse Excel...", font=("Segoe UI", 8, "bold"), command=self.browse_excel).grid(row=0, column=2, padx=2)

        tk.Label(meta_frame, text="College Name:", font=("Segoe UI", 9)).grid(row=1, column=0, sticky="w", pady=2)
        self.college_var = tk.StringVar(value=self.cfg["college"])
        tk.Entry(meta_frame, textvariable=self.college_var, font=("Segoe UI", 9), width=46).grid(row=1, column=1, columnspan=2, sticky="we", padx=6)

        tk.Label(meta_frame, text="Department / Course:", font=("Segoe UI", 9)).grid(row=2, column=0, sticky="w", pady=2)
        self.dept_var = tk.StringVar(value=self.cfg["department"])
        tk.Entry(meta_frame, textvariable=self.dept_var, font=("Segoe UI", 9), width=46).grid(row=2, column=1, columnspan=2, sticky="we", padx=6)

        tk.Label(meta_frame, text="Class & Section:", font=("Segoe UI", 9)).grid(row=3, column=0, sticky="w", pady=2)
        self.class_var = tk.StringVar(value=self.cfg["class_section"])
        tk.Entry(meta_frame, textvariable=self.class_var, font=("Segoe UI", 9), width=46).grid(row=3, column=1, columnspan=2, sticky="we", padx=6)
        meta_frame.columnconfigure(1, weight=1)

        tk.Label(root, text="Enter Absentee Roll Numbers OR Direct 10-Digit Test Phone Numbers (comma/space separated):", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        tk.Label(root, text="Example: 05, 18, 24  or  9966808929 (Direct numbers dial immediately without needing a roster row)", font=("Segoe UI", 9), fg="#555").pack(anchor="w", pady=(0, 6))
        self.entry_var = tk.StringVar()
        self.entry_box = tk.Entry(root, textvariable=self.entry_var, font=("Consolas", 14), width=52)
        self.entry_box.pack(fill="x", pady=(0, 10))
        self.entry_box.focus()

        btn_frame = tk.Frame(root)
        btn_frame.pack(fill="x", pady=(0, 10))
        self.start_btn = tk.Button(btn_frame, text="Start Automated Calls & Log to Excel", font=("Segoe UI", 10, "bold"), bg="#1f4e78", fg="white", padx=14, pady=6, command=self.start_calls_thread)
        self.start_btn.pack(side="left")
        tk.Button(btn_frame, text="Open Call Report Excel", font=("Segoe UI", 9), padx=10, pady=6, command=lambda: os.startfile(REPORT_XLSX) if os.path.exists(REPORT_XLSX) else messagebox.showinfo("Info", "No calls logged yet.")).pack(side="left")
        tk.Button(btn_frame, text="Export Daily Summary", font=("Segoe UI", 9, "bold"), bg="#2e7d32", fg="white", padx=10, pady=6, command=self.export_summary_now).pack(side="left", padx=8)

        tk.Label(root, text="Live Call & Recording Status:", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.log_area = scrolledtext.ScrolledText(root, height=14, font=("Consolas", 10), state="disabled")
        self.log_area.pack(fill="both", expand=True, pady=(4, 0))
        self.refresh_roster_status()

    def browse_excel(self):
        chosen = filedialog.askopenfilename(title="Select Student Roster Excel File", filetypes=[("Excel Files", "*.xlsx"), ("All Files", "*.*")])
        if chosen:
            self.log_area.config(state="normal")
            self.log_area.delete("1.0", tk.END)
            self.log_area.config(state="disabled")
        if chosen:
            self.roster_var.set(chosen)
            self.persist_settings()
            self.refresh_roster_status()

    def open_roster_excel(self):
        path = self.roster_var.get().strip() or DEFAULT_MASTER_XLSX
        if not os.path.exists(path):
            create_sample_excel(path)
        os.startfile(path)

    def persist_settings(self):
        self.cfg = {
            "roster_path": self.roster_var.get().strip() or DEFAULT_MASTER_XLSX,
            "college": self.college_var.get().strip() or DEFAULT_CONFIG["college"],
            "department": self.dept_var.get().strip() or DEFAULT_CONFIG["department"],
            "class_section": self.class_var.get().strip() or DEFAULT_CONFIG["class_section"],
        }
        save_config(self.cfg)

    def refresh_roster_status(self):
        path = self.roster_var.get().strip() or DEFAULT_MASTER_XLSX
        rows = load_student_list(path)
        self.log(f"[READY] Loaded {len(rows)} students from '{os.path.basename(path)}' ({self.class_var.get().strip()}).")

    def log(self, msg: str):
        self.log_area.config(state="normal")
        self.log_area.insert(tk.END, msg + "\n")
        self.log_area.see(tk.END)
        self.log_area.config(state="disabled")

    def start_calls_thread(self):
        raw = self.entry_var.get().strip()
        if not raw:
            messagebox.showwarning("Input Required", "Enter at least one roll number (e.g., 05, 18, 24).")
            return
        self.persist_settings()
        self.start_btn.config(state="disabled")
        threading.Thread(target=self.process_calls, args=(raw,), daemon=True).start()

    def build_telugu_notice(self, greeting_name: str, student_name: str, gender: str = "") -> str:
        college, dept, cls_sec = self.cfg["college"], self.cfg["department"], self.cfg["class_section"]
        g = normalize_gender(gender)
        rel = "\u0c2e\u0c40 \u0c05\u0c2c\u0c4d\u0c2c\u0c3e\u0c2f\u0c3f" if g == "M" else ("\u0c2e\u0c40 \u0c05\u0c2e\u0c4d\u0c2e\u0c3e\u0c2f\u0c3f" if g == "F" else "\u0c2e\u0c40 \u0c35\u0c3f\u0c26\u0c4d\u0c2f\u0c3e\u0c30\u0c4d\u0c25\u0c3f")
        return (
            f"\u0c28\u0c2e\u0c38\u0c4d\u0c15\u0c3e\u0c30\u0c02 {greeting_name} \u0c17\u0c3e\u0c30\u0c41... "
            f"\u0c2e\u0c47\u0c2e\u0c41 {college}, {dept} \u0c28\u0c41\u0c02\u0c21\u0c3f \u0c15\u0c3e\u0c32\u0c4d \u0c1a\u0c47\u0c38\u0c4d\u0c24\u0c41\u0c28\u0c4d\u0c28\u0c3e\u0c2e\u0c41. "
            f"{rel}, {student_name}, {cls_sec}, \u0c08\u0c30\u0c4b\u0c1c\u0c41 \u0c15\u0c3e\u0c32\u0c47\u0c1c\u0c40\u0c15\u0c3f \u0c30\u0c3e\u0c32\u0c47\u0c26\u0c41. "
            f"\u0c26\u0c2f\u0c1a\u0c47\u0c38\u0c3f, \u0c2c\u0c40\u0c2a\u0c4d \u0c36\u0c2c\u0c4d\u0c26\u0c02 \u0c24\u0c30\u0c4d\u0c35\u0c3e\u0c24, \u0c08\u0c30\u0c4b\u0c1c\u0c41 \u0c0e\u0c02\u0c26\u0c41\u0c15\u0c41 \u0c30\u0c3e\u0c32\u0c47\u0c26\u0c4b \u0c15\u0c3e\u0c30\u0c23\u0c02 \u0c1a\u0c46\u0c2a\u0c4d\u0c2a\u0c02\u0c21\u0c3f."
        )

    def dial_and_record(self, info: dict, parent_label: str, parent_name: str, phone: str, today_str: str, adb_ready: bool):
        wav_name = os.path.join(REC_DIR, f"{today_str}_{info['roll']}_{parent_label}_{datetime.now().strftime('%H%M%S')}.wav")
        if not adb_ready:
            time.sleep(0.8)
            return True, "Simulated (Connect Phone)", "N/A (Dry Run)"
        greeting_name = parent_name if parent_name else "Parent"
        msg = self.build_telugu_notice(greeting_name, info["student"], info.get("gender", ""))
        try:
            mp3_file = generate_telugu_mp3(msg)
        except Exception as e:
            self.log(f"   [WARN] Telugu TTS generation failed: {e}")
            mp3_file = ""
        clean_num = re.sub(r"[^0-9]", "", phone)
        if len(clean_num) == 12 and clean_num.startswith("91"):
            clean_num = clean_num[2:]
        adb_cmd(["shell", "input", "keyevent", "KEYCODE_WAKEUP"])
        adb_cmd(["shell", "input", "swipe", "540", "1800", "540", "600", "250"])
        time.sleep(0.6)
        dial_res = adb_cmd(["shell", "am", "start", "-a", "android.intent.action.CALL", "-d", f"tel:{clean_num}"])
        if "Error" in dial_res or "Exception" in dial_res:
            self.log(f"   [ADB_ERR] {dial_res.strip()}")
        time.sleep(2.5)
        adb_cmd(["shell", "media", "volume", "--show", "--stream", "0", "--set", "15"])
        answered = False
        for sec in range(40):
            time.sleep(1)
            t_out = adb_cmd(["shell", "dumpsys", "telecom"])
            blocks = t_out.split("CallTC@")
            last_call = blocks[-1] if len(blocks) > 1 else ""
            if "SET_ACTIVE" in last_call and "SET_DISCONNECTED" not in last_call:
                answered = True
                break
            if sec >= 3 and ("SET_DISCONNECTED" in last_call or get_call_state() == 0):
                break
        if answered:
            self.log(f"   -> Connected to {parent_label} ({greeting_name})! Speaking full Telugu notice...")
            play_telugu_mp3(mp3_file, msg)
            import winsound
            winsound.Beep(1000, 300)
            def _enable_speaker():
                adb_cmd(["shell", "input", "tap", "218", "1988"])
                time.sleep(0.35)
                adb_cmd(["shell", "media", "volume", "--stream", "0", "--set", "11"])
                for _ in range(4):
                    adb_cmd(["shell", "input", "keyevent", "24"])
            threading.Thread(target=_enable_speaker, daemon=True).start()
            self.log("   -> Recording parent response (12 seconds)...")
            record_parent_reply(wav_name, seconds=12)
            adb_cmd(["shell", "input", "keyevent", "KEYCODE_ENDCALL"])
            return True, f"Answered ({parent_label})", wav_name
        adb_cmd(["shell", "input", "keyevent", "KEYCODE_ENDCALL"])
        return False, f"Not Answered ({parent_label})", "N/A"

    def save_current_meta(self):
        self.cfg["roster_path"] = self.roster_var.get().strip()
        self.cfg["college"] = self.college_var.get().strip()
        self.cfg["department"] = self.dept_var.get().strip()
        self.cfg["class_section"] = self.class_var.get().strip()
        try:
            with open(CONFIG_JSON, "w", encoding="utf-8") as f:
                json.dump(self.cfg, f, indent=2)
        except Exception:
            pass

    def export_summary_now(self):
        self.save_current_meta()
        out = export_daily_summary(self.cfg)
        if out and os.path.exists(out):
            self.log(f"[SUMMARY] Exported printable daily sheet -> {out}")
            os.startfile(out)
        else:
            messagebox.showinfo("Info", "No calls logged for today yet.")

    def _call_student_once(self, info: dict, today_str: str, cls_sec: str, adb_ready: bool, is_retry: bool = False) -> bool:
        now_time = datetime.now().strftime("%H:%M:%S")
        tag = "[RETRY]" if is_retry else "[STUDENT]"
        self.log(f"\n{tag} {info['roll']} - {info['student']} ({cls_sec})")
        targets = []
        if info["f_phone"]:
            targets.append(("Father", info["father"], info["f_phone"]))
        if info["m_phone"]:
            targets.append(("Mother", info["mother"], info["m_phone"]))
        if not targets:
            self.log("   [WARN] No valid parent phone number in roster!")
            append_to_excel_log([today_str, now_time, cls_sec, info["roll"], info["student"], "N/A", "N/A", "No Parent Phone", "N/A", "Update roster"])
            return True
        final_status, called_who, called_num, final_wav, ok = "Not Answered", targets[0][1], targets[0][2], "N/A", False
        for p_label, p_name, p_num in targets:
            self.log(f"   -> Calling {p_label}: {p_name} ({p_num})...")
            ok, st, wv = self.dial_and_record(info, p_label, p_name, p_num, today_str, adb_ready)
            final_status, called_who, called_num, final_wav = st, f"{p_label}: {p_name}", p_num, wv
            if ok:
                break
            self.log(f"   -> {p_label} did not answer. Trying next parent contact...")
        if not ok and is_retry:
            final_status = "Not Answered (Retry Failed)"
        note_text = transcribe_reply(final_wav, f"{cls_sec} Auto-Log") if ok else f"{cls_sec} Auto-Log"
        if ok:
            self.log(f"   -> Parent Reply: {note_text}")
        append_to_excel_log([today_str, now_time, cls_sec, info["roll"], info["student"], called_who, called_num, final_status, final_wav, note_text])
        self.log(f"   [LOGGED] {info['roll']} -> {final_status} saved to {REPORT_XLSX}")
        return ok

    def export_summary_now(self):
        self.save_current_meta()
        out = export_daily_summary(self.cfg)
        if out and os.path.exists(out):
            self.log(f"[SUMMARY] Exported printable daily sheet -> {out}")
            os.startfile(out)
        else:
            messagebox.showinfo("Info", "No calls logged for today yet.")

    def _call_student_once(self, info: dict, today_str: str, cls_sec: str, adb_ready: bool, is_retry: bool = False) -> bool:
        now_time = datetime.now().strftime("%H:%M:%S")
        tag = "[RETRY]" if is_retry else "[STUDENT]"
        self.log(f"\n{tag} {info['roll']} - {info['student']} ({cls_sec})")
        targets = []
        if info["f_phone"]:
            targets.append(("Father", info["father"], info["f_phone"]))
        if info["m_phone"]:
            targets.append(("Mother", info["mother"], info["m_phone"]))
        if not targets:
            self.log("   [WARN] No valid parent phone number in roster!")
            append_to_excel_log([today_str, now_time, cls_sec, info["roll"], info["student"], "N/A", "N/A", "No Parent Phone", "N/A", "Update roster"])
            return True
        final_status, called_who, called_num, final_wav, ok = "Not Answered", targets[0][1], targets[0][2], "N/A", False
        for p_label, p_name, p_num in targets:
            self.log(f"   -> Calling {p_label}: {p_name} ({p_num})...")
            ok, st, wv = self.dial_and_record(info, p_label, p_name, p_num, today_str, adb_ready)
            final_status, called_who, called_num, final_wav = st, f"{p_label}: {p_name}", p_num, wv
            if ok:
                break
            self.log(f"   -> {p_label} did not answer. Trying next parent contact...")
        if not ok and is_retry:
            final_status = "Not Answered (Retry Failed)"
        note_text = transcribe_reply(final_wav, f"{cls_sec} Auto-Log") if ok else f"{cls_sec} Auto-Log"
        if ok:
            self.log(f"   -> Parent Reply: {note_text}")
        append_to_excel_log([today_str, now_time, cls_sec, info["roll"], info["student"], called_who, called_num, final_status, final_wav, note_text])
        self.log(f"   [LOGGED] {info['roll']} -> {final_status} saved to {REPORT_XLSX}")
        return ok

    def _is_headphone_output(self) -> str:
        try:
            out_idx = sd.default.device[1]
            if out_idx is not None and out_idx >= 0:
                dev_name = sd.query_devices(out_idx).get("name", "")
                low = dev_name.lower()
                if any(k in low for k in ("headphone", "headset", "earphone", "airpods", "buds", "bluetooth")):
                    return dev_name
        except Exception:
            pass
        return ""

    def process_calls(self, raw_input: str):
        try:
            hp_dev = self._is_headphone_output()
            if hp_dev:
                self.log(f"[ERROR] Laptop sound is routed to Headphones ({hp_dev})! Switch output to Speakers first.")
                messagebox.showwarning(
                    "Headphones Detected ? Switch to Speakers",
                    f"Laptop audio output is currently set to:\n'{hp_dev}'\n\n"
                    "The phone microphone cannot hear the Telugu announcement through headphones.\n\n"
                    "Please unplug your headphones or switch Windows Sound output to 'Speakers', then click Start again."
                )
                return
            roster = load_student_list(self.cfg["roster_path"])
            tokens = [t.strip().upper() for t in raw_input.replace(",", " ").split() if t.strip()]
            adb_ready = "\tdevice" in adb_cmd(["devices"])
            if not adb_ready:
                mdns_out = adb_cmd(["mdns", "services"])
                for line in mdns_out.splitlines():
                    if "_adb-tls-connect._tcp" in line:
                        parts = line.split()
                        if parts:
                            adb_cmd(["connect", parts[-1]])
                adb_ready = "\tdevice" in adb_cmd(["devices"])
            if not adb_ready:
                self.log("[ERROR] Phone not detected! Check that Laptop & Phone are on the SAME Wi-Fi and Wireless Debugging is ON.")
                proceed_sim = messagebox.askyesno(
                    "Phone Not Connected (Wi-Fi Mismatch?)",
                    "Redmi 9 Prime is NOT connected over ADB!\n\n"
                    "Please check:\n"
                    "1. Laptop and Phone are on the SAME Wi-Fi (or Mobile Hotspot).\n"
                    "2. 'Wireless debugging' is toggled ON in Developer Options.\n\n"
                    "Click NO to cancel and connect your phone first.\n"
                    "Click YES only if you intentionally want Dry-Run Simulation mode.",
                    default="no"
                )
                if not proceed_sim:
                    self.log("[CANCELLED] Call batch stopped so you can connect your phone.")
                    return
                self.log("[WARN] User confirmed DRY-RUN Simulation mode.")
            today_str = datetime.now().strftime("%Y-%m-%d")
            cls_sec = self.cfg["class_section"]
            unanswered_queue = []
            for tok in tokens:
                digits_only = re.sub(r"\D", "", tok)
                if len(digits_only) >= 10:
                    clean_num = digits_only[-10:]
                    matches = [{"last2": "99", "roll": "DIRECT-TEST", "student": "Test Student", "father": "Test Contact", "f_phone": clean_num, "mother": "", "m_phone": ""}]
                else:
                    code = tok.zfill(2) if tok.isdigit() else tok
                    matches = [s for s in roster if (s["last2"] == code if tok.isdigit() else s["roll"].endswith(code))]
                if not matches:
                    self.log(f"[SKIP] No student found matching '{tok}'.")
                    continue
                for info in matches:
                    if not self._call_student_once(info, today_str, cls_sec, adb_ready, is_retry=False) and adb_ready:
                        unanswered_queue.append(info)
            if unanswered_queue and adb_ready:
                self.log(f"\n[AUTO-RETRY] {len(unanswered_queue)} unanswered contact(s) queued. Waiting 10s before single final retry...")
                time.sleep(10)
                for info in unanswered_queue:
                    self._call_student_once(info, today_str, cls_sec, adb_ready, is_retry=True)
            summary_path = export_daily_summary(self.cfg, today_str)
            if summary_path:
                self.log(f"\n[SUMMARY] Daily absentee summary exported -> {summary_path}")
            self.log("[COMPLETE] All absentees processed! Click Open Call Report Excel or Export Daily Summary.")
        finally:
            self.start_btn.config(state="normal")

if __name__ == "__main__":
    root = tk.Tk()
    app = AbsenteeCallerGUI(root)
    root.mainloop()
