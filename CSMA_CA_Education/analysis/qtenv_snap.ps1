# CSMA_CA_Education/analysis/qtenv_snap.ps1
# Requires Windows PowerShell 5.1 and an interactive Windows desktop.

param(
    [Parameter(Mandatory)]$Config,
    [int]$Run = 0,
    [Parameter(Mandatory)][string]$Time,
    [Parameter(Mandatory)][string]$Out,
    [string]$Crop = '',
    [int]$ZoomOut = 0,
    [int]$TimeoutSec = 90
)

Set-StrictMode -Version 2.0
$ErrorActionPreference = 'Stop'

# snap.sh interpolates Config and Time into another shell command.
$configText = [string]$Config
if ($configText -notmatch '\A[A-Za-z0-9_][A-Za-z0-9_.-]*\z') {
    throw 'Config may contain only letters, digits, underscores, dots and hyphens.'
}
if ($Time -notmatch '\A(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?[A-Za-z]*\z') {
    throw 'Time must be a nonnegative number with an optional unit, for example 0.05s.'
}
if ($Run -lt 0 -or $ZoomOut -lt 0 -or $TimeoutSec -le 0) {
    throw 'Run and ZoomOut must be nonnegative; TimeoutSec must be positive.'
}

$cropValues = $null
if (-not [string]::IsNullOrWhiteSpace($Crop)) {
    $parts = $Crop.Split(',')
    if ($parts.Count -ne 4) {
        throw 'Crop must have the form x,y,w,h.'
    }

    $cropValues = New-Object 'int[]' 4
    for ($i = 0; $i -lt 4; $i++) {
        $value = 0
        if (-not [int]::TryParse($parts[$i].Trim(), [ref]$value)) {
            throw 'Each Crop component must be a valid integer.'
        }
        $cropValues[$i] = $value
    }

    if ($cropValues[0] -lt 0 -or $cropValues[1] -lt 0 -or
        $cropValues[2] -le 0 -or $cropValues[3] -le 0) {
        throw 'Crop requires x,y >= 0 and w,h > 0.'
    }
}

$bashExe = 'C:\Program Files\Git\usr\bin\bash.exe'
if (-not (Test-Path -LiteralPath $bashExe -PathType Leaf)) {
    throw "Bash not found: $bashExe"
}
if ([string]::IsNullOrWhiteSpace($PSScriptRoot)) {
    throw 'Save this script as CSMA_CA_Education/analysis/qtenv_snap.ps1 before running it.'
}

$snapPath = Join-Path $PSScriptRoot 'snap.sh'
if (-not (Test-Path -LiteralPath $snapPath -PathType Leaf)) {
    throw "snap.sh not found: $snapPath"
}

$repoRoot = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$snapWindowsPath = (Resolve-Path -LiteralPath $snapPath).ProviderPath
if ($snapWindowsPath -notmatch '\A([A-Za-z]):\\(.*)\z') {
    throw 'snap.sh must reside on a local drive.'
}
$snapBashPath = '/' + $Matches[1].ToLowerInvariant() + '/' +
    $Matches[2].Replace('\', '/')

$outPath = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Out)

Add-Type -AssemblyName System.Drawing, System.Windows.Forms

# A fresh type name permits repeated execution in the same PowerShell session.
$typeName = 'QtenvNative_' + [Guid]::NewGuid().ToString('N')
$source = @"
using System;
using System.Collections.Generic;
using System.ComponentModel;
using System.Runtime.InteropServices;
using System.Text;

public static class $typeName
{
    [StructLayout(LayoutKind.Sequential)]
    public struct RECT
    {
        public int Left, Top, Right, Bottom;
    }

    public delegate bool EnumWindowsProc(IntPtr hwnd, IntPtr parameter);

    [DllImport("user32.dll")]
    public static extern bool EnumWindows(EnumWindowsProc callback, IntPtr parameter);

    [DllImport("user32.dll")]
    public static extern uint GetWindowThreadProcessId(IntPtr hwnd, out uint processId);

    [DllImport("user32.dll")]
    public static extern bool IsWindowVisible(IntPtr hwnd);

    [DllImport("user32.dll")]
    public static extern bool IsWindow(IntPtr hwnd);

    [DllImport("user32.dll", CharSet = CharSet.Unicode)]
    public static extern int GetWindowText(IntPtr hwnd, StringBuilder text, int count);

    [DllImport("user32.dll", SetLastError = true)]
    public static extern bool GetWindowRect(IntPtr hwnd, out RECT rectangle);

    [DllImport("user32.dll", SetLastError = true)]
    public static extern bool MoveWindow(
        IntPtr hwnd, int x, int y, int width, int height, bool repaint);

    [DllImport("user32.dll")]
    public static extern bool ShowWindow(IntPtr hwnd, int command);

    [DllImport("user32.dll")]
    public static extern bool SetForegroundWindow(IntPtr hwnd);

    [DllImport("user32.dll")]
    public static extern IntPtr GetForegroundWindow();

    [DllImport("user32.dll", SetLastError = true)]
    public static extern bool SetCursorPos(int x, int y);

    [DllImport("user32.dll")]
    public static extern void mouse_event(
        uint flags, uint dx, uint dy, uint data, UIntPtr extraInfo);

    [DllImport("user32.dll", SetLastError = true)]
    public static extern bool PostMessage(
        IntPtr hwnd, uint message, IntPtr wParam, IntPtr lParam);

    [DllImport("user32.dll")]
    public static extern bool SetProcessDPIAware();

    [DllImport("user32.dll")]
    public static extern IntPtr SetThreadDpiAwarenessContext(IntPtr context);

    public static IntPtr[] VisibleWindows(int processId)
    {
        List<IntPtr> result = new List<IntPtr>();
        EnumWindowsProc callback = delegate(IntPtr hwnd, IntPtr unused)
        {
            uint owner;
            GetWindowThreadProcessId(hwnd, out owner);
            if (owner == (uint)processId && IsWindowVisible(hwnd))
                result.Add(hwnd);
            return true;
        };

        EnumWindows(callback, IntPtr.Zero);
        GC.KeepAlive(callback);
        return result.ToArray();
    }

    public static string Title(IntPtr hwnd)
    {
        StringBuilder text = new StringBuilder(4096);
        GetWindowText(hwnd, text, text.Capacity);
        return text.ToString();
    }

    public static RECT ReadRect(IntPtr hwnd)
    {
        RECT rectangle;
        if (!GetWindowRect(hwnd, out rectangle))
            throw new Win32Exception(Marshal.GetLastWin32Error());
        return rectangle;
    }
}
"@

Add-Type -TypeDefinition $source -Language CSharp
$native = $typeName -as [type]

function Set-QtenvForeground {
    param([IntPtr]$Handle)

    [void]$native::ShowWindow($Handle, 9) # SW_RESTORE
    for ($attempt = 0; $attempt -lt 10; $attempt++) {
        [void]$native::SetForegroundWindow($Handle)
        Start-Sleep -Milliseconds 100
        if ($native::GetForegroundWindow() -eq $Handle) {
            return
        }
    }
    throw 'Cannot bring Qtenv to the foreground. Keep the desktop unlocked.'
}

function Assert-QtenvAlive {
    $qtenvProcess.Refresh()
    if ($qtenvProcess.HasExited -or -not $native::IsWindow($mainWindow)) {
        throw 'Qtenv exited or its main window disappeared before capture.'
    }
}

$bashProcess = $null
$qtenvProcess = $null
$mainWindow = [IntPtr]::Zero
$keyShell = $null
$bitmap = $null
$croppedBitmap = $null
$graphics = $null
$previousDpiContext = [IntPtr]::Zero
$savedWidth = 0
$savedHeight = 0

try {
    # Use physical screen coordinates where supported.
    try {
        $previousDpiContext = $native::SetThreadDpiAwarenessContext([IntPtr](-4))
    }
    catch [System.EntryPointNotFoundException] {
        [void]$native::SetProcessDPIAware()
    }
    if ($previousDpiContext -eq [IntPtr]::Zero) {
        [void]$native::SetProcessDPIAware()
    }

    # Stop old Qtenv instances before starting another simulation.
    foreach ($oldProcess in @(Get-Process -Name opp_run -ErrorAction SilentlyContinue)) {
        try {
            $oldProcess.Refresh()
            $isOldQtenv = -not $oldProcess.HasExited -and
                $oldProcess.MainWindowTitle -like '*Qtenv*'
        }
        catch {
            continue
        }

        if ($isOldQtenv) {
            Stop-Process -InputObject $oldProcess -Force -ErrorAction Stop
            if (-not $oldProcess.WaitForExit(5000)) {
                throw "Could not stop old Qtenv PID $($oldProcess.Id)."
            }
        }
    }

    # Start-Process does not wait for snap.sh/Qtenv to finish.
    # Config and Time contain no shell metacharacters after validation above.
    $arguments = '--noprofile --norc "{0}" {1} {2} {3}' -f `
        $snapBashPath, $configText, $Run, $Time

    $launchTime = Get-Date
    $bashProcess = Start-Process -FilePath $bashExe `
        -ArgumentList $arguments `
        -WorkingDirectory $repoRoot `
        -WindowStyle Hidden `
        -PassThru

    $timer = [Diagnostics.Stopwatch]::StartNew()
    while ($mainWindow -eq [IntPtr]::Zero) {
        foreach ($candidate in @(Get-Process -Name opp_run -ErrorAction SilentlyContinue)) {
            try {
                $candidate.Refresh()
                if ($candidate.HasExited -or $candidate.StartTime -lt $launchTime) {
                    continue
                }

                foreach ($handle in @($native::VisibleWindows($candidate.Id))) {
                    if ($native::Title($handle) -like '*Qtenv*') {
                        $qtenvProcess = $candidate
                        $mainWindow = $handle
                        break
                    }
                }
            }
            catch {
                # A candidate can exit while its properties are being read.
                continue
            }

            if ($mainWindow -ne [IntPtr]::Zero) {
                break
            }
        }

        if ($mainWindow -ne [IntPtr]::Zero) {
            break
        }

        $bashProcess.Refresh()
        if ($bashProcess.HasExited) {
            throw "snap.sh exited before Qtenv appeared; exit code: $($bashProcess.ExitCode)."
        }
        if ($timer.Elapsed.TotalSeconds -ge $TimeoutSec) {
            throw "Timeout after ${TimeoutSec}s waiting for the Qtenv main window."
        }
        Start-Sleep -Milliseconds 100
    }

    [void]$native::ShowWindow($mainWindow, 9)
    if (-not $native::MoveWindow($mainWindow, 0, 0, 1536, 860, $true)) {
        throw 'MoveWindow failed for the Qtenv main window.'
    }
    Set-QtenvForeground $mainWindow

    $keyShell = New-Object -ComObject WScript.Shell

    if ($ZoomOut -gt 0) {
        $rectangle = $native::ReadRect($mainWindow)

        # The center of the main window is inside the canvas in this layout.
        $clickX = $rectangle.Left + [int](($rectangle.Right - $rectangle.Left) / 2)
        $clickY = $rectangle.Top + [int](($rectangle.Bottom - $rectangle.Top) / 2)

        if (-not $native::SetCursorPos($clickX, $clickY)) {
            throw 'Cannot move the mouse cursor to the canvas.'
        }
        $native::mouse_event(0x0002, 0, 0, 0, [UIntPtr]::Zero) # LEFTDOWN
        $native::mouse_event(0x0004, 0, 0, 0, [UIntPtr]::Zero) # LEFTUP
        Start-Sleep -Milliseconds 150

        for ($i = 0; $i -lt $ZoomOut; $i++) {
            Assert-QtenvAlive
            if ($native::GetForegroundWindow() -ne $mainWindow) {
                throw 'Qtenv lost foreground focus while zooming.'
            }
            $keyShell.SendKeys('^-')
            Start-Sleep -Milliseconds 100
        }
    }

    Assert-QtenvAlive
    Set-QtenvForeground $mainWindow
    Start-Sleep -Seconds 5  # đợi Qtenv dựng xong mạng, nhấn F5 sớm sẽ báo 'No network has been set up yet'
    Set-QtenvForeground $mainWindow
    $keyShell.SendKeys('{F5}')

    # Wait for a visible top-level window owned by the same process.
    $dialog = [IntPtr]::Zero
    $timer.Restart()
    while ($dialog -eq [IntPtr]::Zero) {
        Assert-QtenvAlive

        foreach ($handle in @($native::VisibleWindows($qtenvProcess.Id))) {
            # Thanh công cụ nổi của canvas không có tiêu đề; hộp thoại kết thúc thì có.
            $t = $native::Title($handle)
            if ($handle -ne $mainWindow -and $t -ne '' -and $t -notlike '*Qtenv*') {
                Write-Host "dialog: '$t'"
                if ($t -eq 'Error') {  # giữ ảnh hộp thoại lỗi để đọc nguyên nhân
                    Start-Sleep -Milliseconds 500
                    $sb = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
                    $eb = New-Object System.Drawing.Bitmap $sb.Width, $sb.Height
                    [System.Drawing.Graphics]::FromImage($eb).CopyFromScreen(0, 0, 0, 0, $eb.Size)
                    $eb.Save("$outPath.error.png"); $eb.Dispose()
                }
                $dialog = $handle
                break
            }
        }

        if ($dialog -ne [IntPtr]::Zero) {
            break
        }
        if ($timer.Elapsed.TotalSeconds -ge $TimeoutSec) {
            throw "Timeout after ${TimeoutSec}s waiting for the completion dialog at sim-time-limit=$Time."
        }
        Start-Sleep -Milliseconds 100
    }

    # Address the dialog directly; no ENTER is sent to an unrelated window.
    $dialogTitle = $native::Title($dialog)
    if (-not $native::PostMessage(
        $dialog, 0x0010, [IntPtr]::Zero, [IntPtr]::Zero
    )) {
        if ($native::IsWindow($dialog) -and $native::IsWindowVisible($dialog)) {
            throw "Cannot close Qtenv dialog: $dialogTitle"
        }
    }

    $timer.Restart()
    while ($native::IsWindow($dialog) -and $native::IsWindowVisible($dialog)) {
        Assert-QtenvAlive
        if ($timer.Elapsed.TotalSeconds -ge $TimeoutSec) {
            throw "Timeout after ${TimeoutSec}s waiting for dialog '$dialogTitle' to close."
        }
        Start-Sleep -Milliseconds 100
    }

    Assert-QtenvAlive
    Set-QtenvForeground $mainWindow
    Start-Sleep -Milliseconds 1500
    Assert-QtenvAlive

    $rectangle = $native::ReadRect($mainWindow)
    $width = $rectangle.Right - $rectangle.Left
    $height = $rectangle.Bottom - $rectangle.Top
    if ($width -le 0 -or $height -le 0) {
        throw 'Qtenv has an invalid window rectangle.'
    }

    if ($null -ne $cropValues) {
        $cropRight = [long]$cropValues[0] + $cropValues[2]
        $cropBottom = [long]$cropValues[1] + $cropValues[3]
        if ($cropRight -gt $width -or $cropBottom -gt $height) {
            throw "Crop lies outside the Qtenv window (${width}x${height})."
        }
    }

    $bitmap = [System.Drawing.Bitmap]::new(
        $width, $height,
        [System.Drawing.Imaging.PixelFormat]::Format32bppArgb
    )
    $graphics = [System.Drawing.Graphics]::FromImage($bitmap)
    $graphics.CopyFromScreen(
        $rectangle.Left, $rectangle.Top, 0, 0, $bitmap.Size,
        [System.Drawing.CopyPixelOperation]::SourceCopy
    )
    $graphics.Dispose()
    $graphics = $null

    $imageToSave = $bitmap
    if ($null -ne $cropValues) {
        $cropRectangle = [System.Drawing.Rectangle]::new(
            $cropValues[0], $cropValues[1], $cropValues[2], $cropValues[3]
        )
        $croppedBitmap = $bitmap.Clone($cropRectangle, $bitmap.PixelFormat)
        $imageToSave = $croppedBitmap
    }

    $parentDirectory = [IO.Path]::GetDirectoryName($outPath)
    [void][IO.Directory]::CreateDirectory($parentDirectory)
    $imageToSave.Save($outPath, [System.Drawing.Imaging.ImageFormat]::Png)
    $savedWidth = $imageToSave.Width
    $savedHeight = $imageToSave.Height
}
finally {
    if ($null -ne $graphics) { $graphics.Dispose() }
    if ($null -ne $croppedBitmap) { $croppedBitmap.Dispose() }
    if ($null -ne $bitmap) { $bitmap.Dispose() }

    # Kill the launching Bash tree, including intermediate OMNeT++ shells.
    if ($null -ne $bashProcess) {
        try {
            $bashProcess.Refresh()
            if (-not $bashProcess.HasExited) {
                & "$env:SystemRoot\System32\taskkill.exe" `
                    /PID $bashProcess.Id /T /F 2>&1 | Out-Null
            }
        }
        catch {
            # Continue with explicit process cleanup below.
        }
    }

    foreach ($processToStop in @($qtenvProcess, $bashProcess)) {
        if ($null -eq $processToStop) { continue }
        try {
            $processToStop.Refresh()
            if (-not $processToStop.HasExited) {
                Stop-Process -InputObject $processToStop -Force -ErrorAction Stop
                if (-not $processToStop.WaitForExit(5000)) {
                    Write-Warning "PID $($processToStop.Id) has not exited."
                }
            }
        }
        catch {
            Write-Warning "Cleanup PID $($processToStop.Id): $($_.Exception.Message)"
        }
    }

    if ($null -ne $keyShell) {
        [void][Runtime.InteropServices.Marshal]::FinalReleaseComObject($keyShell)
    }
    if ($previousDpiContext -ne [IntPtr]::Zero) {
        [void]$native::SetThreadDpiAwarenessContext($previousDpiContext)
    }
}

Write-Output ("Saved PNG: {0} ({1}x{2})" -f $outPath, $savedWidth, $savedHeight)
