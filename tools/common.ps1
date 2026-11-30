# NHL 24 PC - shared helpers for setup.ps1 and launcher.ps1 (Windows PowerShell 5.1+).
# Dot-source it: . "$PSScriptRoot\common.ps1"
#
# Game patches are found by byte signatures, not fixed offsets, so they work on both
# CUSA37934 (Europe) and CUSA37933 (USA) base game v1.00. Every patch checks the original
# bytes before writing and refuses to touch anything it does not recognise.

$script:Root     = Split-Path -Parent $PSScriptRoot
# With a game update installed (game-UPDATE next to game, mounted over it by the emulator) the
# game runs the update's eboot.bin, so that is the one to patch.
$script:UpdateDir = Join-Path $Root 'game-UPDATE'
function Update-GamePaths {
    $script:GameDir = $(if (Test-Path -LiteralPath (Join-Path $UpdateDir 'eboot.bin')) { $UpdateDir } else { Join-Path $Root 'game' })
    $script:Eboot   = Join-Path $GameDir 'eboot.bin'
    $script:GameSfo = Join-Path $GameDir 'sce_sys\param.sfo'
}
Update-GamePaths
$script:Config   = Join-Path $Root 'user\config.json'
$script:Settings = Join-Path $Root 'user\launcher_settings.json'
$script:ExeName  = 'nhl24_new.exe'
$script:KnownTitles = @('CUSA37933', 'CUSA37934')

$script:ResModes = [ordered]@{
    '720'  = @(1280, 720)     # 4 GB video cards
    '1080' = @(1920, 1080)
    '1200' = @(1920, 1200)    # 16:10 (laptops)
    '1440' = @(2560, 1440)
    '1600' = @(2560, 1600)    # 16:10 (laptops)
    '2160' = @(3840, 2160)
}

# Render resolution: a Frostbite settings block "1.0f 1.0f 0 0 | W H | 0 0 | 3840 2160".
# The W H pair (any value) sits right after the 16-byte prefix.
$script:ResSig = '0000803f0000803f0000000000000000 ???????????????? 0000000000000000000f000070080000'
$script:ResSigSkip = 16

# Dynamic resolution off (GameRenderSettings.DynamicResolutionScaleEnable, field 0x16E):
# 1) constructor default 1 -> 0, 2-3) member-wise copies read 0, 4) render loop: regulator always "disabled".
# Pre = 8 bytes before the patch, Post = 8 bytes after it.
$script:DrsPatches = @(
    @{ Pre = '6601000000000000'; Orig = 'c6836e01000001'; New = 'c6836e01000000'; Post = 'c5f8138b70010000' },
    @{ Pre = 'c5fa1187c4000000'; Orig = '8a866e010000';   New = '31c090909090';   Post = '88876e0100008b46' },
    @{ Pre = '000088886d010000'; Orig = '0fb68b6e010000'; New = '31c90f1f440000'; Post = '88886e0100000fb6' },
    @{ Pre = '0080b86e01000000'; Orig = '0f85????????';   New = '660f1f440000';   Post = '31c048b905000000' }   # jne rel32 (1.00: +1e96, 1.60: +178b)
)

# Freeze before the first puck drop: cmp qword ptr [rdi+8],0 ; je -> jmp.
$script:FreezeOrig = '48837f08007448'
$script:FreezeNew  = '48837f0800eb48'

function Initialize-ByteSearch {
    if ('NhlByteSearch' -as [type]) { return }
    Add-Type -TypeDefinition @"
using System.Collections.Generic;
public static class NhlByteSearch {
    // mask[i] == false -> wildcard
    public static List<long> Find(byte[] d, byte[] p, bool[] mask) {
        var r = new List<long>();
        int first = 0; while (first < p.Length && !mask[first]) first++;
        for (int i = 0; i <= d.Length - p.Length; i++) {
            if (d[i + first] != p[first]) continue;
            int j = 0;
            while (j < p.Length && (!mask[j] || d[i + j] == p[j])) j++;
            if (j == p.Length) r.Add(i);
        }
        return r;
    }
}
"@
}

# Hex string with optional '??' wildcards and spaces -> @(bytes, mask)
function ConvertFrom-Sig([string]$hex) {
    $h = $hex -replace '\s', ''
    $n = $h.Length / 2
    $b = New-Object byte[] $n; $m = New-Object bool[] $n
    for ($i = 0; $i -lt $n; $i++) {
        $t = $h.Substring($i * 2, 2)
        if ($t -eq '??') { $m[$i] = $false } else { $b[$i] = [Convert]::ToByte($t, 16); $m[$i] = $true }
    }
    return @(,$b) + @(,$m)
}

function Find-Sig([byte[]]$data, [string]$hex) {
    Initialize-ByteSearch
    $s = ConvertFrom-Sig $hex
    return [NhlByteSearch]::Find($data, $s[0], $s[1])
}

# True if the bytes match a hex pattern that may contain ?? wildcards.
function Test-SigBytes([byte[]]$cur, [string]$hex) {
    $s = ConvertFrom-Sig $hex
    if ($cur.Length -lt $s[0].Length) { return $false }
    for ($i = 0; $i -lt $s[0].Length; $i++) { if ($s[1][$i] -and $cur[$i] -ne $s[0][$i]) { return $false } }
    return $true
}

function ConvertFrom-Hex([string]$h) {
    $b = New-Object byte[] ($h.Length / 2)
    for ($i = 0; $i -lt $b.Length; $i++) { $b[$i] = [Convert]::ToByte($h.Substring($i * 2, 2), 16) }
    return ,$b
}

function Read-Eboot { return ,([IO.File]::ReadAllBytes($Eboot)) }

function Write-EbootBytes([long]$off, [byte[]]$b) {
    $fs = [IO.File]::Open($Eboot, 'Open', 'ReadWrite', 'Read')
    try { $fs.Position = $off; $fs.Write($b, 0, $b.Length) } finally { $fs.Close() }
}

# ---- patch locations (found once by signature, then cached in user\eboot_offsets.json) ----

$script:OffsetCache = Join-Path $Root 'user\eboot_offsets.json'

function Read-At([IO.FileStream]$fs, [long]$off, [int]$n) {
    $b = New-Object byte[] $n; $fs.Position = $off; [void]$fs.Read($b, 0, $n); return ,$b
}

function Test-Bytes([byte[]]$a, [byte[]]$b) {
    if ($a.Length -ne $b.Length) { return $false }
    for ($i = 0; $i -lt $a.Length; $i++) { if ($a[$i] -ne $b[$i]) { return $false } }
    return $true
}

function Test-KnownRes([byte[]]$b) {
    $w = [BitConverter]::ToUInt32($b, 0); $h = [BitConverter]::ToUInt32($b, 4)
    foreach ($k in $ResModes.Keys) { if ($ResModes[$k][0] -eq $w -and $ResModes[$k][1] -eq $h) { return $k } }
    return $null
}

# Cheap check that cached offsets still point at what we expect.
function Test-Offsets($o) {
    if (-not $o -or $o.size -ne (Get-Item -LiteralPath $Eboot).Length) { return $false }
    $fs = [IO.File]::Open($Eboot, 'Open', 'Read', 'ReadWrite')
    try {
        if (-not (Test-KnownRes (Read-At $fs $o.res 8))) { return $false }
        for ($i = 0; $i -lt $DrsPatches.Count; $i++) {
            $p = $DrsPatches[$i]; $new = ConvertFrom-Hex $p.New
            $cur = Read-At $fs $o.drs[$i] $new.Length
            if (-not ((Test-SigBytes $cur $p.Orig) -or (Test-Bytes $cur $new))) { return $false }
        }
        return $true
    } finally { $fs.Close() }
}

function Get-PatchOffsets {
    if (Test-Path -LiteralPath $OffsetCache) {
        try { $o = Get-Content -LiteralPath $OffsetCache -Raw | ConvertFrom-Json; if (Test-Offsets $o) { return $o } } catch { }
    }
    $data = Read-Eboot
    $hits = Find-Sig $data $ResSig
    if ($hits.Count -ne 1) { throw ("Resolution setting not found in eboot.bin ({0} matches). Game version 1.00 or 1.60 is required." -f $hits.Count) }
    $res = $hits[0] + $ResSigSkip
    $drs = @()
    foreach ($p in $DrsPatches) {
        $h = Find-Sig $data ($p.Pre + $p.New + $p.Post)
        if ($h.Count -ne 1) { $h = Find-Sig $data ($p.Pre + $p.Orig + $p.Post) }
        if ($h.Count -ne 1) { throw ("Dynamic resolution code not recognised ({0} matches for {1})." -f $h.Count, $p.Orig) }
        $drs += [long]($h[0] + 8)
    }
    $o = [pscustomobject]@{ size = $data.Length; res = [long]$res; drs = $drs }
    $dir = Split-Path -Parent $OffsetCache
    if (-not (Test-Path -LiteralPath $dir)) { New-Item -ItemType Directory -Path $dir | Out-Null }
    [IO.File]::WriteAllText($OffsetCache, ($o | ConvertTo-Json -Compress), (New-Object Text.UTF8Encoding $false))
    return $o
}

# ---- resolution ----

# Returns a key of ResModes ('720', '1080', '1200', '1440', '1600', '2160'), or 'unknown'.
function Get-RenderRes {
    $o = Get-PatchOffsets
    $fs = [IO.File]::Open($Eboot, 'Open', 'Read', 'ReadWrite')
    try { $k = Test-KnownRes (Read-At $fs $o.res 8) } finally { $fs.Close() }
    if ($k) { return $k } else { return 'unknown' }
}

function Set-RenderRes([string]$mode) {
    $o = Get-PatchOffsets
    $nw, $nh = $ResModes[$mode]
    $nb = New-Object byte[] 8
    [BitConverter]::GetBytes([uint32]$nw).CopyTo($nb, 0)
    [BitConverter]::GetBytes([uint32]$nh).CopyTo($nb, 4)
    Write-EbootBytes $o.res $nb
}

# ---- dynamic resolution ----

# Returns 'off' (all 4 patched), 'on' (all original) or 'partial'.
function Get-DrsState {
    $o = Get-PatchOffsets
    $patched = 0
    $fs = [IO.File]::Open($Eboot, 'Open', 'Read', 'ReadWrite')
    try {
        for ($i = 0; $i -lt $DrsPatches.Count; $i++) {
            $new = ConvertFrom-Hex $DrsPatches[$i].New
            if (Test-Bytes (Read-At $fs $o.drs[$i] $new.Length) $new) { $patched++ }
        }
    } finally { $fs.Close() }
    if ($patched -eq $DrsPatches.Count) { return 'off' }
    if ($patched -eq 0) { return 'on' }
    return 'partial'
}

# Returns how many of the 4 places were changed.
function Disable-Drs {
    $o = Get-PatchOffsets          # validated: every place holds either the original or the patched bytes
    $n = 0
    for ($i = 0; $i -lt $DrsPatches.Count; $i++) {
        $new = ConvertFrom-Hex $DrsPatches[$i].New
        $fs = [IO.File]::Open($Eboot, 'Open', 'Read', 'ReadWrite')
        try { $same = Test-Bytes (Read-At $fs $o.drs[$i] $new.Length) $new } finally { $fs.Close() }
        if (-not $same) { Write-EbootBytes $o.drs[$i] $new; $n++ }
    }
    return $n
}

# ---- freeze fix ----

# Returns 'patched' or 'already'.
function Invoke-FreezeFix([byte[]]$data = $null) {
    if (-not $data) { $data = Read-Eboot }
    $hits = Find-Sig $data $FreezeOrig
    $done = Find-Sig $data $FreezeNew
    if ($hits.Count -eq 0 -and $done.Count -ge 1) { return 'already' }
    if ($hits.Count -ne 1) { throw ("Freeze-fix code not recognised ({0} matches)." -f $hits.Count) }
    Write-EbootBytes ($hits[0] + 5) ([byte[]](0xEB))
    return 'patched'
}

# ---- param.sfo ----

function Get-SfoValues([string]$path) {
    if (-not (Test-Path -LiteralPath $path)) { return @{} }
    return Get-SfoFromBytes ([IO.File]::ReadAllBytes($path))
}

function Get-SfoFromBytes([byte[]]$d) {
    $r = @{}
    if ($d.Length -lt 20 -or $d[1] -ne 0x50 -or $d[2] -ne 0x53 -or $d[3] -ne 0x46) { return $r }
    $keyStart = [BitConverter]::ToUInt32($d, 8); $dataStart = [BitConverter]::ToUInt32($d, 12); $n = [BitConverter]::ToUInt32($d, 16)
    for ($i = 0; $i -lt $n; $i++) {
        $e = 20 + $i * 16
        $ko = [BitConverter]::ToUInt16($d, $e); $fmt = [BitConverter]::ToUInt16($d, $e + 2)
        $len = [BitConverter]::ToUInt32($d, $e + 4); $do = [BitConverter]::ToUInt32($d, $e + 12)
        $k0 = [int]($keyStart + $ko); $k1 = $k0
        while ($k1 -lt $d.Length -and $d[$k1] -ne 0) { $k1++ }
        $key = [Text.Encoding]::ASCII.GetString($d, $k0, $k1 - $k0)
        $v0 = [int]($dataStart + $do)
        if ($fmt -eq 0x0404) { $r[$key] = [BitConverter]::ToUInt32($d, $v0) }
        else { $r[$key] = [Text.Encoding]::UTF8.GetString($d, $v0, [int]$len).TrimEnd([char]0) }
    }
    return $r
}

# param.sfo values of a PS4 PKG without extracting it: CATEGORY gd = base game, gp = update.
# The PKG header and entry table are big-endian; param.sfo (entry id 0x1000) is not encrypted.
function Get-PkgInfo([string]$path) {
    try {
        $fs = [IO.File]::OpenRead($path)
        try {
            $h = New-Object byte[] 0x20
            if ($fs.Read($h, 0, 0x20) -ne 0x20) { return @{} }
            $be = { param($b, $o) ([uint32]$b[$o] -shl 24) -bor ([uint32]$b[$o + 1] -shl 16) -bor ([uint32]$b[$o + 2] -shl 8) -bor [uint32]$b[$o + 3] }
            if ((& $be $h 0) -ne 0x7F434E54) { return @{} }
            $count = & $be $h 0x10; $table = & $be $h 0x18
            if ($count -eq 0 -or $count -gt 100000) { return @{} }
            $t = New-Object byte[] ([int]$count * 32)
            $fs.Position = $table; [void]$fs.Read($t, 0, $t.Length)
            for ($i = 0; $i -lt $count; $i++) {
                if ((& $be $t ($i * 32)) -ne 0x1000) { continue }
                $off = & $be $t ($i * 32 + 16); $size = & $be $t ($i * 32 + 20)
                if ($size -eq 0 -or $size -gt 1MB) { return @{} }
                $d = New-Object byte[] $size
                $fs.Position = $off; [void]$fs.Read($d, 0, $d.Length)
                return Get-SfoFromBytes $d
            }
        } finally { $fs.Close() }
    } catch { }
    return @{}
}

# ---- Russian game text ----
# The game ships rus_ru.db but its language table ("eng\0eng_us\0fre\0fre_fr\0...\0ger\0ger_de\0
# swe\0swe_se") has no Russian, and it asks for the language on every start. Russian = the
# English entry pointed at rus_ru (same length): the player picks "English" (first in the list)
# and gets Russian. Off = original bytes. Older test builds used the German entry; it is restored.
$script:LocCache = Join-Path $Root 'user\loc_offset.json'

function Get-LocOffsets {
    $size = (Get-Item -LiteralPath $Eboot).Length
    if (Test-Path -LiteralPath $LocCache) {
        try {
            $c = Get-Content -LiteralPath $LocCache -Raw | ConvertFrom-Json
            if ($c.size -eq $size -and $c.eng -and $c.ger) {
                $fs = [IO.File]::Open($Eboot, 'Open', 'Read', 'ReadWrite')
                try {
                    $e = [Text.Encoding]::ASCII.GetString((Read-At $fs $c.eng 6))
                    $g = [Text.Encoding]::ASCII.GetString((Read-At $fs $c.ger 6))
                } finally { $fs.Close() }
                if ($e -in 'eng_us', 'rus_ru' -and $g -in 'ger_de', 'rus_ru') { return $c }
            }
        } catch { }
    }
    $data = Read-Eboot
    $find = {
        param([string]$sig, [string]$orig)
        $h = @(Find-Sig $data $sig | Where-Object { [Text.Encoding]::ASCII.GetString($data, $_ + 4, 6) -in $orig, 'rus_ru' })
        if ($h.Count -ne 1) { throw ("Language table not found in eboot.bin ({0} matches for {1})." -f $h.Count, $orig) }
        return [long]($h[0] + 4)
    }
    $c = [pscustomobject]@{
        size = $size
        eng  = (& $find '656e6700 ???????????? 0066726500' 'eng_us')    # "eng\0" xxx_xx "\0fre\0"
        ger  = (& $find '67657200 ???????????? 0073776500' 'ger_de')    # "ger\0" xxx_xx "\0swe\0"
    }
    [IO.File]::WriteAllText($LocCache, ($c | ConvertTo-Json -Compress), (New-Object Text.UTF8Encoding $false))
    return $c
}

function Set-LocEntry([long]$off, [string]$want) {
    $fs = [IO.File]::Open($Eboot, 'Open', 'Read', 'ReadWrite')
    try { $cur = [Text.Encoding]::ASCII.GetString((Read-At $fs $off 6)) } finally { $fs.Close() }
    if ($cur -ne $want) { Write-EbootBytes $off ([Text.Encoding]::ASCII.GetBytes($want)) }
}

function Set-RussianText([bool]$on) {
    $c = Get-LocOffsets
    Set-LocEntry $c.eng $(if ($on) { 'rus_ru' } else { 'eng_us' })
    Set-LocEntry $c.ger 'ger_de'
    Set-ConfigValues @{ console_language = 1 }
}

# ---- emulator config (user\config.json) ----
# Plain text edits keep the emulator's own formatting and every key we do not touch.

function Set-ConfigValues([hashtable]$values) {
    # setup creates it; if setup was cut short, start from the template instead of failing
    if (-not (Test-Path -LiteralPath $Config)) {
        $dir = Split-Path -Parent $Config
        if (-not (Test-Path -LiteralPath $dir)) { New-Item -ItemType Directory -Path $dir | Out-Null }
        Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'config_default.json') $Config
    }
    $s = [IO.File]::ReadAllText($Config)
    foreach ($k in $values.Keys) {
        $v = $values[$k]
        if ($v -is [bool]) { $json = $v.ToString().ToLower() }
        elseif ($v -is [string]) { $json = '"' + $v + '"' }
        else { $json = [string]$v }
        $pattern = '("' + [regex]::Escape($k) + '":\s*)("[^"]*"|true|false|-?\d+(\.\d+)?)'
        if ($s -match $pattern) { $s = [regex]::Replace($s, $pattern, ('${1}' + $json.Replace('$', '$$'))) }
    }
    [IO.File]::WriteAllText($Config, $s, (New-Object Text.UTF8Encoding $false))
}

# ---- launcher settings ----

function Get-DefaultSettings {
    return [ordered]@{
        resolution    = '2160'
        fullscreen    = $true
        hdr           = 'off'       # on | off (experimental)
        vsync         = $false      # present_mode Fifo instead of Immediate
        fps           = 120         # emulated refresh rate = FPS cap in a match
        menu_full_fps = $true       # NHLPORT_IGNORE_FLIP_RATE
        ps4pro        = $true
        aniso16       = $true
        sharpness     = 'light'     # off | light | strong  -> LOD bias 0 / -0.1 / -0.25
        fsr           = $true       # FSR 1 upscaling + RCAS when the game renders below the screen
        diag          = $false
        lang          = ''          # en | ru (empty = by Windows language)
        ru_text       = $false      # Russian game text in place of English (Set-RussianText)
        gpu10_fix     = $true       # GTX 10xx: skip the shader that hangs Pascal GPUs (NHLPORT_SKIP_CS)
        gpu10_other   = $false      # the same fix forced on another GPU (off by default, user's choice)
        stable        = $false      # NHLPORT_READBACK_DRAIN: readbacks without the second queue
        tdr_asked     = $false      # the GPU timeout was offered once before the first game
        overlay_warned = ''         # running overlays the player was already warned about
        redzone       = $false      # emulator red-zone protection (Windows stack quirk)
    }
}

function Get-LauncherSettings {
    $s = Get-DefaultSettings
    if (Test-Path -LiteralPath $Settings) {
        try {
            $j = Get-Content -LiteralPath $Settings -Raw -Encoding UTF8 | ConvertFrom-Json
            foreach ($p in $j.PSObject.Properties) { if ($s.Contains($p.Name)) { $s[$p.Name] = $p.Value } }
        } catch { }
    }
    return $s
}

function Save-LauncherSettings($s) {
    $dir = Split-Path -Parent $Settings
    if (-not (Test-Path -LiteralPath $dir)) { New-Item -ItemType Directory -Path $dir | Out-Null }
    $json = ([pscustomobject]$s) | ConvertTo-Json
    [IO.File]::WriteAllText($Settings, $json, (New-Object Text.UTF8Encoding $false))
}

# ---- Windows display info ----

function Initialize-DisplayApi {
    if ('NhlDisplay' -as [type]) { return }
    Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
public static class NhlDisplay {
    [DllImport("user32.dll")] static extern int GetDisplayConfigBufferSizes(uint flags, out uint numPaths, out uint numModes);
    [DllImport("user32.dll")] static extern int QueryDisplayConfig(uint flags, ref uint numPaths, byte[] paths, ref uint numModes, byte[] modes, IntPtr topology);
    [DllImport("user32.dll")] static extern int DisplayConfigGetDeviceInfo(byte[] packet);
    [DllImport("user32.dll")] static extern bool SetProcessDPIAware();
    [DllImport("user32.dll")] static extern int GetSystemMetrics(int index);

    // 1 = HDR on for at least one active display, 0 = off, -1 = could not tell.
    public static int HdrState() {
        try {
            uint np, nm;
            if (GetDisplayConfigBufferSizes(2, out np, out nm) != 0) return -1;
            byte[] paths = new byte[np * 72], modes = new byte[nm * 64];
            if (QueryDisplayConfig(2, ref np, paths, ref nm, modes, IntPtr.Zero) != 0) return -1;
            int result = 0;
            for (int i = 0; i < np; i++) {
                int t = i * 72 + 20;                       // DISPLAYCONFIG_PATH_INFO.targetInfo
                // Windows 11 24H2+: ..._GET_ADVANCED_COLOR_INFO_2 reports the active color mode
                // directly (0 = SDR, 1 = WCG / auto color management, 2 = HDR).
                byte[] p2 = new byte[36];
                BitConverter.GetBytes(15).CopyTo(p2, 0);
                BitConverter.GetBytes(36).CopyTo(p2, 4);
                Array.Copy(paths, t, p2, 8, 12);           // adapterId (LUID) + target id
                if (DisplayConfigGetDeviceInfo(p2) == 0) {
                    if (BitConverter.ToUInt32(p2, 32) == 2) result = 1;
                    continue;
                }
                byte[] pk = new byte[32];
                BitConverter.GetBytes(9).CopyTo(pk, 0);    // DISPLAYCONFIG_DEVICE_INFO_GET_ADVANCED_COLOR_INFO
                BitConverter.GetBytes(32).CopyTo(pk, 4);
                Array.Copy(paths, t, pk, 8, 12);
                if (DisplayConfigGetDeviceInfo(pk) != 0) continue;
                uint v = BitConverter.ToUInt32(pk, 20);
                // advancedColorEnabled is also set for SDR screens with auto color management /
                // wide color (wideColorEnforced); only enabled without it means HDR.
                if ((v & 2) != 0 && (v & 4) == 0) result = 1;
            }
            return result;
        } catch { return -1; }
    }

    public static int[] ScreenSize() {
        try { SetProcessDPIAware(); } catch { }
        return new int[] { GetSystemMetrics(0), GetSystemMetrics(1) };
    }
}
"@
}

# Largest dedicated video memory of the installed GPUs in GB (from the display driver's registry
# entry, which is 64-bit accurate unlike WMI), or 0 if unknown.
function Get-VramGB {
    $max = 0L
    try {
        $cls = 'HKLM:\SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}'
        foreach ($k in Get-ChildItem -LiteralPath $cls -ErrorAction SilentlyContinue) {
            $v = (Get-ItemProperty -LiteralPath $k.PSPath -Name 'HardwareInformation.qwMemorySize' -ErrorAction SilentlyContinue).'HardwareInformation.qwMemorySize'
            if ($v -is [byte[]]) { $v = [BitConverter]::ToInt64($v, 0) }
            if ($v -and [long]$v -gt $max) { $max = [long]$v }
        }
    } catch { }
    return [math]::Round($max / 1GB)
}

function Get-WindowsHdr { Initialize-DisplayApi; return [NhlDisplay]::HdrState() }
function Get-ScreenSize { Initialize-DisplayApi; return [NhlDisplay]::ScreenSize() }

# Monitor height, capped by video memory: 6 GB cards run out of memory above 1080p,
# 8 GB cards above 1440p.
function Get-BestResolution {
    $sz = Get-ScreenSize
    $h = $sz[1]
    $wide10 = ($h -gt 0 -and [math]::Abs($sz[0] / $h - 1.6) -lt 0.02)   # 16:10 screen (laptops)
    $vram = Get-VramGB
    if ($vram -gt 0 -and $vram -le 4) { return '720' }
    if ($vram -gt 0 -and $vram -le 6) { $h = [math]::Min($h, $(if ($wide10) { 1200 } else { 1080 })) }
    elseif ($vram -gt 0 -and $vram -le 8) { $h = [math]::Min($h, $(if ($wide10) { 1600 } else { 1440 })) }
    if ($h -ge 2160) { return '2160' }
    if ($wide10 -and $h -ge 1600) { return '1600' }
    if ($h -ge 1440) { return '1440' }
    if ($wide10 -and $h -ge 1200) { return '1200' }
    return '1080'
}

# NVIDIA Pascal (GTX 10xx, MX 1xx/2xx, Quadro P...): same name keys as the emulator (nhl_checkpoints.h),
# which on these GPUs skips by default the face/helmet texture shader that hangs them.
function Test-PascalGpu {
    $keys = 'GTX 10', 'GT 10', 'MX1', 'MX 1', 'MX2', 'MX 2', 'TITAN X', 'Quadro P', 'Tesla P'
    try {
        foreach ($g in @(Get-CimInstance Win32_VideoController -ErrorAction Stop)) {
            if ($g.Name -notlike '*NVIDIA*' -and $g.Name -notlike '*GeForce*' -and $g.Name -notlike '*Quadro*' -and $g.Name -notlike '*TITAN*' -and $g.Name -notlike '*Tesla*') { continue }
            foreach ($k in $keys) { if ($g.Name -like ('*' + $k + '*')) { return $true } }
        }
    } catch { }
    return $false
}

function Test-GameRunning {
    return [bool](Get-Process -Name ([IO.Path]::GetFileNameWithoutExtension($ExeName)), 'nhl24' -ErrorAction SilentlyContinue)
}
