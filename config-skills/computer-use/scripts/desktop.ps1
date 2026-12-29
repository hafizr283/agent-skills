<#
.SYNOPSIS
Observe and control a selected foreground Windows desktop window.

.DESCRIPTION
Actions: list, inspect, focus, click, type, press.
Inspect returns an observation string, visible window bounds and exposed controls.
Click uses window-relative pixel coordinates. Type accepts one printable string.
Press accepts Tab, Shift+Tab, Enter, Escape, Space, arrows, Home, End, PageUp,
PageDown, Backspace, Delete, Ctrl+A, Ctrl+O, Ctrl+S, and Ctrl+Z.
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory, Position = 0)]
    [ValidateSet('list', 'inspect', 'focus', 'click', 'type', 'press')]
    [string]$Action,
    [Int64]$Hwnd,
    [string]$Title,
    [switch]$Screenshot,
    [switch]$Jpeg,
    [ValidateRange(1, 6)]
    [int]$Depth = 3,
    [string]$Observation,
    [int]$X,
    [int]$Y,
    [string]$Text,
    [string]$TextFile,
    [string]$Key
)

$ErrorActionPreference = 'Stop'
if (-not [Environment]::UserInteractive -or [Diagnostics.Process]::GetCurrentProcess().SessionId -eq 0) {
    throw 'Use this helper from the signed-in interactive Windows desktop.'
}

if (-not ('AntigravityDesktop' -as [type])) {
    $csPath = Join-Path $PSScriptRoot 'AntigravityDesktop.cs'
    $cacheDir = if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA 'antigravity-computer-use' } else { Join-Path ([IO.Path]::GetTempPath()) 'antigravity-computer-use' }
    $dllPath = Join-Path $cacheDir 'AntigravityDesktop.dll'
    $needsBuild = -not (Test-Path -LiteralPath $dllPath) -or ((Get-Item -LiteralPath $csPath).LastWriteTimeUtc -gt (Get-Item -LiteralPath $dllPath).LastWriteTimeUtc)
    if ($needsBuild) {
        $csc = Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
        $wpfDir = Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319\WPF'
        if (Test-Path -LiteralPath $csc) {
            if (-not (Test-Path -LiteralPath $cacheDir)) { [void][IO.Directory]::CreateDirectory($cacheDir) }
            $r1 = Join-Path $wpfDir 'UIAutomationClient.dll'
            $r2 = Join-Path $wpfDir 'UIAutomationTypes.dll'
            $r3 = Join-Path $wpfDir 'WindowsBase.dll'
            $out = & $csc /nologo /optimize+ /target:library "/out:$dllPath" "/r:$r1" "/r:$r2" "/r:$r3" $csPath 2>&1
            if ($LASTEXITCODE -ne 0) {
                throw "Failed to compile AntigravityDesktop.dll: $($out -join "`n")"
            }
        } else {
            Add-Type -Path $csPath -ReferencedAssemblies @('UIAutomationClient', 'UIAutomationTypes', 'WindowsBase')
        }
    }
    if (-not ('AntigravityDesktop' -as [type]) -and (Test-Path -LiteralPath $dllPath)) {
        [void][Reflection.Assembly]::LoadFrom($dllPath)
    }
}
[AntigravityDesktop]::UsePhysicalPixels()

$restrictedApps = @(
    'antigravity', 'agy', 'chatgpt', 'codex', 'cmd', 'powershell', 'pwsh',
    'windowsterminal', 'openconsole', 'conhost', 'taskmgr', 'regedit', 'mmc',
    'consent', 'credentialuibroker', 'logonui', 'lockapp', 'winlogon',
    'securityhealthsystray', 'sechealthui', 'systemsettings', '1password', 'keepass',
    'keepassxc', 'bitwarden', 'lastpass'
)

function Get-Target([IntPtr]$Handle) {
    if (-not [AntigravityDesktop]::IsWindow($Handle) -or -not [AntigravityDesktop]::IsWindowVisible($Handle)) {
        throw 'The selected window is no longer visible. Run list again.'
    }
    $windowTitle = [AntigravityDesktop]::Title($Handle)
    if (-not $windowTitle) { throw 'The selected window has no title.' }
    $targetPid = [AntigravityDesktop]::Pid($Handle)
    $application = ([Diagnostics.Process]::GetProcessById($targetPid)).ProcessName
    if ($restrictedApps -contains $application -or ($application -eq 'explorer' -and $windowTitle -eq 'Run')) {
        throw 'This window is outside the desktop helper scope.'
    }
    $nativeRect = New-Object AntigravityDesktop+Rect
    if (-not [AntigravityDesktop]::GetWindowRect($Handle, [ref]$nativeRect)) {
        throw 'Windows did not return target bounds.'
    }
    $width = $nativeRect.Right - $nativeRect.Left
    $height = $nativeRect.Bottom - $nativeRect.Top
    [pscustomobject]@{
        hwnd = $Handle.ToInt64()
        pid = $targetPid
        application = $application
        title = $windowTitle
        foreground = ([AntigravityDesktop]::GetForegroundWindow() -eq $Handle)
        bounds = [ordered]@{ x = $nativeRect.Left; y = $nativeRect.Top; width = $width; height = $height }
        observation = ('{0}:{1}:{2}:{3}:{4}:{5}' -f $Handle.ToInt64(), $targetPid, $nativeRect.Left, $nativeRect.Top, $width, $height)
    }
}

function Assert-Foreground($State) {
    if (-not $State.foreground) { throw 'Select the requested window, then run inspect.' }
}

function Save-WindowScreenshot($State, [bool]$UseJpeg) {
    Assert-Foreground $State
    Add-Type -AssemblyName System.Drawing, System.Windows.Forms
    $rect = [Drawing.Rectangle]::new($State.bounds.x, $State.bounds.y, $State.bounds.width, $State.bounds.height)
    if ($rect.Width -lt 1 -or $rect.Height -lt 1 -or -not [Windows.Forms.SystemInformation]::VirtualScreen.Contains($rect)) {
        throw 'Restore the selected window fully onto the desktop and inspect again.'
    }
    $parent = 'F:\CodexData\temp\antigravity-computer-use\screenshots'
    if (-not (Test-Path -LiteralPath 'F:\CodexData\temp' -PathType Container)) {
        $parent = Join-Path ([IO.Path]::GetTempPath()) 'antigravity-computer-use'
    }
    $folder = [IO.Directory]::CreateDirectory($parent)
    $ext = if ($UseJpeg) { 'jpg' } else { 'png' }
    $path = Join-Path $folder.FullName ("window-" + [Guid]::NewGuid().ToString('N') + "." + $ext)
    $bitmap = [Drawing.Bitmap]::new($rect.Width, $rect.Height)
    $graphics = [Drawing.Graphics]::FromImage($bitmap)
    try {
        $graphics.CopyFromScreen($rect.X, $rect.Y, 0, 0, $rect.Size)
        $after = Get-Target ([IntPtr]$State.hwnd)
        Assert-Foreground $after
        if ($State.observation -ne $after.observation) { throw 'The window moved during capture. Inspect again.' }
        if ($UseJpeg) {
            $codec = [Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() | Where-Object { $_.MimeType -eq 'image/jpeg' } | Select-Object -First 1
            $ep = New-Object Drawing.Imaging.EncoderParameters(1)
            $ep.Param[0] = New-Object Drawing.Imaging.EncoderParameter([Drawing.Imaging.Encoder]::Quality, [long]80)
            $bitmap.Save($path, $codec, $ep)
        } else {
            $bitmap.Save($path, [Drawing.Imaging.ImageFormat]::Png)
        }
    } finally {
        $graphics.Dispose()
        $bitmap.Dispose()
    }
    return $path
}

if ($Action -eq 'list') {
    $windows = [AntigravityDesktop]::ListTargets($Title, $restrictedApps)
    [pscustomobject]@{ windows = @($windows) } | ConvertTo-Json -Depth 5
    return
}

if ($Hwnd -le 0) { throw 'Supply a window handle from list with -Hwnd.' }
$targetHandle = [IntPtr]$Hwnd
$state = Get-Target $targetHandle
if ([AntigravityDesktop]::IsHungAppWindow($targetHandle)) { throw 'The selected app is not responding.' }

if ($Action -eq 'focus') {
    [void][AntigravityDesktop]::Focus($targetHandle)
    Start-Sleep -Milliseconds 120
    $state = Get-Target $targetHandle
    Assert-Foreground $state
    $state | ConvertTo-Json -Depth 5
    return
}

if ($Action -eq 'inspect') {
    $res = [AntigravityDesktop]::FastInspect($targetHandle, $state.bounds.x, $state.bounds.y, $state.pid, $state.foreground, $Depth, 80)
    $state | Add-Member -NotePropertyName controls -NotePropertyValue ($res.controls)
    $state | Add-Member -NotePropertyName focused -NotePropertyValue ($res.focused)
    if ($res.accessibility_error) { $state | Add-Member -NotePropertyName accessibility_error -NotePropertyValue ($res.accessibility_error) }
    if ($Screenshot) { $state | Add-Member -NotePropertyName screenshot -NotePropertyValue (Save-WindowScreenshot $state $Jpeg.IsPresent) }
    $state | ConvertTo-Json -Depth 7 -Compress
    return
}

Assert-Foreground $state
if (-not $Observation -or $Observation -cne $state.observation) {
    throw 'Use the observation value from the latest inspect command for this window.'
}
if ($Action -eq 'click') {
    if (-not $PSBoundParameters.ContainsKey('X') -or -not $PSBoundParameters.ContainsKey('Y') -or
        $X -lt 0 -or $Y -lt 0 -or $X -ge $state.bounds.width -or $Y -ge $state.bounds.height) {
        throw 'Pass a point within the inspected window with -X and -Y.'
    }
    [AntigravityDesktop]::Click($targetHandle, $state.bounds.x + $X, $state.bounds.y + $Y)
} else {
    if ([AntigravityDesktop]::IsFocusedElementPassword()) { throw 'Password input requires the user.' }
    if ($Action -eq 'type') {
        if ($TextFile -and $PSBoundParameters.ContainsKey('Text')) { throw 'Choose -Text or -TextFile.' }
        if ($TextFile) { $Text = [IO.File]::ReadAllText((Resolve-Path -LiteralPath $TextFile).Path) }
        if (-not $Text -or $Text.Length -gt 4000 -or $Text -match '[\u0000-\u001f\u007f]') {
            throw 'Supply 1 to 4,000 printable characters. Use press for navigation keys.'
        }
        Assert-Foreground (Get-Target $targetHandle)
        [AntigravityDesktop]::TypeText($Text)
    } else {
        $plainKeys = @{
            Tab = 9; Enter = 13; Escape = 27; Space = 32; PageUp = 33; PageDown = 34
            End = 35; Home = 36; Left = 37; Up = 38; Right = 39; Down = 40
            Backspace = 8; Delete = 46
        }
        $modifier = 0
        if ($Key -eq 'Shift+Tab') { $modifier = 16; $virtualKey = 9 }
        elseif ($Key -match '^Ctrl[+][AOSZ]$') { $modifier = 17; $virtualKey = [int][char]$Key.Substring(5).ToUpperInvariant() }
        elseif ($Key -and $plainKeys.ContainsKey($Key)) { $virtualKey = $plainKeys[$Key] }
        else { throw 'Use a navigation or editing key listed in Get-Help for this helper.' }
        Assert-Foreground (Get-Target $targetHandle)
        [AntigravityDesktop]::Press([uint16]$virtualKey, [uint16]$modifier)
    }
}
[pscustomobject]@{ action = $Action; hwnd = $Hwnd; refresh = 'inspect' } | ConvertTo-Json -Compress
