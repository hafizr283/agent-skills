---
name: android-scrcpy
description: Connect, mirror, and control the user's Android phone (Linnex LX 4G Plus, Android 8.1.0) over Wireless ADB or USB using scrcpy and adb. Use when the user asks to connect the phone, open the mirror/terminal, or automate/inspect apps on their Android phone.
---

# Android Control & Mirror (`scrcpy` + `adb`)

## Quick Connect & Open Visible Mirror

The user's workspace `e:\insight\` has `Connect_Phone.ps1` and `Start_Phone_Mirror_Wireless.bat`.

- **Always launch GUI mirror via `explorer.exe`** (processes started directly from the agent's shell do not surface GUI windows on the user's interactive desktop).
- Run the one-step connect + mirror script:

```powershell
powershell -ExecutionPolicy Bypass -File "e:\insight\Connect_Phone.ps1"
```

What it does:
1. Connects to Wireless ADB (`192.168.0.101:5555`).
2. If wireless fails (e.g. after phone reboot) and USB is plugged in, runs `adb tcpip 5555`, detects `wlan0` IP, and connects wirelessly.
3. Opens `Start_Phone_Mirror_Wireless.bat` via `explorer.exe` if `scrcpy` is not already running (`--no-audio` is required on Android 8.1).

## ADB Automation & UI Inspection

Locate `adb.exe` under `$env:LOCALAPPDATA\Microsoft\WinGet\Packages\Genymobile.scrcpy*\*\adb.exe` (or `PATH`):

```powershell
# List installed 3rd-party apps
adb -s 192.168.0.101:5555 shell pm list packages -3

# Launch an app (e.g. Bank Asia)
adb -s 192.168.0.101:5555 shell monkey -p eraapps.bankasia.bdinternetbanking.apps -c android.intent.category.LAUNCHER 1

# Dump current screen UI hierarchy (far faster and more exact than guessing coordinates)
adb -s 192.168.0.101:5555 shell uiautomator dump /sdcard/ui.xml
adb -s 192.168.0.101:5555 pull /sdcard/ui.xml "$env:TEMP\ui.xml"

# Fast chained input in a single adb shell call
adb -s 192.168.0.101:5555 shell "input tap X Y && sleep 0.5 && input text 'TEXT'"
```

## Notes & Gotchas
- **Android 8.1 overlay error:** `"Because an app is obscuring a permission request..."` on USB debugging prompt → close floating bubbles (Messenger Chat Heads, screen dimmers) or toggle *Draw over other apps*.
- **Reboot resets TCP/IP:** Phone reboot or Wi-Fi change clears `tcpip 5555`; plug USB briefly and run `Connect_Phone.ps1` to re-arm wireless ADB.
- **Safety:** Always pause for explicit user confirmation before any final financial send/transfer/OTP action.
