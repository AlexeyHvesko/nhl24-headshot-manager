# NHL 24 PC - Custom Headshot Mod (Matt Murray, #32 Texas Stars).
# Replaces player portrait p25291 (512x352 BC3, Kraken) directly in base Data cas_01.cas.
# Does not touch roster database (Chunk 185), works seamlessly with base game 1.60 and Russia/Belarus mod.
# Usage: headshot_mod.ps1 [install|remove|status] [-NoPause]
param([string]$Action = '', [switch]$NoPause)
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot\common.ps1"

function Say([string]$t, [string]$c = 'Gray', [string]$ru = '') {
    Write-Host $t -ForegroundColor $c
    if ($ru) { Write-Host ('  ' + $ru) -ForegroundColor $c }
}
function Done([int]$code = 0) {
    if (-not $NoPause) { Write-Host ''; Read-Host 'Press Enter to close / Нажмите Enter, чтобы закрыть' | Out-Null }
    exit $code
}
function Fail([string]$t, [string]$ru = '') {
    Write-Host ''; Write-Host ('ERROR: ' + $t) -ForegroundColor Red
    if ($ru) { Write-Host ('ОШИБКА: ' + $ru) -ForegroundColor Red }
    Done 1
}
function Get-Sha1([byte[]]$b, [int]$off = 0, [int]$len = -1) {
    if ($len -lt 0) { $len = $b.Length - $off }
    $h = [Security.Cryptography.SHA1]::Create()
    try { return ([BitConverter]::ToString($h.ComputeHash($b, $off, $len)) -replace '-', '').ToLower() } finally { $h.Dispose() }
}
function Read-Range([string]$path, [long]$off, [int]$len) {
    $fs = [IO.File]::Open($path, 'Open', 'Read', 'ReadWrite')
    try {
        $buf = New-Object byte[] $len
        [void]$fs.Seek($off, 'Begin')
        $got = 0
        while ($got -lt $len) { $n = $fs.Read($buf, $got, $len - $got); if ($n -le 0) { throw 'unexpected end of file' }; $got += $n }
        return ,$buf
    } finally { $fs.Close() }
}
function Write-Range([string]$path, [long]$off, [byte[]]$buf) {
    $fs = [IO.File]::Open($path, 'Open', 'ReadWrite', 'Read')
    try {
        [void]$fs.Seek($off, 'Begin')
        $fs.Write($buf, 0, $buf.Length)
        $fs.Flush()
    } finally { $fs.Close() }
}

$CasPkg02 = Join-Path $Root 'game\Data\Gen4b\superbundlelayout\nhl_installpackage_02\cas_01.cas'
$ModDir = Join-Path $PSScriptRoot 'mods'
$NewTexPath = Join-Path $ModDir 'headshot_p25291_texture.bin'

$BackupDir = Join-Path $Root 'user\mods_backup\headshot'
$BakTexPath = Join-Path $BackupDir 'p25291_orig_block.bin'

$TEX_OFFSET    = 811101565
$TEX_SIZE      = 29599
$TEX_SHA1_ORIG = '18a76a79d6dbe03d52a44d4b86061fbb6ab56313'
$TEX_SHA1_NEW  = '00bc666223cb963b20342aa71ef1aa871a827607'

Write-Host ''
Write-Host '== NHL 24 PC: Custom Headshot Mod (Matt Murray, #32 Texas Stars) ==' -ForegroundColor Cyan
Write-Host '== Мод пользовательского портрета: Мэтт Мюррей (#32 Texas Stars)  ==' -ForegroundColor Cyan
Write-Host ''

if (-not (Test-Path -LiteralPath $CasPkg02)) {
    Fail "Required game file not found: $CasPkg02" "Не найден файл игры: $CasPkg02"
}
if (-not (Test-Path -LiteralPath $NewTexPath)) {
    Fail "Mod texture file not found: $NewTexPath" "Не найден файл текстуры мода: $NewTexPath"
}

$curTexBytes = Read-Range $CasPkg02 $TEX_OFFSET $TEX_SIZE
$curTexSha1  = Get-Sha1 $curTexBytes

$isInstalled = ($curTexSha1 -eq $TEX_SHA1_NEW)
$isOriginal  = ($curTexSha1 -eq $TEX_SHA1_ORIG)

if (-not $Action) {
    Say ('Current state: ' + $(if ($isInstalled) { 'INSTALLED' } elseif ($isOriginal) { 'NOT INSTALLED (clean)' } else { 'CUSTOM/MODIFIED' })) 'Yellow' `
        ('Текущее состояние: ' + $(if ($isInstalled) { 'УСТАНОВЛЕН' } elseif ($isOriginal) { 'НЕ УСТАНОВЛЕН (чистая игра)' } else { 'ИЗМЕНЕНО ВРУЧНУЮ' }))
    Write-Host ''
    Write-Host '  [1] Install / Reinstall Custom Headshot Mod'
    Write-Host '  [2] Remove Mod (Restore Original Matt Murray Portrait)'
    Write-Host '  [3] Check Status & Exit'
    Write-Host ''
    $choice = (Read-Host 'Select [1-3]').Trim()
    switch ($choice) {
        '1' { $Action = 'install' }
        '2' { $Action = 'remove' }
        '3' { $Action = 'status' }
        default { Done 0 }
    }
}

if ($Action -eq 'status') {
    Say "Portrait p25291 SHA-1: $curTexSha1" 'Gray'
    if ($isInstalled) {
        Say 'Status: INSTALLED' 'Green' 'Статус: УСТАНОВЛЕН'
    } elseif ($isOriginal) {
        Say 'Status: NOT INSTALLED' 'Gray' 'Статус: НЕ УСТАНОВЛЕН'
    } else {
        Say 'Status: UNKNOWN / MODIFIED' 'Yellow' 'Статус: НЕИЗВЕСТНОЕ СОСТОЯНИЕ'
    }
    Done 0
}

if ($Action -eq 'install') {
    if ($isInstalled) {
        Say 'Custom Headshot Mod is already installed and verified.' 'Green' 'Мод портрета уже установлен и проверен.'
        Done 0
    }
    if (-not (Test-Path -LiteralPath $BackupDir)) { New-Item -ItemType Directory -Path $BackupDir -Force | Out-Null }
    if ($isOriginal -and -not (Test-Path -LiteralPath $BakTexPath)) {
        [IO.File]::WriteAllBytes($BakTexPath, $curTexBytes)
        Say "Saved original backup to $BakTexPath" 'Gray'
    } elseif (-not $isOriginal -and -not (Test-Path -LiteralPath $BakTexPath)) {
        Fail 'Original portrait bytes do not match expected SHA-1 and no backup exists.' `
             'Байты оригинального портрета не совпадают с ожидаемым SHA-1, а бэкап отсутствует.'
    }

    $newTexBytes = [IO.File]::ReadAllBytes($NewTexPath)
    if ($newTexBytes.Length -ne $TEX_SIZE -or (Get-Sha1 $newTexBytes) -ne $TEX_SHA1_NEW) {
        Fail 'Mod texture binary failed integrity check.' 'Бинарник текстуры мода не прошёл проверку целостности.'
    }

    Write-Range $CasPkg02 $TEX_OFFSET $newTexBytes
    $verifySha1 = Get-Sha1 (Read-Range $CasPkg02 $TEX_OFFSET $TEX_SIZE)
    if ($verifySha1 -ne $TEX_SHA1_NEW) {
        Fail "Write verification failed (got $verifySha1)" "Ошибка проверки записи (получен $verifySha1)"
    }
    Say 'Custom Headshot Mod successfully installed!' 'Green' 'Мод пользовательского портрета успешно установлен!'
    Done 0
}

if ($Action -eq 'remove') {
    if ($isOriginal) {
        Say 'Original Matt Murray portrait is already active.' 'Green' 'Оригинальный портрет Мэтта Мюррея уже активен.'
        Done 0
    }
    if (-not (Test-Path -LiteralPath $BakTexPath)) {
        Fail "Backup file not found: $BakTexPath" "Не найден файл бэкапа: $BakTexPath"
    }
    $bakBytes = [IO.File]::ReadAllBytes($BakTexPath)
    if ($bakBytes.Length -ne $TEX_SIZE -or (Get-Sha1 $bakBytes) -ne $TEX_SHA1_ORIG) {
        Fail 'Backup file failed SHA-1 verification.' 'Файл бэкапа не прошёл проверку SHA-1.'
    }
    Write-Range $CasPkg02 $TEX_OFFSET $bakBytes
    $verifySha1 = Get-Sha1 (Read-Range $CasPkg02 $TEX_OFFSET $TEX_SIZE)
    if ($verifySha1 -ne $TEX_SHA1_ORIG) {
        Fail "Restore verification failed (got $verifySha1)" "Ошибка проверки восстановления (получен $verifySha1)"
    }
    Say 'Original Matt Murray portrait restored!' 'Green' 'Оригинальный портрет Мэтта Мюррея восстановлен!'
    Done 0
}

Fail "Unknown action: $Action" "Неизвестное действие: $Action"
