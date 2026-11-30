# NHL 24 PC - game data mods (Russia / Belarus national teams).
# A mod is tools\mods\<name>.json + <name>.dat. It never ships whole game files: the new
# superbundlelayout\nhl_installpackage_00\cas_02.cas is assembled from the player's own cas_01.cas
# (unchanged compressed blocks are copied) plus the few changed blocks from the .dat, then two
# 12-byte chunk entries in Patch\Gen4b\globals.toc are pointed at it. Removing the mod writes the
# original 12 bytes back and deletes cas_02.cas. Everything is checked by SHA-1 before writing.
# Usage: mods.ps1 [install|remove|status] [-NoPause]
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
function ConvertFrom-HexStr([string]$h) {
    $r = New-Object byte[] ($h.Length / 2)
    for ($i = 0; $i -lt $r.Length; $i++) { $r[$i] = [Convert]::ToByte($h.Substring(2 * $i, 2), 16) }
    return ,$r
}
function Test-Same([byte[]]$a, [int]$off, [byte[]]$b) {
    if ($off + $b.Length -gt $a.Length) { return $false }
    for ($i = 0; $i -lt $b.Length; $i++) { if ($a[$off + $i] -ne $b[$i]) { return $false } }
    return $true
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

$PatchDir = Join-Path $UpdateDir 'Patch\Gen4b'
$Toc = Join-Path $PatchDir 'globals.toc'
$ModDir = Join-Path $PSScriptRoot 'mods'
$BackupDir = Join-Path $Root 'user\mods_backup'

Write-Host ''
Write-Host '== NHL 24 PC: Russia & Belarus national teams mod / мод сборных России и Беларуси ==' -ForegroundColor Cyan
Write-Host ''

if (-not (Test-Path -LiteralPath $Toc)) {
    Fail 'The 1.60 update is not installed (game-UPDATE\Patch\Gen4b\globals.toc not found). Install it with Install.bat, option 3.' 'Не установлено обновление 1.60 (нет game-UPDATE\Patch\Gen4b\globals.toc). Поставьте его через Install.bat, пункт 3.'
}
$tocBytes = [IO.File]::ReadAllBytes($Toc)

# find the mod made for this game version: every chunk entry is either original or already patched.
# Patched entries look the same for every version, so an installed mod is told apart by checking
# its source data in the player's cas_01.cas.
function Test-ModSource($m) {
    $src = Join-Path $PatchDir ($m.cas_src -replace '/', '\')
    if (-not (Test-Path -LiteralPath $src)) { return $false }
    foreach ($c in $m.chunks) {
        try { $b = Read-Range $src ([long]$c.src_offset) ([int]$c.src_size) } catch { return $false }
        if ((Get-Sha1 $b) -ne $c.src_sha1) { return $false }
    }
    return $true
}
function Find-Mod([byte[]]$toc, [bool]$legacy) {
    foreach ($f in @(Get-ChildItem -LiteralPath $ModDir -Filter '*.json' -ErrorAction SilentlyContinue)) {
        try { $m = Get-Content -LiteralPath $f.FullName -Raw -Encoding UTF8 | ConvertFrom-Json } catch { continue }
        if ($m.format -ne 1 -or $toc.Length -ne [int]$m.toc_size) { continue }
        if ([bool]$m.legacy -ne $legacy) { continue }
        $orig = 0; $new = 0
        foreach ($c in $m.chunks) {
            if (Test-Same $toc ([int]$c.toc_entry_offset) (ConvertFrom-HexStr $c.toc_orig)) { $orig++ }
            elseif (Test-Same $toc ([int]$c.toc_entry_offset) (ConvertFrom-HexStr $c.toc_new)) { $new++ }
        }
        $st = $(if ($orig -eq $m.chunks.Count) { 'off' } elseif ($new -eq $m.chunks.Count) { 'on' } else { '' })
        if (-not $st -or ($legacy -and $st -ne 'on')) { continue }
        if ($st -eq 'on' -and -not (Test-ModSource $m)) { continue }
        $m | Add-Member -NotePropertyName file -NotePropertyValue $f.FullName
        $m | Add-Member -NotePropertyName state -NotePropertyValue $st
        return $m
    }
    return $null
}
$oldMod = $null
$mod = Find-Mod $tocBytes $false
if (-not $mod) {
    # an older version of the mod is installed: take its entries back in memory, then look again
    $oldMod = Find-Mod $tocBytes $true
    if ($oldMod) {
        foreach ($c in $oldMod.chunks) { [Array]::Copy((ConvertFrom-HexStr $c.toc_orig), 0, $tocBytes, [int]$c.toc_entry_offset, 12) }
        $mod = Find-Mod $tocBytes $false
    }
}
$state = $(if ($mod) { $mod.state } else { '' })
if (-not $mod) {
    $bk = Join-Path $BackupDir 'globals.toc.orig'
    Fail ('This game version is not supported yet (made for version 1.60: Europe CUSA37934 and USA CUSA37933). If you installed another mod over globals.toc, restore the original file first' + $(if (Test-Path -LiteralPath $bk) { ': ' + $bk } else { '.' })) ('Эта версия игры пока не поддерживается (мод сделан для версии 1.60: Европа CUSA37934 и США CUSA37933). Если поверх globals.toc ставили другой мод - сначала верните оригинальный файл' + $(if (Test-Path -LiteralPath $bk) { ': ' + $bk } else { '.' }))
}
$CasSrc = Join-Path $PatchDir ($mod.cas_src -replace '/', '\')
$CasDst = Join-Path $PatchDir ($mod.cas_dst -replace '/', '\')
$DatPath = $(if ($mod.dat) { Join-Path $ModDir $mod.dat } else { [IO.Path]::ChangeExtension($mod.file, '.dat') })

if ($Action -eq 'status') { Write-Host $(if ($oldMod) { 'old' } else { $state }); exit 0 }
if ($oldMod) { Say 'Status: an OLDER version of the mod is installed - install (1) updates it, remove (2) takes it off.' 'Yellow' 'Состояние: установлена СТАРАЯ версия мода - 1 обновит её, 2 удалит.' }
elseif ($state -eq 'on') { Say 'Status: the mod is INSTALLED.' 'Green' 'Состояние: мод УСТАНОВЛЕН.' } else { Say 'Status: the mod is not installed.' 'Gray' 'Состояние: мод не установлен.' }
if (-not $Action) {
    Write-Host ''
    Write-Host '  1 = install / установить (Poland -> Russia, Great Britain -> Belarus)'
    Write-Host '  2 = remove  / удалить (вернуть оригинал)'
    $a = Read-Host 'Choice / Выбор (1 / 2, Enter = exit / выход)'
    if ($a -eq '1') { $Action = 'install' } elseif ($a -eq '2') { $Action = 'remove' } else { exit 0 }
}
if (Test-GameRunning) { Fail 'Close the game first.' 'Сначала закройте игру.' }

if ($Action -eq 'remove') {
    if ($state -eq 'off') {
        if ($oldMod) { [IO.File]::WriteAllBytes($Toc, $tocBytes) }   # entries of the old version already taken back
        if (Test-Path -LiteralPath $CasDst) { Remove-Item -LiteralPath $CasDst -Force }
        if ($oldMod) { Say 'Done: the mod is removed, Poland and Great Britain are back.' 'Green' 'Готово: мод удалён, Польша и Великобритания вернулись.'; Done }
        Say 'Nothing to remove, the game files are original.' 'Green' 'Удалять нечего, файлы игры оригинальные.'; Done
    }
    foreach ($c in $mod.chunks) { [Array]::Copy((ConvertFrom-HexStr $c.toc_orig), 0, $tocBytes, [int]$c.toc_entry_offset, 12) }
    [IO.File]::WriteAllBytes($Toc, $tocBytes)
    if (Test-Path -LiteralPath $CasDst) { Remove-Item -LiteralPath $CasDst -Force }
    Say 'Done: the mod is removed, Poland and Great Britain are back.' 'Green' 'Готово: мод удалён, Польша и Великобритания вернулись.'
    Done
}
if ($Action -ne 'install') { Fail ('Unknown action: ' + $Action) }

# ---- install ----
if (-not (Test-Path -LiteralPath $CasSrc)) { Fail ('Not found: ' + $CasSrc) ('Не найден файл: ' + $CasSrc) }
if (-not (Test-Path -LiteralPath $DatPath)) { Fail ('Not found: ' + $DatPath) ('Не найден файл: ' + $DatPath) }
if ($state -eq 'off' -and (Test-Path -LiteralPath $CasDst)) {
    # cas_02 is not part of the game; refuse only if some other chunk in globals.toc points at it
    $b = 0x22C
    $cnt = [int](([uint32]$tocBytes[$b + 20] -shl 24) -bor ([uint32]$tocBytes[$b + 21] -shl 16) -bor ([uint32]$tocBytes[$b + 22] -shl 8) -bor $tocBytes[$b + 23])
    $eo = [int](([uint32]$tocBytes[$b + 24] -shl 24) -bor ([uint32]$tocBytes[$b + 25] -shl 16) -bor ([uint32]$tocBytes[$b + 26] -shl 8) -bor $tocBytes[$b + 27])
    for ($i = 0; $i -lt $cnt; $i++) {
        $p = $b + $eo + 12 * $i
        if ($p + 12 -le $tocBytes.Length -and $tocBytes[$p + 2] -eq 0 -and $tocBytes[$p + 3] -eq 2) {
            Fail 'cas_02.cas is used by something else in globals.toc - another mod? Remove it first.' 'cas_02.cas уже использует что-то другое в globals.toc - другой мод? Сначала удалите его.'
        }
    }
}

Say 'Checking your game files...' 'Gray' 'Проверяю файлы игры...'
$dat = [IO.File]::ReadAllBytes($DatPath)
if ((Get-Sha1 $dat) -ne $mod.dat_sha1) { Fail ('The mod file is damaged: ' + $DatPath + ' - download the build again.') ('Файл мода повреждён: ' + $DatPath + ' - скачайте сборку заново.') }
foreach ($c in $mod.chunks) {
    $src = Read-Range $CasSrc ([long]$c.src_offset) ([int]$c.src_size)
    if ((Get-Sha1 $src) -ne $c.src_sha1) {
        Fail 'cas_01.cas does not match the 1.60 update (other version or damaged file). Reinstall the update: Install.bat, option 3.' 'cas_01.cas не совпадает с обновлением 1.60 (другая версия или файл повреждён). Переустановите обновление: Install.bat, пункт 3.'
    }
}

Say 'Building cas_02.cas...' 'Gray' 'Собираю cas_02.cas...'
$tmp = $CasDst + '.tmp'
$in = [IO.File]::Open($CasSrc, 'Open', 'Read', 'ReadWrite')
$out = [IO.File]::Create($tmp)
try {
    $buf = New-Object byte[] 1048576
    foreach ($c in $mod.chunks) {
        if ($out.Position -ne [Convert]::ToInt64($c.toc_new.Substring(8, 8), 16)) { throw 'layout mismatch' }
        foreach ($op in $c.ops) {
            $off = [long]$op[1]; $len = [long]$op[2]
            if ($op[0] -eq 'd') { $out.Write($dat, [int]$off, [int]$len); continue }
            [void]$in.Seek($off, 'Begin')
            while ($len -gt 0) {
                $n = $in.Read($buf, 0, [int][Math]::Min($len, $buf.Length))
                if ($n -le 0) { throw 'unexpected end of cas_01.cas' }
                $out.Write($buf, 0, $n); $len -= $n
            }
        }
    }
} finally { $in.Close(); $out.Close() }
$built = [IO.File]::ReadAllBytes($tmp)
if ($built.Length -ne [long]$mod.dst_size -or (Get-Sha1 $built) -ne $mod.dst_sha1) {
    Remove-Item -LiteralPath $tmp -Force
    Fail 'Building cas_02.cas failed (check failed). Nothing was changed.' 'Не удалось собрать cas_02.cas (проверка не прошла). Ничего не изменено.'
}
Move-Item -LiteralPath $tmp -Destination $CasDst -Force

if ($state -eq 'off') {
    if (-not (Test-Path -LiteralPath $BackupDir)) { New-Item -ItemType Directory -Path $BackupDir | Out-Null }
    $bk = Join-Path $BackupDir 'globals.toc.orig'
    if (-not (Test-Path -LiteralPath $bk)) { [IO.File]::WriteAllBytes($bk, $tocBytes) }
    foreach ($c in $mod.chunks) { [Array]::Copy((ConvertFrom-HexStr $c.toc_new), 0, $tocBytes, [int]$c.toc_entry_offset, 12) }
    [IO.File]::WriteAllBytes($Toc, $tocBytes)
}
Say 'Done: Russia and Belarus are in International play and the IIHF World Championship.' 'Green' 'Готово: Россия и Беларусь есть в «Сборных» и на чемпионате мира IIHF.'

# saved rosters replace the game's own team database in Play Now
$rosters = @(Get-ChildItem -Path (Join-Path $Root 'user\home\*\savedata\CUSA3793*\RosterCustom*') -Directory -ErrorAction SilentlyContinue)
if ($rosters.Count -gt 0 -and -not $NoPause) {
    Write-Host ''
    Say ('You have saved rosters (' + $rosters.Count + '). The game uses them instead of the default rosters, so the new teams will not show. Move them aside? They go to user\mods_backup\saved_rosters and can be put back.') 'Yellow' ('У вас есть сохранённые ростеры (' + $rosters.Count + '). Игра берёт их вместо стандартных, и новых сборных видно не будет. Убрать их? Они переедут в user\mods_backup\saved_rosters, их можно вернуть.')
    $a = Read-Host 'y = yes / да, Enter = no / нет'
    if ($a -match '^(y|д)') {
        foreach ($r in $rosters) {
            $dst = Join-Path $BackupDir ('saved_rosters\' + $r.Parent.Parent.Parent.Name + '_' + $r.Parent.Name + '_' + $r.Name + '_' + (Get-Date -Format 'yyyyMMdd_HHmmss'))
            New-Item -ItemType Directory -Path (Split-Path -Parent $dst) -Force | Out-Null
            Move-Item -LiteralPath $r.FullName -Destination $dst
        }
        Say 'Saved rosters moved.' 'Green' 'Сохранённые ростеры убраны.'
    }
}
Done
