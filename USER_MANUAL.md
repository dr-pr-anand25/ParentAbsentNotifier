# Faculty User Manual ? ParentAbsentNotifier

## 1. Preparing Your Student Roster Excel File
Create an `.xlsx` file for each section (for example, `III_CSE_P.xlsx` or `II_ECE_A.xlsx`) with either **7 columns** or **6 columns**:

| Last2Digits | FullRollNo | StudentName | Gender | FatherName | FatherPhone | MotherName | MotherPhone |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 01 | 24EG105P01 | Student One | M | Father One | 9876543210 | Mother One | 9876543211 |

*(Note: If you omit `Last2Digits` and use 6 columns starting with `FullRollNo`, the app automatically extracts the last 2 digits.)*

## 2. One-Time Phone Setup (Android / Redmi / MIUI)
1. Enable **Developer options** on your Android phone (`Settings -> About phone -> tap MIUI/Build version 7 times`).
2. Open **Settings -> Additional settings -> Developer options**:
   - Enable **USB debugging** and **USB debugging (Security settings)** (required on Xiaomi/Redmi phones so ADB can tap Speakerphone and place calls).
   - Enable **Wireless debugging** and pair your laptop once using `adb pair IP:PAIR_PORT`.
   - Enable **Disable adb authorization timeout** and set screen sleep to **10 minutes** during call sessions.

## 3. Recommended Desk Placement & Laptop Audio Settings
- Place your Android phone flat on the desk, **screen facing up**, with its **bottom edge (microphone & loudspeaker) 2?3 inches (5?7 cm) in front of your laptop's front speakers**.
- Set your laptop speaker volume to **90?100%** and leave the 3.5mm headphone jack unplugged.
- Set your laptop's built-in microphone level to **100%** (in Windows Sound Settings, disabling *Audio Enhancements* on the microphone array prevents aggressive noise-suppression from clipping phone speaker audio).

## 4. Daily Operating Steps & Direct Test Dialing
1. Ensure your laptop and Android phone are on the **same Wi-Fi network** with **Wireless debugging** ON.
2. Double-click **`Absentee_Parent_Caller.bat`** on your Desktop (it automatically discovers your phone via mDNS and closes any locked Excel windows).
3. Verify your **Roster Excel File**, **College Name**, **Department / Course**, and **Class & Section** in the top panel.
4. Enter absentee roll numbers in the input box (comma- or space-separated, e.g., `04, 12, 29`).
   - **Direct Test-Number Dialing:** To test audio or reach an unlisted number without adding a row to Excel, simply type a **10-digit mobile number** (e.g., `9966808929` or `+91 99668 08929`) directly into the same box. It will dial immediately and log under `DIRECT-TEST`.
5. Click **Start Automated Calls & Log to Excel**.
   - **Pass 1:** The app dials the Father first; if unanswered within 40 seconds, it automatically calls the Mother. Upon pickup, it speaks the Telugu notice in earpiece mode, plays an immediate `1000 Hz` beep with zero gap, activates Speakerphone at maximum call volume, captures 12 seconds of smoothed/filtered audio, and logs the English summary into `Parent_Call_Report.xlsx`.
   - **Single End-of-Batch Auto-Retry:** If any student's Father and Mother both go unanswered in Pass 1, the app automatically waits 10 seconds at the end of the batch and performs **one final retry** (`[RETRY]`), logging the updated outcome.
6. **Reviewing Logs & Exporting Printable Daily Summary:**
   - At the end of every batch, the app automatically generates **`Daily_Summary_YYYY-MM-DD.xlsx`** containing your institution header banner, total counts (*Total Absentees*, *Parents Reached*, *Unanswered*), color-coded final statuses, and deduplicated parent notes.
   - You can also click **Export Daily Summary** (green button) anytime to regenerate and open today's printable HOD/Coordinator summary sheet, or click **Open Call Report Excel** to inspect the raw attempt-by-attempt log.
