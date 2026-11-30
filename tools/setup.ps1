# NHL 24 PC - setup: extract the PKG, patch the game, configure the emulator, create a desktop shortcut.
param([string]$Pkg = '')
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot\common.ps1"
Set-Location -LiteralPath $Root
Add-Type -AssemblyName System.Windows.Forms

# Every message is shown in English and, on the next line, in Russian.
function Say([string]$t, [string]$c = 'Gray', [string]$ru = '') {
    Write-Host $t -ForegroundColor $c
    if ($ru) { Write-Host ('  ' + $ru) -ForegroundColor $c }
}
function Step([string]$t, [string]$ru = '') { Write-Host ''; Write-Host ('== ' + $t + $(if ($ru) { ' / ' + $ru } else { '' })) -ForegroundColor Cyan }
function Fail([string]$t, [string]$ru = '') {
    Write-Host ''; Write-Host ('ERROR: ' + $t) -ForegroundColor Red
    if ($ru) { Write-Host ('ОШИБКА: ' + $ru) -ForegroundColor Red }
    Write-Host ''; Read-Host 'Press Enter to close / Нажмите Enter, чтобы закрыть'; exit 1
}

Write-Host ''
Write-Host '  NHL 24 PC - setup / установка' -ForegroundColor White
Write-Host '  ------------------------------' -ForegroundColor DarkGray

# 1. Package files
Step 'Checking files' 'Проверка файлов'
$exe = Join-Path $Root $ExeName
if (-not (Test-Path -LiteralPath $exe)) { Fail "$ExeName not found. Run setup from the NHL 24 PC folder." "$ExeName не найден. Запускайте установку из папки NHL 24 PC." }
$pf = @($env:ProgramFiles, ${env:ProgramFiles(x86)}) | Where-Object { $_ }
if ($pf | Where-Object { $Root -like ($_ + '*') }) { Fail 'The folder is inside Program Files, the emulator cannot write there. Move it, e.g. to C:\Games\NHL24.' 'Папка лежит в Program Files, туда эмулятор не может писать. Перенесите её, например в C:\Games\NHL24.' }
if (Test-GameRunning) { Fail 'The game is running. Close it and run setup again.' 'Игра запущена. Закройте её и запустите установку снова.' }
Say 'OK' 'Green'

# 2. Game files
Step 'Game files' 'Файлы игры'

function Test-GameFolder([string]$dir) {
    return (Test-Path -LiteralPath (Join-Path $dir 'eboot.bin')) -and (Test-Path -LiteralPath (Join-Path $dir 'sce_sys\param.sfo'))
}

# Point game\ at a folder that already holds the extracted game (a junction, nothing is copied).
function Use-ExistingFolder([string]$dir) {
    $dir = (Resolve-Path -LiteralPath $dir).Path.TrimEnd('\')
    if (-not (Test-GameFolder $dir)) {
        # a folder above the game was picked (another NHL24PC build, the PKG tool's output folder...): look inside,
        # base game first (an update folder alone is not enough), the shortest path wins
        $sub = Get-ChildItem -LiteralPath $dir -Directory -Recurse -Depth 3 -ErrorAction SilentlyContinue |
            Where-Object { $_.Name -ne 'game-UPDATE' -and (Test-GameFolder $_.FullName) } |
            Sort-Object { $_.FullName.Length } | Select-Object -First 1
        if ($sub) { $dir = $sub.FullName; Say ("Found the game in / Игра найдена в: {0}" -f $dir) 'Green' } else { Fail "No eboot.bin and sce_sys\param.sfo in $dir. Pick the folder that contains eboot.bin." "В $dir нет eboot.bin и sce_sys\param.sfo. Выберите папку, в которой лежит eboot.bin." }
    }
    # the update folder of another NHL24PC install was picked: take the base game next to it
    $sibGame = Join-Path (Split-Path -Parent $dir) 'game'
    if ((Split-Path -Leaf $dir) -eq 'game-UPDATE' -and (Test-GameFolder $sibGame)) { $dir = (Resolve-Path -LiteralPath $sibGame).Path.TrimEnd('\') }
    $game = Join-Path $Root 'game'
    if ($dir -eq $game) { return }
    if (Test-Path -LiteralPath $game) {
        $item = Get-Item -LiteralPath $game -Force
        if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) { [IO.Directory]::Delete($game) }      # old link, target untouched
        elseif (@(Get-ChildItem -LiteralPath $game -Force).Count -eq 0) { Remove-Item -LiteralPath $game -Force }
        else {
            $bak = $game + '_old_' + (Get-Date -Format 'yyyyMMdd_HHmmss')
            Rename-Item -LiteralPath $game (Split-Path -Leaf $bak)
            Say ("The previous game folder was renamed to {0} - delete it if you do not need it." -f (Split-Path -Leaf $bak)) 'Yellow' ("Старая папка игры переименована в {0} - удалите её, если не нужна." -f (Split-Path -Leaf $bak))
        }
    }
    New-Item -ItemType Junction -Path $game -Target $dir | Out-Null
    Say ("Using the game in {0} (linked as the game folder, nothing copied)." -f $dir) 'Green' ("Используется игра из {0} (подключена как папка game, ничего не копируется)." -f $dir)
    # another NHL24PC install with the 1.60 update next to its game: link the update as well
    $sibUpd = Join-Path (Split-Path -Parent $dir) 'game-UPDATE'
    if (-not (Test-Path -LiteralPath $UpdateDir) -and (Test-GameFolder $sibUpd)) {
        New-Item -ItemType Junction -Path $UpdateDir -Target ((Resolve-Path -LiteralPath $sibUpd).Path) | Out-Null
        Say ("Found the game update next to it, linked it too: {0}" -f $sibUpd) 'Green' ("Рядом найдено обновление игры, оно тоже подключено: {0}" -f $sibUpd)
    }
}

# Sound + taskbar flash, so a long step is noticed even when the window is in the background.
function Notify {
    try { [System.Media.SystemSounds]::Asterisk.Play() } catch { }
    try {
        if (-not ('NhlFlash' -as [type])) {
            Add-Type -TypeDefinition @"
using System; using System.Runtime.InteropServices;
public static class NhlFlash {
    [StructLayout(LayoutKind.Sequential)] struct FLASHWINFO { public uint cbSize; public IntPtr hwnd; public uint dwFlags; public uint uCount; public uint dwTimeout; }
    [DllImport("user32.dll")] static extern bool FlashWindowEx(ref FLASHWINFO f);
    [DllImport("kernel32.dll")] static extern IntPtr GetConsoleWindow();
    public static void Flash() {
        var f = new FLASHWINFO(); f.cbSize = (uint)Marshal.SizeOf(f); f.hwnd = GetConsoleWindow();
        f.dwFlags = 3 | 12; f.uCount = 5; f.dwTimeout = 0;   // FLASHW_ALL | FLASHW_TIMERNOFG
        FlashWindowEx(ref f);
    }
}
"@
        }
        [NhlFlash]::Flash()
    } catch { }
}

$script:ExtractMarker = Join-Path $Root 'user\extract_incomplete.txt'
$script:UpdateMarker  = Join-Path $Root 'user\extract_update_incomplete.txt'

# Deletes the (partial) extracted game\ folder. Never follows a link into someone else's folder.
function Remove-GameFolder([string]$game = (Join-Path $Root 'game')) {
    if (-not (Test-Path -LiteralPath $game)) { return $true }
    if ((Get-Item -LiteralPath $game -Force).Attributes -band [IO.FileAttributes]::ReparsePoint) { [IO.Directory]::Delete($game); return $true }
    for ($i = 0; $i -lt 10; $i++) {
        try { Remove-Item -LiteralPath $game -Recurse -Force -ErrorAction Stop; return $true } catch { Start-Sleep -Seconds 1 }
    }
    return -not (Test-Path -LiteralPath $game)
}

function Test-CancelKey {
    try {
        while ([Console]::KeyAvailable) {
            $k = [Console]::ReadKey($true)
            if ($k.Key -eq 'Escape' -or ($k.Key -eq 'C' -and ($k.Modifiers -band [ConsoleModifiers]::Control))) { return $true }
        }
    } catch { }
    return $false
}

# Runs the PKG extraction with a progress bar (bytes written to game\ vs. PKG size).
# Esc or Ctrl+C cancels it and deletes everything extracted so far.
# Last "error: ..." line the extractor wrote, or its last line, for the failure message.
function Get-ExtractError {
    $xlog = Join-Path $Root 'user\log\extract.log'
    try {
        $lines = @(Get-Content -LiteralPath $xlog -ErrorAction Stop) + @(Get-Content -LiteralPath ($xlog + '.err') -ErrorAction SilentlyContinue) | Where-Object { $_ -and $_ -notmatch '^progress ' }
        $err = @($lines | Where-Object { $_ -match '^error' }) | Select-Object -Last 1
        if ($err) { return $err }
        return ($lines | Select-Object -Last 1)
    } catch { return '' }
}

function Invoke-Extract([string]$tool, [string[]]$toolArgs, [long]$pkgBytes, [string]$game = (Join-Path $Root 'game'), [string]$marker = $ExtractMarker) {
    New-Item -ItemType Directory -Path (Split-Path -Parent $marker) -Force | Out-Null
    Set-Content -LiteralPath $marker -Value ('Extraction started ' + (Get-Date)) -Encoding ASCII
    $oldCtrlC = $false
    try { $oldCtrlC = [Console]::TreatControlCAsInput; [Console]::TreatControlCAsInput = $true } catch { }
    $cancelled = $false
    try {
        # the extractor's own messages ("error: ...") go to user\log\extract.log for the failure text
        $xlog = Join-Path $Root 'user\log\extract.log'
        New-Item -ItemType Directory -Path (Split-Path -Parent $xlog) -Force | Out-Null
        $p = Start-Process -FilePath $tool -ArgumentList $toolArgs -WorkingDirectory $Root -NoNewWindow -PassThru `
            -RedirectStandardOutput $xlog -RedirectStandardError ($xlog + '.err')
        $null = $p.Handle   # keep the handle, otherwise ExitCode is empty once the process is gone
        $t0 = Get-Date; $lastScan = [datetime]::MinValue; $done = 0L
        while (-not $p.HasExited) {
            Start-Sleep -Milliseconds 250
            if (Test-CancelKey) { $cancelled = $true; break }
            if (((Get-Date) - $lastScan).TotalSeconds -lt 3) { continue }
            $lastScan = Get-Date
            $done = 0L
            if (Test-Path -LiteralPath $game) {
                try { foreach ($f in [IO.Directory]::EnumerateFiles($game, '*', 'AllDirectories')) { $done += (New-Object IO.FileInfo $f).Length } } catch { }
            }
            $pct = [math]::Min(99, [int](100 * $done / [math]::Max([long]1, $pkgBytes)))
            $el = (Get-Date) - $t0
            $status = '{0:N1} / {1:N1} GB   {2:mm\:ss}   (Esc = cancel / отмена)' -f ($done / 1GB), ($pkgBytes / 1GB), $el
            Write-Progress -Activity 'Extracting / Распаковка' -Status $status -PercentComplete $pct
        }
    } finally {
        Write-Progress -Activity 'Extracting / Распаковка' -Completed
        try { [Console]::TreatControlCAsInput = $oldCtrlC } catch { }
    }
    if ($cancelled) {
        Write-Host ''
        Say 'Cancelling: stopping the extraction...' 'Yellow' 'Отмена: останавливаю распаковку...'
        try { Stop-Process -Id $p.Id -Force -ErrorAction Stop } catch { }
        try { [void]$p.WaitForExit(15000) } catch { }
        Say 'Deleting the partly extracted files...' 'Yellow' 'Удаляю частично распакованные файлы...'
        $ok = Remove-GameFolder $game
        Remove-Item -LiteralPath $marker -Force -ErrorAction SilentlyContinue
        Notify
        if ($ok) { Say 'Cancelled. Everything extracted so far was deleted.' 'Green' 'Отменено. Всё, что успело распаковаться, удалено.' }
        else { Say ('Cancelled, but some files are still in use. Delete the folder by hand: ' + $game) 'Yellow' ('Отменено, но часть файлов занята. Удалите папку вручную: ' + $game) }
        Write-Host ''; Read-Host 'Press Enter to close / Нажмите Enter, чтобы закрыть'; exit 2
    }
    $p.WaitForExit()
    return $p
}

function Install-FromPkg([string]$pkgPath) {
    if ($pkgPath -eq '') {
        Say 'Pick the NHL 24 BASE GAME PKG, version 1.00 (the 1.60 update is installed afterwards, option 3).' 'Yellow' 'Выберите PKG БАЗОВОЙ игры NHL 24, версия 1.00 (обновление 1.60 ставится потом, пункт 3).'
        $dlg = New-Object System.Windows.Forms.OpenFileDialog
        $dlg.Title = 'NHL 24 base game PKG (v1.00)'
        $dlg.Filter = 'PS4 PKG (*.pkg)|*.pkg|All files (*.*)|*.*'
        if ($dlg.ShowDialog() -ne 'OK') { Fail 'No PKG selected.' 'PKG не выбран.' }
        $pkgPath = $dlg.FileName
    }
    if (-not (Test-Path -LiteralPath $pkgPath)) { Fail "File not found: $pkgPath" "Файл не найден: $pkgPath" }
    $info = Get-PkgInfo $pkgPath
    if ($info['CATEGORY'] -eq 'gp') { Install-Update $pkgPath $info; return }
    if ($info['APP_VER']) { Say ("PKG: {0} [{1}] version {2}" -f $info['TITLE'], $info['TITLE_ID'], $info['APP_VER']) }
    $game = Join-Path $Root 'game'
    $baseEboot = Join-Path $game 'eboot.bin'
    if ((Test-Path -LiteralPath $game) -and ((Get-Item -LiteralPath $game -Force).Attributes -band [IO.FileAttributes]::ReparsePoint)) {
        [IO.Directory]::Delete($game)    # was linked to an external folder: unlink, never extract into someone else's folder
    }
    $sizeGb = [math]::Round((Get-Item -LiteralPath $pkgPath).Length / 1GB, 1)
    $drive = (Get-Item -LiteralPath $Root).PSDrive
    if ($drive -and $drive.Free -and ($drive.Free / 1GB) -lt ($sizeGb + 5)) { Fail ("Not enough disk space on {0}: {1:N0} GB free, about {2:N0} GB needed." -f $drive.Name, ($drive.Free / 1GB), ($sizeGb + 5)) ("Мало места на диске {0}: свободно {1:N0} ГБ, нужно около {2:N0} ГБ." -f $drive.Name, ($drive.Free / 1GB), ($sizeGb + 5)) }
    Say ("Extracting {0} ({1} GB). This takes a few minutes..." -f (Split-Path -Leaf $pkgPath), $sizeGb) 'Gray' 'Распаковка, это займёт несколько минут...'
    if (Test-Path -LiteralPath $game) {
        Say 'Deleting the previous game folder before extracting again...' 'Gray' 'Удаляю прежнюю папку игры перед новой распаковкой...'
        if (-not (Remove-GameFolder)) { Fail ('Could not delete ' + $game + ' - close programs that use it and try again.') ('Не удалось удалить ' + $game + ' - закройте программы, которые её используют, и попробуйте снова.') }
    }
    $pkgArgs = @('--extract-pkg', ('"' + $pkgPath + '"'), '--extract-to', 'game')
    $p = Invoke-Extract $exe $pkgArgs ((Get-Item -LiteralPath $pkgPath).Length)
    $oldExe = Join-Path $Root 'nhl24.exe'
    if (-not (Test-Path -LiteralPath $baseEboot) -and (Test-Path -LiteralPath $oldExe)) {
        Say 'Retrying with the old emulator nhl24.exe...' 'Yellow' 'Пробую ещё раз старым эмулятором nhl24.exe...'
        $p = Invoke-Extract $oldExe $pkgArgs ((Get-Item -LiteralPath $pkgPath).Length)
    }
    if (-not (Test-Path -LiteralPath $baseEboot)) { [void](Remove-GameFolder); Remove-Item -LiteralPath $ExtractMarker -Force -ErrorAction SilentlyContinue; Notify; $why = Get-ExtractError; Fail ("The game was not extracted (exit code {0}): {1}`nMake sure this is the NHL 24 PS4 PKG. Details: user\log\extract.log" -f $p.ExitCode, $why) ("Игра не распаковалась (код {0}): {1}`nПроверьте, что это PKG NHL 24 для PS4 (если PKG из нескольких частей - выбирайте первую). Подробности: user\log\extract.log" -f $p.ExitCode, $why) }
    Remove-Item -LiteralPath $ExtractMarker -Force -ErrorAction SilentlyContinue
    Say 'Extracted.' 'Green' 'Распаковано.'
    Notify
}

# Game update (1.60): extracted next to the game into game-UPDATE, which the emulator mounts over
# game\. Deleting game-UPDATE goes back to 1.00.
function Install-Update([string]$pkgPath, $info = $null) {
    if ($pkgPath -eq '') {
        Say 'Pick the NHL 24 UPDATE PKG (version 1.60) for the same region as your game.' 'Yellow' 'Выберите PKG ОБНОВЛЕНИЯ NHL 24 (версия 1.60) того же региона, что и игра.'
        $dlg = New-Object System.Windows.Forms.OpenFileDialog
        $dlg.Title = 'NHL 24 update PKG (v1.60)'
        $dlg.Filter = 'PS4 PKG (*.pkg)|*.pkg|All files (*.*)|*.*'
        if ($dlg.ShowDialog() -ne 'OK') { Fail 'No PKG selected.' 'PKG не выбран.' }
        $pkgPath = $dlg.FileName
    }
    if (-not (Test-Path -LiteralPath $pkgPath)) { Fail "File not found: $pkgPath" "Файл не найден: $pkgPath" }
    if (-not $info) { $info = Get-PkgInfo $pkgPath }
    if ($info.Count -gt 0 -and $info['CATEGORY'] -ne 'gp') { Fail 'This is not a game update PKG (it is the base game). Use option 1 for the base game.' 'Это не PKG обновления, а базовая игра. Для базовой игры - пункт 1.' }
    $base = Join-Path $Root 'game\eboot.bin'
    if (-not (Test-Path -LiteralPath $base)) { Fail 'Install the base game 1.00 first (option 1 or 2), then the update.' 'Сначала установите базовую игру 1.00 (пункт 1 или 2), потом обновление.' }
    $baseSfo = Get-SfoValues (Join-Path $Root 'game\sce_sys\param.sfo')
    if ($info['TITLE_ID'] -and $baseSfo['TITLE_ID'] -and $info['TITLE_ID'] -ne $baseSfo['TITLE_ID']) {
        Fail ("The update is for {0}, your game is {1}. Region must match (EU CUSA37934 / US CUSA37933)." -f $info['TITLE_ID'], $baseSfo['TITLE_ID']) ("Обновление для {0}, а игра {1}. Регион должен совпадать (EU CUSA37934 / US CUSA37933)." -f $info['TITLE_ID'], $baseSfo['TITLE_ID'])
    }
    if ($info['APP_VER']) {
        Say ("Update / Обновление: {0} [{1}] version {2}" -f $info['TITLE'], $info['TITLE_ID'], $info['APP_VER'])
        if ($info['APP_VER'] -ne '01.60') { Say 'WARNING: tested with version 01.60 only.' 'Yellow' 'ВНИМАНИЕ: проверено только с версией 01.60.' }
    }
    $sizeGb = [math]::Round((Get-Item -LiteralPath $pkgPath).Length / 1GB, 1)
    $drive = (Get-Item -LiteralPath $Root).PSDrive
    if ($drive -and $drive.Free -and ($drive.Free / 1GB) -lt ($sizeGb + 3)) { Fail ("Not enough disk space on {0}: {1:N0} GB free, about {2:N0} GB needed." -f $drive.Name, ($drive.Free / 1GB), ($sizeGb + 3)) ("Мало места на диске {0}: свободно {1:N0} ГБ, нужно около {2:N0} ГБ." -f $drive.Name, ($drive.Free / 1GB), ($sizeGb + 3)) }
    if (Test-Path -LiteralPath $UpdateDir) {
        Say 'Deleting the previously installed update...' 'Gray' 'Удаляю ранее установленное обновление...'
        if (-not (Remove-GameFolder $UpdateDir)) { Fail ('Could not delete ' + $UpdateDir + ' - close programs that use it and try again.') ('Не удалось удалить ' + $UpdateDir + ' - закройте программы, которые его используют, и попробуйте снова.') }
    }
    Say ("Extracting the update {0} ({1} GB)..." -f (Split-Path -Leaf $pkgPath), $sizeGb) 'Gray' 'Распаковка обновления...'
    $pkgArgs = @('--extract-pkg', ('"' + $pkgPath + '"'), '--extract-to', 'game')
    $p = Invoke-Extract $exe $pkgArgs ((Get-Item -LiteralPath $pkgPath).Length) $UpdateDir $UpdateMarker
    if (-not (Test-Path -LiteralPath (Join-Path $UpdateDir 'eboot.bin'))) {
        [void](Remove-GameFolder $UpdateDir); Remove-Item -LiteralPath $UpdateMarker -Force -ErrorAction SilentlyContinue; Notify
        $why = Get-ExtractError
        Fail ("The update was not extracted (exit code {0}): {1}`nMake sure this is the NHL 24 update PKG. Details: user\log\extract.log" -f $p.ExitCode, $why) ("Обновление не распаковалось (код {0}): {1}`nПроверьте, что это PKG обновления NHL 24. Подробности: user\log\extract.log" -f $p.ExitCode, $why)
    }
    Remove-Item -LiteralPath $UpdateMarker -Force -ErrorAction SilentlyContinue
    Update-GamePaths
    Say 'Update installed. To go back to 1.00 later: run Install.bat and choose 4.' 'Green' 'Обновление установлено. Чтобы вернуться на 1.00: запустите Install.bat и выберите 4.'
    Notify
}

function Select-GameFolder {
    Write-Host ''
    Write-Host 'Which folder to pick:' -ForegroundColor White
    Write-Host '  - the game from another NHL24PC build: just pick that build folder (NHL24PC), its game is found automatically;' -ForegroundColor Gray
    Write-Host '  - the game extracted by another tool: the folder named CUSA37934 / CUSA37933 (or the folder above it).' -ForegroundColor Gray
    Write-Host '  The right folder contains eboot.bin and the sce_sys folder. A folder above it is fine too - it is searched inside.' -ForegroundColor Gray
    Write-Host 'Какую папку выбрать:' -ForegroundColor White
    Write-Host '  - игра из другой сборки NHL24PC: укажите саму папку сборки (NHL24PC), игра в ней найдётся сама;' -ForegroundColor Gray
    Write-Host '  - игра распакована другой программой: папка с названием CUSA37934 / CUSA37933 (или папка выше неё).' -ForegroundColor Gray
    Write-Host '  В нужной папке лежат eboot.bin и папка sce_sys. Можно указать и папку выше - поиск идёт внутри.' -ForegroundColor Gray
    $dlg = New-Object System.Windows.Forms.FolderBrowserDialog
    $dlg.Description = 'NHL 24: folder with eboot.bin, or the NHL24PC / CUSA37934 folder above it  |  папка с eboot.bin или папка NHL24PC / CUSA37934 над ней'
    $dlg.ShowNewFolderButton = $false
    if ($dlg.ShowDialog() -ne 'OK') { Fail 'No folder selected.' 'Папка не выбрана.' }
    return $dlg.SelectedPath
}

if (Test-Path -LiteralPath $UpdateMarker) {
    Say 'A previous update extraction was interrupted - deleting its partial files...' 'Yellow' 'Прошлая распаковка обновления прервалась - удаляю недораспакованные файлы...'
    if (Remove-GameFolder $UpdateDir) { Remove-Item -LiteralPath $UpdateMarker -Force; Update-GamePaths; Say 'Cleaned up.' 'Green' 'Очищено.' }
    else { Fail ('Could not delete the partial update folder ' + $UpdateDir + ' - delete it by hand.') ('Не удалось удалить ' + $UpdateDir + ' - удалите вручную.') }
}
if (Test-Path -LiteralPath $ExtractMarker) {
    Say 'A previous extraction was interrupted - deleting its partial files...' 'Yellow' 'Прошлая распаковка прервалась - удаляю недораспакованные файлы...'
    if (Remove-GameFolder) { Remove-Item -LiteralPath $ExtractMarker -Force; Say 'Cleaned up.' 'Green' 'Очищено.' }
    else { Fail ('Could not delete the partial game folder ' + (Join-Path $Root 'game') + ' - delete it by hand.') ('Не удалось удалить ' + (Join-Path $Root 'game') + ' - удалите вручную.') }
}

if ($Pkg -ne '' -and (Test-Path -LiteralPath $Pkg -PathType Container)) {
    Use-ExistingFolder $Pkg                       # a game folder was dragged onto Install.bat
} elseif ($Pkg -ne '') {
    Install-FromPkg $Pkg                          # a PKG was dragged onto Install.bat
} else {
    $hasUpdate = Test-Path -LiteralPath (Join-Path $UpdateDir 'eboot.bin')
    if (Test-Path -LiteralPath (Join-Path $Root 'game\eboot.bin')) {
        $cur = Get-SfoValues $GameSfo
        Say ('The game is already set up / Игра уже установлена: ' + (Get-Item -LiteralPath (Join-Path $Root 'game')).FullName + $(if ($cur['APP_VER']) { '  (version ' + $cur['APP_VER'] + ')' } else { '' }))
        Write-Host '  Enter = keep it                              / оставить как есть'
        Write-Host '  1 = extract again from a PKG                 / распаковать заново из PKG'
        Write-Host '  2 = use another already extracted folder     / взять другую распакованную папку'
        Write-Host ('  3 = install the game update 1.60 from a PKG / установить обновление 1.60 из PKG' + $(if ($hasUpdate) { ' (replaces / заменит)' } else { '' }))
        if ($hasUpdate) { Write-Host '  4 = remove the update (back to 1.00)         / удалить обновление (вернуться на 1.00)' }
        $a = Read-Host 'Choice / Выбор'
    } else {
        Write-Host '  1 = extract the game from a PKG          / распаковать игру из PKG'
        Write-Host '  2 = I already have the game extracted    / игра уже распакована (выбрать папку с eboot.bin)'
        $a = Read-Host 'Choice / Выбор (1 / 2)'
        if ($a -ne '2') { $a = '1' }
    }
    if ($a -eq '1') { Install-FromPkg '' }
    elseif ($a -eq '2') { Use-ExistingFolder (Select-GameFolder) }
    elseif ($a -eq '3') { Install-Update '' }
    elseif ($a -eq '4' -and $hasUpdate) {
        if (Remove-GameFolder $UpdateDir) { Update-GamePaths; Say 'Update removed, the game is version 1.00 again.' 'Green' 'Обновление удалено, игра снова версии 1.00.' }
        else { Fail ('Could not delete ' + $UpdateDir + ' - close the game and try again.') ('Не удалось удалить ' + $UpdateDir + ' - закройте игру и попробуйте снова.') }
    }
    # no offer when the update is already there, also when the picked game already is 1.60 (update merged in)
    $baseVer = (Get-SfoValues (Join-Path $Root 'game\sce_sys\param.sfo'))['APP_VER']
    if ($a -in '1', '2' -and $baseVer -eq '01.60') { Say 'The game is already version 1.60, no update needed.' 'Green' 'Игра уже версии 1.60, обновление не нужно.' }
    if ($a -in '1', '2' -and $baseVer -ne '01.60' -and -not (Test-Path -LiteralPath (Join-Path $UpdateDir 'eboot.bin'))) {
        Write-Host ''
        Write-Host 'Install the game update 1.60 too? (hybrid controls, EA fixes)' -ForegroundColor White
        Write-Host '  You need the UPDATE PKG version 1.60 for the same region as your game. No PKG - press Enter.' -ForegroundColor Gray
        Write-Host 'Установить и обновление 1.60? (гибридное управление, исправления EA)' -ForegroundColor White
        Write-Host '  Нужен PKG ОБНОВЛЕНИЯ версии 1.60 того же региона, что и игра. Нет PKG - нажмите Enter.' -ForegroundColor Gray
        $u = Read-Host 'y = yes / да, Enter = no / нет'
        if ($u -match '^[yYдД]') { Install-Update '' }
    }
}
Update-GamePaths
if (-not (Test-Path -LiteralPath $Eboot)) { Fail 'No game\eboot.bin.' 'Нет game\eboot.bin.' }

$sfo = Get-SfoValues $GameSfo
if ($sfo.Count -gt 0) {
    Say ("Game / Игра: {0}  [{1}]  version {2}" -f $sfo['TITLE'], $sfo['TITLE_ID'], $sfo['APP_VER'])
    if ($KnownTitles -notcontains $sfo['TITLE_ID']) { Say ('WARNING: tested on CUSA37934 (Europe) and made for CUSA37933 (USA). Other versions may not work.') 'Yellow' 'ВНИМАНИЕ: проверено на CUSA37934 (Европа) и CUSA37933 (США). Другие версии могут не работать.' }
    if ($sfo['APP_VER'] -and $sfo['APP_VER'] -notin '01.00', '01.60') { Say 'WARNING: tested with versions 01.00 and 01.60 only.' 'Yellow' 'ВНИМАНИЕ: проверено только на версиях 01.00 и 01.60.' }
}

# 3. Patches
Step 'Patching the game' 'Патчи игры'
$orig = $Eboot + '.orig'
if (-not (Test-Path -LiteralPath $orig)) { Copy-Item -LiteralPath $Eboot $orig; Say ('Backup of eboot.bin / Резервная копия: ' + (Split-Path -Leaf $GameDir) + '\eboot.bin.orig') }
Say 'Reading eboot.bin... / Читаю eboot.bin...'
$data = Read-Eboot
try {
    if ((Invoke-FreezeFix $data) -eq 'patched') { Say 'Freeze before the first puck drop: fixed.' 'Green' 'Зависание перед первым вбрасыванием: исправлено.' } else { Say 'Freeze before the first puck drop: already fixed.' 'Green' 'Зависание перед первым вбрасыванием: уже исправлено.' }
} catch { Say ('Freeze fix NOT applied: ' + $_.Exception.Message) 'Yellow' 'Фикс зависания НЕ применён.' }

try { [void](Disable-Drs); Say 'Dynamic resolution: off (no black bars in cutscenes, no stutter).' 'Green' 'Динамическое разрешение: выключено (без чёрных полос в заставках и рывков).' }
catch { Say ('Dynamic resolution NOT switched off: ' + $_.Exception.Message) 'Yellow' 'Динамическое разрешение НЕ выключено.' }

$res = Get-BestResolution
try { Set-RenderRes $res; Say ("Render resolution: {0}p (matches your monitor, change it in the launcher)." -f $res) 'Green' ("Разрешение: {0}p (под ваш монитор, меняется в лаунчере)." -f $res) }
catch { Say ('Resolution NOT changed: ' + $_.Exception.Message) 'Yellow' 'Разрешение НЕ изменено.' }

$xml = Join-Path $Root 'user\patches\nhl24.xml'
if (Test-Path -LiteralPath $xml) { Move-Item -LiteralPath $xml ($xml + '.off') -Force; Say 'Old patch file user\patches\nhl24.xml disabled.' 'Green' 'Старый файл патчей отключён.' }

# 4. Emulator config
Step 'Emulator settings' 'Настройки эмулятора'
if (-not (Test-Path -LiteralPath $Config)) {
    $tpl = Join-Path $PSScriptRoot 'config_default.json'
    if (-not (Test-Path -LiteralPath $tpl)) { Fail 'Neither user\config.json nor the template tools\config_default.json exists.' 'Нет ни user\config.json, ни шаблона tools\config_default.json.' }
    New-Item -ItemType Directory -Path (Split-Path -Parent $Config) -Force | Out-Null
    Copy-Item -LiteralPath $tpl $Config
}
$hdr = Get-WindowsHdr
$vram = Get-VramGB
# PS4 Pro mode needs more video memory; with less than 12 GB the game may not start at all.
$pro = ($vram -eq 0 -or $vram -ge 12)
if ($vram -gt 0) { Say ("Video memory: {0} GB -> PS4 Pro mode {1}." -f $vram, $(if ($pro) { 'on' } else { 'off (needs 12 GB)' })) 'Gray' ("Видеопамять: {0} ГБ -> режим PS4 Pro {1}." -f $vram, $(if ($pro) { 'вкл' } else { 'выкл (нужно 12 ГБ)' })) }
# FPS cap from the CPU: the emulator is CPU-bound, and a cap the CPU cannot hold gives uneven frames.
$cores = 0
try { $cores = [int](@(Get-CimInstance Win32_Processor -ErrorAction Stop) | Measure-Object -Property NumberOfCores -Sum).Sum } catch { }
$fpsCap = if ($cores -eq 0) { 90 } elseif ($cores -ge 8) { 120 } elseif ($cores -ge 6) { 90 } else { 60 }
Say ("CPU cores: {0} -> FPS cap {1} (can be changed in the launcher)." -f $(if ($cores) { $cores } else { '?' }), $fpsCap) 'Gray' ("Ядер процессора: {0} -> лимит FPS {1} (меняется в лаунчере)." -f $(if ($cores) { $cores } else { '?' }), $fpsCap)
Set-ConfigValues @{
    readbacks_mode = 1; present_mode = 'Immediate'; vblank_frequency = $fpsCap; neo_mode = $pro
    extra_dmem_in_mbytes = 3500; full_screen = $true; hdr_allowed = $false; show_splash = $true
}
Say 'OK' 'Green'

$s = Get-DefaultSettings
$s.resolution = $res
$s.ps4pro = $pro
$s.fps = $fpsCap
if ($vram -gt 0 -and $vram -le 8) { $s.sharpness = 'off' }     # weak GPU: keep the game's own texture LOD
Save-LauncherSettings $s

# 5. Desktop shortcut
Step 'Desktop shortcut' 'Ярлык на рабочем столе'
try {
    $wsh = New-Object -ComObject WScript.Shell
    $lnk = $wsh.CreateShortcut((Join-Path ([Environment]::GetFolderPath('Desktop')) 'NHL 24.lnk'))
    $lnk.TargetPath = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
    $lnk.Arguments = '-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "' + (Join-Path $PSScriptRoot 'launcher.ps1') + '"'
    $lnk.WorkingDirectory = $Root
    $lnk.IconLocation = $exe + ',0'
    $lnk.Description = 'NHL 24 PC'
    $lnk.Save()
    Say 'Created the "NHL 24" shortcut on the desktop.' 'Green' 'Создан ярлык "NHL 24" на рабочем столе.'
} catch { Say ('Shortcut not created: ' + $_.Exception.Message + ' - start the game with "Play NHL 24.bat".') 'Yellow' 'Ярлык не создан - запускайте игру через "Play NHL 24.bat".' }

# 6. GPU timeout: Windows resets the GPU when one frame takes longer than 2 s (TDR). Heavy scenes
# and shader compilation can take that long, the game then crashes with "device lost".
Step 'GPU timeout' 'Таймаут видеокарты'
$tdr = 0
try { $tdr = [int](Get-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Control\GraphicsDrivers' -ErrorAction Stop).TdrDelay } catch { }
if ($tdr -ge 10) {
    Say ("Already raised ({0} s)." -f $tdr) 'Green' ("Уже увеличен ({0} с)." -f $tdr)
} else {
    Say 'Windows resets the video card if one frame takes longer than 2 s - a common cause of crashes ("device lost").' 'Gray' 'Windows сбрасывает видеокарту, если кадр считается дольше 2 с - частая причина вылетов («device lost»).'
    Say 'Recommended: raise the limit to 10 s (needs administrator rights, then reboot the PC).' 'White' 'Рекомендуется поднять лимит до 10 с (нужны права администратора, потом перезагрузить ПК).'
    $t = Read-Host 'Enter = yes / да, n = no / нет'
    if ($t -notmatch '^[nNнН]') {
        $k = 'HKLM\SYSTEM\CurrentControlSet\Control\GraphicsDrivers'
        try {
            $p = Start-Process cmd.exe -ArgumentList ('/c reg add "' + $k + '" /v TdrDelay /t REG_DWORD /d 10 /f & reg add "' + $k + '" /v TdrDdiDelay /t REG_DWORD /d 20 /f') -Verb RunAs -WindowStyle Hidden -Wait -PassThru
            if ($p.ExitCode -eq 0) { Say 'Done. Reboot the PC before playing.' 'Green' 'Готово. Перезагрузите ПК перед игрой.' }
            else { Say 'Not changed.' 'Yellow' 'Не изменено.' }
        } catch { Say 'Not changed (administrator rights declined). You can run extras\gpu_timeout_10s.reg later.' 'Yellow' 'Не изменено (нет прав администратора). Можно позже запустить extras\gpu_timeout_10s.reg.' }
    }
}

Write-Host ''
Notify
Write-Host 'DONE. Start the game with the "NHL 24" shortcut or "Play NHL 24.bat".' -ForegroundColor Green
Write-Host 'ГОТОВО. Запускайте игру ярлыком "NHL 24" или через "Play NHL 24.bat".' -ForegroundColor Green
Write-Host 'First start: 5-15 min of black screen while shaders compile (status box at the bottom). Only once.' -ForegroundColor Yellow
Write-Host 'Первый запуск: 5-15 минут чёрного экрана, пока компилируются шейдеры (окошко внизу). Только один раз.' -ForegroundColor Yellow
Write-Host ''
Read-Host 'Press Enter to close / Нажмите Enter, чтобы закрыть'
