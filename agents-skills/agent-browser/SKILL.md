---
name: agent-browser
description: >-
  Automate web pages and web apps (including Figma) using the `agent-browser` CLI,
  with recipes for viewport testing, DOM/canvas evaluation, and uploading files
  to both visible and dynamically created/hidden file inputs.
---

# agent-browser Automation Skill

Use `agent-browser` for fast, session-persistent browser automation (`--session <name>`).

## Core Commands

```powershell
agent-browser --session my-app open "http://127.0.0.1:8765"
agent-browser --session my-app set viewport 390 844
agent-browser --session my-app snapshot -i
agent-browser --session my-app click "@e1"   # Always quote '@eN' in PowerShell (@ is splat syntax)
agent-browser --session my-app eval "document.title"
agent-browser --session my-app screenshot "out.png"
```

### Connecting to Live Chrome on Windows (Persistent WMI Daemon)

When Chrome uses `chrome://inspect/#remote-debugging`, `http://127.0.0.1:9222/json/version` returns 404 and Windows Job Objects kill child daemons after each command (causing repeated "Allow" popups). Start the native daemon once via WMI using the WebSocket from `DevToolsActivePort`, then reuse `--session <name>` without passing `--cdp` again:

```powershell
$lines = Get-Content "$env:LOCALAPPDATA\Google\Chrome\User Data\DevToolsActivePort"
$ws = "ws://127.0.0.1:$($lines[0])$($lines[1])"
$exe = "E:\Tools\node-v24.18.0-win-x64\node_modules\agent-browser\bin\agent-browser-win32-x64.exe"
$cmd = "cmd.exe /c set AGENT_BROWSER_DEFAULT_TIMEOUT=120000 && `"$exe`" --session my-live --cdp $ws --pin-tab --idle-timeout 0 tab list"
Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{ CommandLine = $cmd }
```

## File Upload Recipes

### 1. Standard `<input type="file">` (visible or already in DOM)

```powershell
agent-browser --session my-app upload "input[type=file]" "E:\path\to\file.png"
```

Multiple files can be passed space-separated:

```powershell
agent-browser --session my-app upload "input[type=file]" "a.png" "b.png"
```

### 2. Dynamic / Hidden `<input type="file">` (e.g. Figma, Drive, custom uploaders)

Apps like Figma often create an `<input type="file">` in memory and call `.click()` on it without appending it to `document.body`, which opens a blocking OS file dialog.

To upload without opening the OS dialog:

1. **Hook `HTMLInputElement.prototype.click` via `eval`** before clicking the app's upload/import button so the created `<input type="file">` is attached to `document.body` instead of opening the native picker:

```powershell
agent-browser --session printroom-figma eval "(() => {
  if (!window.__origFileClick) {
    window.__origFileClick = HTMLInputElement.prototype.click;
    HTMLInputElement.prototype.click = function() {
      if (this.type === 'file') {
        this.style.display = 'none';
        if (!this.isConnected) document.body.appendChild(this);
        window.__capturedFileInput = this;
        return;
      }
      return window.__origFileClick.apply(this, arguments);
    };
  }
})()"
```

2. **Trigger the app's upload/import button** (this creates and registers the input on `document.body`).
3. **Upload directly to the captured input** with `agent-browser upload`:

```powershell
agent-browser --session printroom-figma upload "input[type=file]" "E:\path\to\asset.jpg"
```

4. **Restore `HTMLInputElement.prototype.click`** when done if needed:

```powershell
agent-browser --session printroom-figma eval "if (window.__origFileClick) { HTMLInputElement.prototype.click = window.__origFileClick; delete window.__origFileClick; }"
```
