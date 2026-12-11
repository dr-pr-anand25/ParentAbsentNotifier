# ParentAbsentNotifier (Multi-Section Edition)

An automated, zero-cost Windows desktop application for college faculty to notify parents of absent students via an Android phone (ADB), deliver natural neural Telugu voice announcements, record parent responses, and log English-translated summaries into Excel using offline AI (`faster-whisper`).

## Key Features
- **Zero-Cost Cellular Calling:** Uses your existing Android phone and SIM plan via Wireless or USB ADB (`platform-tools`).
- **Multi-Section & Dynamic UI:** Browse any `.xlsx` student roster and customize **College Name**, **Department / Course**, and **Class & Section** directly in the GUI.
- **Natural Neural Telugu Voice:** Speaks respectful Telugu announcements (`te-IN-MohanNeural` via `edge-tts`) with automatic fallback to offline TTS.
- **Two-Stage Anti-Echo Audio:** Delivers the notice in earpiece mode (preventing speakerphone echo-cancellation) and automatically activates Speakerphone at max volume during the 12-second recording window.
- **Offline Speech-to-Text & Translation:** Transcribes and translates Telugu or English parent replies into `Parent_Call_Report.xlsx` using `faster-whisper`.

## Quick Setup
1. **Install Python Dependencies:**
   ```powershell
   pip install openpyxl pyttsx3 sounddevice scipy edge-tts pygame faster-whisper
   ```
2. **Add Android Platform-Tools:** Extract Google's `platform-tools` (`adb.exe`) into `E:\GITHUB\ParentAbsentNotifier\platform-tools\`.
3. **Prepare Your Student Roster Excel:** See [USER_MANUAL.md](USER_MANUAL.md) for the exact 6-column or 7-column `.xlsx` template.
4. **Launch:** Double-click `Absentee_Parent_Caller.bat`.

## Privacy & Data Safety
All student Excel files (`*.xlsx`), local settings (`caller_config.json`), and recorded `.wav` audio files (`call_recordings/`) are excluded from Git tracking via `.gitignore`.
