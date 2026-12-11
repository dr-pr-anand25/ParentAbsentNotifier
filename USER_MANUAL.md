# Faculty User Manual — ParentAbsentNotifier

## 1. Preparing Your Student Roster Excel File
Create an `.xlsx` file for each section (for example, `III_CSE_P.xlsx` or `II_ECE_A.xlsx`) with either **7 columns** or **6 columns**:

| Last2Digits | FullRollNo | StudentName | FatherName | FatherPhone | MotherName | MotherPhone |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 01 | 24EG105P01 | Student One | Father One | 9876543210 | Mother One | 9876543211 |

*(Note: If you omit `Last2Digits` and use 6 columns starting with `FullRollNo`, the app automatically extracts the last 2 digits.)*

## 2. One-Time Phone Setup (Android / Redmi / MIUI)
1. Enable **Developer options** on your Android phone (`Settings -> About phone -> tap MIUI/Build version 7 times`).
2. Open **Settings -> Additional settings -> Developer options**:
   - Enable **USB debugging** and **USB debugging (Security settings)** (required on Xiaomi/Redmi phones so ADB can tap Speakerphone and place calls).
   - Enable **Wireless debugging** and pair your laptop once using `adb pair IP:PAIR_PORT`.
   - Enable **Disable adb authorization timeout** and set screen sleep to **10 minutes** during call sessions.

## 3. Recommended Desk Placement
Place your Android phone flat on the desk, **screen facing up**, with its **bottom edge (microphone & loudspeaker) 2–3 inches (5–7 cm) in front of your laptop's front speakers**. Keep laptop speaker volume at **90–100%** and leave the 3.5mm headphone jack unplugged.

## 4. Daily Operating Steps
1. Ensure your laptop and Android phone are on the **same Wi-Fi network** with **Wireless debugging** ON.
2. Double-click **`Absentee_Parent_Caller.bat`** on your Desktop (it automatically discovers your phone via mDNS and closes any locked Excel windows).
3. Verify your **Roster Excel File**, **College Name**, **Department / Course**, and **Class & Section** in the top panel.
4. Type the absentee roll numbers in the input box (comma- or space-separated, e.g., `04, 12, 29` or `4 12 29`).
5. Click **Start Automated Calls & Log to Excel**.
   - The app dials the Father first; if unanswered within 40 seconds, it automatically calls the Mother.
   - Upon pickup, it speaks the Telugu notice, plays a beep, switches to Speakerphone for 12 seconds, records the reply, and logs the English summary into `Parent_Call_Report.xlsx`.
6. Click **Open Call Report Excel** when finished to review the call statuses and parent reasons.

## 5. Troubleshooting
- **App runs in DRY-RUN mode:** Confirm both devices are on the same Wi-Fi and toggle **Wireless debugging** OFF then ON in Developer Options, then re-run `Absentee_Parent_Caller.bat`.
- **Parent cannot hear the notice:** Unplug any wired/Bluetooth headphones from your laptop, set laptop speaker volume to 100%, and keep the phone's bottom microphone 2–3 inches from the laptop speaker.
- **Excel PermissionError:** Close `Parent_Call_Report.xlsx` before starting a new call batch.
