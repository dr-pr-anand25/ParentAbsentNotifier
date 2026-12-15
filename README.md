# ParentAbsentNotifier (Multi-Section Edition)

An automated, zero-cost Windows desktop application for college faculty to notify parents of absent students via an Android phone (ADB), deliver natural neural Telugu voice announcements, record parent responses, and log English-translated summaries into Excel using offline AI (`faster-whisper`).

## Key Features

- **Zero-Touch Wireless ADB (mDNS):** `Absentee_Parent_Caller.bat` automatically discovers your Android phone over Wi-Fi (`_adb-tls-connect._tcp`), clears stale dumps, closes locked Excel instances, and connects in < 0.2 seconds.
- **Zero-Cost Cellular Calling & Direct Test Dialing:** Uses your existing Android SIM plan via ADB. Enter absentee roll numbers (`05, 18, 24`) or any **10-digit mobile number (`9876543210`)** directly in the GUI for instant test calls without editing a roster.
- **Single End-of-Batch Auto-Retry:** Automatically queues any unanswered student from Pass 1, waits 10 seconds at the end of the batch, and performs **one final retry** (`[RETRY]`) so busy parents are reached without endless call loops.
- **Multi-Section & Dynamic UI:** Browse any `.xlsx` student roster and customize **College Name**, **Department / Course**, and **Class & Section** (auto-saved in `caller_config.json`).
- **Gender-Aware Neural Telugu Voice:** Automatically reads the optional `Gender` / `Sex` column (`M`/`F`) to address parents with **?? ???????** (your son) or **?? ???????** (your daughter).
- **Natural Neural Telugu Voice & Zero-Gap Cue:** Speaks respectful Telangana-style Telugu announcements (`te-IN-MohanNeural` via `edge-tts`) in earpiece mode, followed immediately by a `1000 Hz` beep with zero pre-beep delay so no opening words are missed.
- **Broadcast-Quality Audio Capture:** Switches to Speakerphone at max MIUI call volume (`--stream 0 --set 11` + `KEYCODE_VOLUME_UP`) in parallel with recording, then applies a zero-phase `120?5500 Hz` voice bandpass filter, adaptive noise-floor gate, and smooth `350 ms` dynamic range compressor before saving `.wav` files.
- **Offline Speech-to-Text & Printable Daily Summary Export:** Transcribes and translates Telugu or English parent replies into `Parent_Call_Report.xlsx` using `faster-whisper`, and auto-exports a deduplicated, color-coded **`Daily_Summary_YYYY-MM-DD.xlsx`** report (also accessible anytime via the **Export Daily Summary** button).

## Quick Setup

1. **Install Python Dependencies:**
   ```powershell
   pip install openpyxl pyttsx3 sounddevice scipy numpy edge-tts pygame faster-whisper
   ```
2. **Add Android Platform-Tools:** Extract Google's `platform-tools` (`adb.exe`) into `E:\GITHUB\ParentAbsentNotifier\platform-tools\`.
3. **Prepare Your Student Roster Excel:** See [USER_MANUAL.md](USER_MANUAL.md) for the exact 6-column or 7-column `.xlsx` template.
4. **Launch:** Double-click `Absentee_Parent_Caller.bat`.

## Privacy & Data Safety

All student Excel files (`*.xlsx`), local settings (`caller_config.json`), and recorded `.wav` audio files (`call_recordings/`) are excluded from Git tracking via `.gitignore`.
