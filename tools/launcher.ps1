# NHL 24 PC - launcher (English / Russian): resolution, HDR, FPS cap, quality -> patches eboot/config
# and starts the emulator. Header art is read at runtime from the player's own game\sce_sys\pic1.png.
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot\common.ps1"
Set-Location -LiteralPath $Root
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing

# ---------- custom controls (dark cards, toggles, rounded buttons and lists, dark tooltips) ----------
if (-not ('NhlUi' -as [type])) {
    Add-Type -ReferencedAssemblies System.Windows.Forms, System.Drawing -TypeDefinition @"
using System;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Runtime.InteropServices;
using System.Windows.Forms;

public static class NhlUi {
    [DllImport("user32.dll")] static extern bool SetProcessDPIAware();
    [DllImport("shcore.dll")] static extern int SetProcessDpiAwareness(int value);
    [DllImport("dwmapi.dll")] static extern int DwmSetWindowAttribute(IntPtr hwnd, int attr, ref int value, int size);

    // Crisp text at 125-200 % Windows scaling: the launcher scales its own layout.
    public static void DpiAware() {
        try { if (SetProcessDpiAwareness(1) == 0) return; } catch { }
        try { SetProcessDPIAware(); } catch { }
    }
    // Dark title bar (Windows 10 20H1+ / 11) and its colour (Windows 11).
    public static void DarkTitle(IntPtr hwnd, Color caption) {
        try { int on = 1; if (DwmSetWindowAttribute(hwnd, 20, ref on, 4) != 0) DwmSetWindowAttribute(hwnd, 19, ref on, 4); } catch { }
        try { int c = caption.R | (caption.G << 8) | (caption.B << 16); DwmSetWindowAttribute(hwnd, 35, ref c, 4); } catch { }
    }
    public static GraphicsPath Round(RectangleF r, float rad) {
        GraphicsPath p = new GraphicsPath();
        float d = Math.Min(rad * 2, Math.Min(r.Width, r.Height));
        if (d < 1) { p.AddRectangle(r); return p; }
        p.AddArc(r.X, r.Y, d, d, 180, 90);
        p.AddArc(r.Right - d, r.Y, d, d, 270, 90);
        p.AddArc(r.Right - d, r.Bottom - d, d, d, 0, 90);
        p.AddArc(r.X, r.Bottom - d, d, d, 90, 90);
        p.CloseFigure();
        return p;
    }
    public static Color Mix(Color a, Color b, float t) {
        return Color.FromArgb((int)(a.R + (b.R - a.R) * t), (int)(a.G + (b.G - a.G) * t), (int)(a.B + (b.B - a.B) * t));
    }
    public static void Smooth(Graphics g) {
        g.SmoothingMode = SmoothingMode.AntiAlias;
        g.PixelOffsetMode = PixelOffsetMode.HighQuality;
    }
    public static Color Back(Control c) { return c.Parent != null ? c.Parent.BackColor : c.BackColor; }
    // text block vertically centred in a rectangle (GDI cannot centre wrapped text by itself)
    public static void Text(Graphics g, string s, Font f, Rectangle r, Color c, bool wrap) {
        TextFormatFlags fl = TextFormatFlags.Left | TextFormatFlags.NoPrefix | TextFormatFlags.NoPadding;
        if (wrap) {
            fl |= TextFormatFlags.WordBreak;
            Size sz = TextRenderer.MeasureText(g, s, f, new Size(r.Width, int.MaxValue), fl);
            int top = r.Y + Math.Max(0, (r.Height - sz.Height) / 2);
            TextRenderer.DrawText(g, s, f, new Rectangle(r.X, top, r.Width, Math.Min(sz.Height, r.Height)), c, fl);
        } else {
            TextRenderer.DrawText(g, s, f, r, c, fl | TextFormatFlags.VerticalCenter | TextFormatFlags.SingleLine | TextFormatFlags.EndEllipsis);
        }
    }
}

public class NhlCard : Panel {
    public Color CardColor = Color.FromArgb(20, 25, 36);
    public Color BorderColor = Color.FromArgb(36, 44, 61);
    public Color StripeColor = Color.Empty;
    public float Radius = 10;
    public NhlCard() {
        SetStyle(ControlStyles.UserPaint | ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer | ControlStyles.ResizeRedraw, true);
    }
    protected override void OnPaint(PaintEventArgs e) {
        Graphics g = e.Graphics;
        g.Clear(NhlUi.Back(this));
        NhlUi.Smooth(g);
        RectangleF r = new RectangleF(0.5f, 0.5f, Width - 1.5f, Height - 1.5f);
        using (GraphicsPath p = NhlUi.Round(r, Radius))
        using (SolidBrush b = new SolidBrush(CardColor))
        using (Pen pen = new Pen(BorderColor)) {
            g.FillPath(b, p);
            if (StripeColor != Color.Empty) {
                Region old = g.Clip;
                g.SetClip(p, CombineMode.Intersect);
                using (SolidBrush sb = new SolidBrush(StripeColor)) g.FillRectangle(sb, 0, 0, Math.Max(2f, Radius * 0.3f), Height);
                g.Clip = old;
            }
            g.DrawPath(pen, p);
        }
    }
}

public class NhlToggle : CheckBox {
    public Color OnColor = Color.FromArgb(124, 196, 255);
    public Color OffColor = Color.FromArgb(44, 52, 70);
    public Color KnobOn = Color.FromArgb(10, 14, 22);
    public Color KnobOff = Color.FromArgb(150, 160, 178);
    public Color DisabledText = Color.FromArgb(88, 96, 112);
    bool hover;
    public NhlToggle() {
        SetStyle(ControlStyles.UserPaint | ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer | ControlStyles.ResizeRedraw, true);
        Cursor = Cursors.Hand;
    }
    protected override void OnMouseEnter(EventArgs e) { hover = true; Invalidate(); base.OnMouseEnter(e); }
    protected override void OnMouseLeave(EventArgs e) { hover = false; Invalidate(); base.OnMouseLeave(e); }
    protected override void OnCheckedChanged(EventArgs e) { Invalidate(); base.OnCheckedChanged(e); }
    protected override void OnEnabledChanged(EventArgs e) { Invalidate(); base.OnEnabledChanged(e); }
    protected override void OnTextChanged(EventArgs e) { Invalidate(); base.OnTextChanged(e); }
    protected override void OnPaint(PaintEventArgs e) {
        Graphics g = e.Graphics;
        Color back = NhlUi.Back(this);
        g.Clear(back);
        NhlUi.Smooth(g);
        float h = (float)Math.Round(Font.Height * 0.95);
        float w = (float)Math.Round(h * 1.8);
        float y = (float)Math.Round((Height - h) / 2);
        RectangleF tr = new RectangleF(1, y, w, h);
        Color track = Checked ? OnColor : (hover ? NhlUi.Mix(OffColor, Color.White, 0.1f) : OffColor);
        if (!Enabled) track = NhlUi.Mix(track, back, 0.6f);
        using (GraphicsPath p = NhlUi.Round(tr, h / 2))
        using (SolidBrush b = new SolidBrush(track)) g.FillPath(b, p);
        float k = h - 6;
        float kx = Checked ? tr.Right - k - 3 : tr.X + 3;
        using (SolidBrush kb = new SolidBrush(Checked ? KnobOn : KnobOff)) g.FillEllipse(kb, kx, y + 3, k, k);
        int tx = (int)(w + h * 0.65f) + 1;
        Color fc = Enabled ? (hover ? Color.White : ForeColor) : DisabledText;
        NhlUi.Text(g, Text, Font, new Rectangle(tx, 0, Math.Max(1, Width - tx), Height), fc, true);
    }
}

public class NhlButton : Button {
    public Color Fill1 = Color.FromArgb(27, 33, 48);
    public Color Fill2 = Color.FromArgb(27, 33, 48);
    public Color Hover1 = Color.FromArgb(36, 44, 62);
    public Color Hover2 = Color.FromArgb(36, 44, 62);
    public Color Border = Color.FromArgb(40, 49, 68);
    public Color TextColor = Color.FromArgb(236, 239, 244);
    public float Radius = 8;
    public bool Shine;
    bool hover, down;
    public NhlButton() {
        SetStyle(ControlStyles.UserPaint | ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer | ControlStyles.ResizeRedraw, true);
        FlatStyle = FlatStyle.Flat;
        Cursor = Cursors.Hand;
    }
    protected override void OnMouseEnter(EventArgs e) { hover = true; Invalidate(); base.OnMouseEnter(e); }
    protected override void OnMouseLeave(EventArgs e) { hover = false; down = false; Invalidate(); base.OnMouseLeave(e); }
    protected override void OnMouseDown(MouseEventArgs e) { down = true; Invalidate(); base.OnMouseDown(e); }
    protected override void OnMouseUp(MouseEventArgs e) { down = false; Invalidate(); base.OnMouseUp(e); }
    protected override void OnPaint(PaintEventArgs e) {
        Graphics g = e.Graphics;
        g.Clear(NhlUi.Back(this));
        NhlUi.Smooth(g);
        RectangleF r = new RectangleF(0.5f, 0.5f, Width - 1.5f, Height - 1.5f);
        Color a = hover ? Hover1 : Fill1, b = hover ? Hover2 : Fill2;
        if (down) { a = NhlUi.Mix(a, Color.Black, 0.18f); b = NhlUi.Mix(b, Color.Black, 0.18f); }
        using (GraphicsPath p = NhlUi.Round(r, Radius)) {
            if (a.A > 0 || b.A > 0) {
                using (LinearGradientBrush lb = new LinearGradientBrush(new RectangleF(0, 0, Width, Height + 1), a, b, 90f)) g.FillPath(lb, p);
            }
            if (Shine) {
                using (Pen hl = new Pen(Color.FromArgb(70, 255, 255, 255))) g.DrawLine(hl, Radius, 1.5f, Width - Radius, 1.5f);
            }
            if (Border.A > 0) { using (Pen pen = new Pen(hover ? NhlUi.Mix(Border, Color.White, 0.15f) : Border)) g.DrawPath(pen, p); }
        }
        Color tc = Enabled ? TextColor : Color.FromArgb(110, 118, 134);
        TextRenderer.DrawText(g, Text, Font, ClientRectangle, tc,
            TextFormatFlags.HorizontalCenter | TextFormatFlags.VerticalCenter | TextFormatFlags.SingleLine | TextFormatFlags.NoPrefix | TextFormatFlags.EndEllipsis);
    }
}

public class NhlCombo : ComboBox {
    public Color FieldColor = Color.FromArgb(27, 33, 48);
    public Color BorderColor = Color.FromArgb(40, 49, 68);
    public Color AccentColor = Color.FromArgb(124, 196, 255);
    public Color ListColor = Color.FromArgb(22, 27, 39);
    public Color HighlightColor = Color.FromArgb(40, 62, 96);
    public Color TextColor = Color.FromArgb(236, 239, 244);
    public Color MutedColor = Color.FromArgb(138, 147, 166);
    bool hover;
    public NhlCombo() {
        DrawMode = DrawMode.OwnerDrawFixed;
        DropDownStyle = ComboBoxStyle.DropDownList;
        FlatStyle = FlatStyle.Flat;
        SetStyle(ControlStyles.UserPaint | ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer | ControlStyles.ResizeRedraw, true);
        Cursor = Cursors.Hand;
    }
    int Pad { get { return (int)(Font.Height * 0.7); } }
    protected override void OnFontChanged(EventArgs e) { base.OnFontChanged(e); ItemHeight = Font.Height + (int)(Font.Height * 0.75); }
    protected override void OnMouseEnter(EventArgs e) { hover = true; Invalidate(); base.OnMouseEnter(e); }
    protected override void OnMouseLeave(EventArgs e) { hover = false; Invalidate(); base.OnMouseLeave(e); }
    protected override void OnSelectedIndexChanged(EventArgs e) { Invalidate(); base.OnSelectedIndexChanged(e); }
    protected override void OnDropDownClosed(EventArgs e) { Invalidate(); base.OnDropDownClosed(e); }
    protected override void OnEnabledChanged(EventArgs e) { Invalidate(); base.OnEnabledChanged(e); }
    protected override void OnPaint(PaintEventArgs e) {
        Graphics g = e.Graphics;
        g.Clear(NhlUi.Back(this));
        NhlUi.Smooth(g);
        RectangleF r = new RectangleF(0.5f, 0.5f, Width - 1.5f, Height - 1.5f);
        bool hot = hover || DroppedDown;
        using (GraphicsPath p = NhlUi.Round(r, 7))
        using (SolidBrush b = new SolidBrush(hot ? NhlUi.Mix(FieldColor, Color.White, 0.04f) : FieldColor))
        using (Pen pen = new Pen(hot ? NhlUi.Mix(BorderColor, AccentColor, 0.55f) : BorderColor)) {
            g.FillPath(b, p);
            g.DrawPath(pen, p);
        }
        string t = SelectedIndex >= 0 ? GetItemText(SelectedItem) : "";
        int pad = Pad;
        NhlUi.Text(g, t, Font, new Rectangle(pad, 0, Math.Max(1, Width - pad * 2 - Font.Height), Height), Enabled ? TextColor : MutedColor, false);
        float s = Font.Height * 0.2f;
        float cx = Width - pad - s, cy = Height / 2f;
        using (Pen cp = new Pen(hot ? AccentColor : MutedColor, Math.Max(1.5f, Font.Height / 9f))) {
            cp.StartCap = LineCap.Round; cp.EndCap = LineCap.Round; cp.LineJoin = LineJoin.Round;
            g.DrawLines(cp, new PointF[] { new PointF(cx - s, cy - s / 2), new PointF(cx, cy + s / 2), new PointF(cx + s, cy - s / 2) });
        }
    }
    protected override void OnDrawItem(DrawItemEventArgs e) {
        if (e.Index < 0) return;
        bool sel = (e.State & DrawItemState.Selected) != 0;
        using (SolidBrush b = new SolidBrush(sel ? HighlightColor : ListColor)) e.Graphics.FillRectangle(b, e.Bounds);
        int pad = Pad;
        Rectangle tr = new Rectangle(e.Bounds.X + pad, e.Bounds.Y, Math.Max(1, e.Bounds.Width - pad), e.Bounds.Height);
        NhlUi.Text(e.Graphics, GetItemText(Items[e.Index]), Font, tr, sel ? Color.White : TextColor, false);
    }
}

public class NhlTip : ToolTip {
    public Color Back = Color.FromArgb(22, 27, 39);
    public Color Fore = Color.FromArgb(226, 231, 239);
    public Color Edge = Color.FromArgb(62, 76, 102);
    public Font TipFont;
    public int Pad = 10;
    public int MaxWidth = 420;
    public NhlTip() {
        OwnerDraw = true;
        AutoPopDelay = 25000;
        InitialDelay = 350;
        Popup += OnTipPopup;
        Draw += OnTipDraw;
    }
    Font F { get { return TipFont ?? SystemFonts.DefaultFont; } }
    void OnTipPopup(object sender, PopupEventArgs e) {
        string t = GetToolTip(e.AssociatedControl);
        Size sz = TextRenderer.MeasureText(t, F, new Size(MaxWidth, int.MaxValue), TextFormatFlags.WordBreak | TextFormatFlags.NoPrefix);
        e.ToolTipSize = new Size(sz.Width + Pad * 2, sz.Height + Pad * 2);
    }
    void OnTipDraw(object sender, DrawToolTipEventArgs e) {
        using (SolidBrush b = new SolidBrush(Back)) e.Graphics.FillRectangle(b, e.Bounds);
        using (Pen p = new Pen(Edge)) e.Graphics.DrawRectangle(p, 0, 0, e.Bounds.Width - 1, e.Bounds.Height - 1);
        TextRenderer.DrawText(e.Graphics, e.ToolTipText, F, new Rectangle(Pad, Pad, e.Bounds.Width - Pad * 2, e.Bounds.Height - Pad * 2), Fore,
            TextFormatFlags.WordBreak | TextFormatFlags.NoPrefix | TextFormatFlags.Left | TextFormatFlags.Top);
    }
}
"@
}
[NhlUi]::DpiAware()
[System.Windows.Forms.Application]::EnableVisualStyles()

$Author     = 'LEVASTAK'
$ChannelUrl = 'https://www.youtube.com/@levastak'
$Donate     = @(@('USDT TRC-20', 'TT8mDjSke4Tb2evTbDgfpu4dynLjABgULH'), @('RUB Sber', '4274320051677592'))

# ---------- scale: the layout is drawn for 1080 x 620 at 100 %; it follows Windows scaling and ----------
# shrinks to fit small screens (1280x720 laptops), so it is crisp and whole from 720p to 4K.
$LayoutW = 1080; $LayoutH = 620
$S = 1.0
try {
    $gfx = [Drawing.Graphics]::FromHwnd([IntPtr]::Zero); $dpiS = $gfx.DpiX / 96.0; $gfx.Dispose()
    $wa0 = [Windows.Forms.Screen]::FromPoint([Windows.Forms.Cursor]::Position).WorkingArea
    $chrome0 = 40 * $dpiS
    $fit = [math]::Min(($wa0.Width * 0.97) / $LayoutW, ($wa0.Height - $chrome0) * 0.97 / $LayoutH)
    $S = [math]::Max(0.6, [math]::Min($dpiS, $fit))
} catch { }
function Px([double]$v) { return [int][math]::Round($v * $S) }
function UiPt([double]$x, [double]$y) { return New-Object Drawing.Point((Px $x), (Px $y)) }
function UiSz([double]$w, [double]$h) { return New-Object Drawing.Size((Px $w), (Px $h)) }

# Palette: deep ink, graphite cards, ice-blue accent, goal-light red for PLAY, gold for support.
$cBg     = [Drawing.Color]::FromArgb(10, 13, 19)
$cPanel  = [Drawing.Color]::FromArgb(20, 25, 36)
$cField  = [Drawing.Color]::FromArgb(27, 33, 48)
$cLine   = [Drawing.Color]::FromArgb(36, 44, 61)
$cFoot   = [Drawing.Color]::FromArgb(14, 18, 26)
$cText   = [Drawing.Color]::FromArgb(236, 239, 244)
$cMuted  = [Drawing.Color]::FromArgb(138, 147, 166)
$cAccent = [Drawing.Color]::FromArgb(124, 196, 255)
$cRed    = [Drawing.Color]::FromArgb(214, 32, 56)
$cRedDk  = [Drawing.Color]::FromArgb(150, 14, 36)
$cGold   = [Drawing.Color]::FromArgb(226, 182, 92)
$cWarn   = [Drawing.Color]::FromArgb(255, 186, 84)

# Fonts in pixels times the scale. Bahnschrift (Windows 10+) for headings, Segoe UI for text.
$script:fams = @{}
try { foreach ($ff in (New-Object Drawing.Text.InstalledFontCollection).Families) { $script:fams[$ff.Name] = $true } } catch { }
function New-UiFont([string[]]$names, [double]$px, [Drawing.FontStyle]$style = 'Regular') {
    $n = 'Segoe UI'
    foreach ($c in $names) { if ($script:fams[$c]) { $n = $c; break } }
    return New-Object Drawing.Font($n, [single]($px * $S), $style, [Drawing.GraphicsUnit]::Pixel)
}
$fBase  = New-UiFont @('Segoe UI') 14
$fSmall = New-UiFont @('Segoe UI') 12.5
$fLabel = New-UiFont @('Segoe UI Semibold', 'Segoe UI') 12.5
$fHead  = New-UiFont @('Bahnschrift SemiBold', 'Segoe UI Semibold') 14
$fTitle = New-UiFont @('Bahnschrift Bold', 'Bahnschrift', 'Segoe UI Black') 52
$fSub   = New-UiFont @('Bahnschrift SemiBold', 'Segoe UI Semibold') 15
$fPlay  = New-UiFont @('Bahnschrift Bold', 'Bahnschrift', 'Segoe UI Black') 26
$fBtn   = New-UiFont @('Segoe UI Semibold', 'Segoe UI') 13

$set = Get-LauncherSettings
if (-not $set.lang) { $set.lang = $(if ((Get-Culture).Name -like 'ru*') { 'ru' } else { 'en' }) }
$winHdr = Get-WindowsHdr

# ---------- texts ----------
$T = @{
  en = @{
    display = 'DISPLAY'; resolution = 'Resolution'; mode = 'Display mode'; hdr = 'HDR'
    rutext = 'Russian game text (pick English in the game)'; rutextNeed = 'Russian game text (needs update 1.60)'
    rutextTip = "Puts the Russian translation from the game files in place of English.`nAt the language screen of the game pick English."
    res = @('720p  ·  4 GB video cards', '1080p  ·  Full HD', '1200p  ·  16:10', '1440p  ·  QHD', '1600p  ·  16:10', '2160p  ·  4K')
    modes = @('Fullscreen', 'Windowed'); hdrNow = @('on', 'off', '?')
    hdrs = @('Off', 'On (experimental)')
    frames = 'FRAME RATE'; fpscap = 'FPS cap in a match'
    fps = @('60  ·  console, steadiest', '90  ·  6-core CPU', '120  ·  8+ core CPU', '144  ·  experimental')
    menu = 'High FPS in menus and cutscenes'
    menuTip = 'Menus and cutscenes run at the full rate; where the PC can not keep up the game drops to its own 60.'
    vsync = 'V-Sync (no tearing)'
    quality = 'GRAPHICS'; pro = 'PS4 Pro mode'
    proTip = 'The best graphics the game has. If the game crashes, turn it off first.'
    aniso = '16x anisotropic filtering'; anisoTip = 'Sharper textures at an angle (ice, boards). Almost free.'
    fsr = 'FSR upscaling'; fsrTip = 'Sharper picture when the game renders below the screen resolution.'
    sharp = 'Texture sharpness'
    sharps = @('Default  ·  weak GPU', 'A bit sharper  ·  recommended', 'Sharp  ·  costs 5-8 FPS')
    stability = 'STABILITY'
    playtime = 'Played {0} h {1} min'
    stable = 'Stable mode (for frequent crashes)'
    stableTip = "Turn on if the game often crashes or freezes (`"device lost`", crash on the second match, on goals).`nThe emulator then reads data back from the video card in the safest way.`nCosts a few FPS; leave it off if the game runs fine."
    stableHint = "`n`nAlso turn on `"Stable mode`" in the launcher."
    gpu10 = 'GTX 10xx fix (no hangs, faces may be black)'
    gpu10No = 'GTX 10xx fix (only for constant crashes)'
    gpu10Tip = "For GTX 10xx (1050-1080, MX): turns off one effect that hangs these cards`n(face and helmet texture compression). Without it the game hangs at startup and on match loading.`nSide effect: faces and helmets may be black. Other GPUs: only as a last resort."
    gpu10Warn = "Without this fix the game on GTX 10xx hangs at startup, on match loading and in practice.`n`nTurn it off only to test. Turn it off?"
    gpu10Other = "This fix is made for GTX 10xx cards; your GPU normally does not need it.`n`nYou can try it if the game keeps hanging or crashing at startup, on match loading or in practice. Player faces and helmets may be black.`n`nTurn it on?"
    diag = 'Diagnostics (detailed log)'; diagTip = 'Only when something is wrong: writes a detailed log for the crash report. Costs some FPS.'
    play = 'PLAY'; guide = 'Guide'; logs = 'Crash report'
    weak = 'Weak PC preset'
    kbd = 'Keyboard'; kbdTitle = 'Keyboard controls'
    kbdNote = "The game plays best with a gamepad (Xbox / DualShock / DualSense).`nOn a keyboard pick the HYBRID control scheme in the game's settings (game update 1.60): shot, pass and hit are on buttons."
    kbdHint = 'Click a key, then press the new key. Esc = cancel. F1-F12 and Delete are used by the emulator.'
    kbdPress = 'press a key...'; kbdSave = 'Save'; kbdDefault = 'Defaults'; kbdCancel = 'Cancel'
    kbdSaved = 'Keyboard controls saved. In a running game press F8 to reload them.'
    kbdNames = @('Cross (X)', 'Circle (O)', 'Square', 'Triangle', 'L1', 'R1', 'L2', 'R2', 'L3 (left stick click)', 'R3 (right stick click)', 'Options', 'Touchpad', 'D-pad up', 'D-pad down', 'D-pad left', 'D-pad right', 'Left stick up', 'Left stick down', 'Left stick left', 'Left stick right', 'Right stick up', 'Right stick down', 'Right stick left', 'Right stick right')
    weakDone = "Weak PC preset is set:`n1080p (720p on 4 GB cards), FPS cap 60, PS4 Pro off, 16x filtering off, default sharpness, menus at the console rate, stable mode on.`n`nPress PLAY."
    reportDone = "Crash report saved to the Desktop:`n{0}`n`nSend it to levspotyfy@gmail.com and write in a few words what you were doing when the game crashed."
    reportFail = 'Could not create the crash report: '
    crashAsk = "`n`nCreate a crash report (zip on the Desktop) to send to the author?"
    overlayWarn = "Running: {0}.`n`nPrograms like this draw on top of games and on some PCs crash this game at start or in the menus. If the game crashes, close them completely (also in the tray).`n`nStart the game?`n`n(Shown once for these programs.)"
    crashOverlay = "`n`nAlso running: {0}. If the crash repeats, close it completely (also in the tray) and try again."
    tdrAsk = "The video driver reset the GPU because one frame took longer than 2 seconds (Windows limit).`n`nRaise the limit to 10 seconds now? Windows will ask for administrator rights; reboot the PC afterwards."
    tdrDone = "Done. Reboot the PC before the next game.`nTo undo: extras\gpu_timeout_default.reg"
    tdrPre = "Windows resets the video card when one frame takes longer than 2 seconds - the most common cause of `"device lost`" crashes in this game.`n`nRaise the limit to 10 seconds now? Windows will ask for administrator rights; reboot the PC afterwards.`n`n(Asked once. Undo: extras\gpu_timeout_default.reg)"
    author = 'by {0}'; video = 'YouTube channel'
    support = 'Support the author'; supportTitle = 'Support the author'
    supportText = 'If you enjoy the build, you can thank the author. Thank you!'; copy = 'Copy'; copied = 'Copied'; close = 'Close'
    notInstalled = 'Game not installed - run "Install.bat" first.'
    gameLine = '{0}  ·  version {1}'
    edition = 'PC EDITION  ·  V3.2 (v0.9.3b)'
    msgNotInstalled = 'The game is not installed. Close the launcher and run "Install.bat".'
    msgRunning = 'The game is already running.'
    msgHdr = "Windows HDR is off - the picture will look washed out.`n`nTurn Windows HDR on (Win+Alt+B) and press Yes, or press No to play without HDR."
    msgFail = 'Could not start the game: '
    tStart = 'Starting NHL 24...'; tCompile = 'Compiling new shaders: {0}  (cache {1})    {2}:{3:D2}'
    tLoad = 'Loading...  shader cache: {0} ready    {1}:{2:D2}'
    tFirst = 'First start: 5-15 min of black screen is normal. Do not close the game.'
    crashTitle = 'NHL 24 PC - the game crashed'
    fpsTitle = 'NHL 24 PC - smoother play'
    fpsAdvice = "In the last game the FPS was often below the cap of {0} (typical {1} FPS). Uneven frames feel like micro-stutter and input lag.`n`nSet the cap to {2} FPS for smoother play?"
    crashVram = "Not enough video memory.`n`nIn the launcher: Resolution 1440p or 1080p, turn off PS4 Pro mode, or press `"Weak PC preset`". A 4 GB video card is below what the game needs: crashes on it cannot be removed completely."
    crashLost = "The video driver reset the GPU (device lost).`n`nLower the FPS cap or resolution, close recording and overlays, or press `"Weak PC preset`" in the launcher."
    crashOther = "The game crashed (game {0}).`n`nIf it keeps crashing, try `"Weak PC preset`" in the launcher."
    readme = 'README_ENG.txt'
  }
  ru = @{
    display = 'ЭКРАН'; resolution = 'Разрешение'; mode = 'Режим экрана'; hdr = 'HDR'
    rutext = 'Русский текст в игре (в игре выбери English)'; rutextNeed = 'Русский текст в игре (нужен патч 1.60)'
    rutextTip = "Ставит русский перевод из файлов игры на место английского.`nНа экране выбора языка в игре выбери English."
    res = @('720p  ·  карты на 4 ГБ', '1080p  ·  Full HD', '1200p  ·  16:10', '1440p  ·  2K', '1600p  ·  16:10', '2160p  ·  4K')
    modes = @('Полный экран', 'В окне'); hdrNow = @('вкл', 'выкл', '?')
    hdrs = @('Выкл', 'Вкл (эксперимент)')
    frames = 'КАДРЫ'; fpscap = 'Лимит FPS в матче'
    fps = @('60  ·  как на консоли, ровнее всего', '90  ·  процессор от 6 ядер', '120  ·  процессор от 8 ядер', '144  ·  эксперимент')
    menu = 'Высокий FPS в меню и заставках'
    menuTip = 'Меню и заставки идут на полной частоте; если ПК не тянет, игра сама переходит на свои 60.'
    vsync = 'V-Sync (без разрывов кадра)'
    quality = 'ГРАФИКА'; pro = 'Режим PS4 Pro'
    proTip = 'Лучшая графика, какая есть в игре. Если игра вылетает - выключи его первым.'
    aniso = 'Анизотропка 16x'; anisoTip = 'Чётче текстуры под углом (лёд, борта). Почти не ест FPS.'
    fsr = 'Апскейл FSR'; fsrTip = 'Чётче картинка, когда игра рендерит ниже разрешения экрана.'
    sharp = 'Резкость текстур'
    sharps = @('Как в игре  ·  слабая видеокарта', 'Чуть резче  ·  рекомендуется', 'Резкая  ·  минус 5-8 FPS')
    stability = 'СТАБИЛЬНОСТЬ'
    playtime = 'Наиграно {0} ч {1} мин'
    stable = 'Стабильный режим (если часто вылетает)'
    stableTip = "Включай, если игра часто вылетает или зависает (`"device lost`", вылет на втором матче, на голах).`nЭмулятор тогда читает данные с видеокарты самым надёжным способом.`nСтоит немного FPS; если игра работает нормально - не включай."
    stableHint = "`n`nТакже включи «Стабильный режим» в лаунчере."
    gpu10 = 'Фикс GTX 10xx (без зависаний, лица могут быть чёрными)'
    gpu10No = 'Фикс GTX 10xx (только при постоянных вылетах)'
    gpu10Tip = "Для GTX 10xx (1050-1080, MX): отключает один эффект, на котором эти карты зависают`n(сжатие текстур лиц и шлемов). Без фикса игра виснет на старте и на загрузке матча.`nПобочный эффект: лица и шлемы могут быть чёрными. Другим видеокартам - только как крайняя мера."
    gpu10Warn = "Без этого фикса игра на GTX 10xx зависает на старте, на загрузке матча и тренировки.`n`nВыключай только для проверки. Выключить?"
    gpu10Other = "Этот фикс сделан для видеокарт GTX 10xx, твоей видеокарте он обычно не нужен.`n`nМожно попробовать, если игра постоянно зависает или вылетает на старте, на загрузке матча или тренировки. Лица и шлемы игроков могут быть чёрными.`n`nВключить?"
    diag = 'Диагностика (подробный лог)'; diagTip = 'Только если что-то не так: пишет подробный лог для отчёта о вылете. Немного ест FPS.'
    play = 'ИГРАТЬ'; guide = 'Гайд'; logs = 'Отчёт о вылете'
    weak = 'Пресет «Слабый ПК»'
    kbd = 'Клавиатура'; kbdTitle = 'Управление с клавиатуры'
    kbdNote = "В игру лучше играть на геймпаде (Xbox / DualShock / DualSense).`nНа клавиатуре выбери в настройках управления игры схему ГИБРИД (нужен патч 1.60): бросок, пас и силовой на кнопках."
    kbdHint = 'Нажми на клавишу в списке, затем новую клавишу. Esc - отмена. F1-F12 и Delete заняты эмулятором.'
    kbdPress = 'нажми клавишу...'; kbdSave = 'Сохранить'; kbdDefault = 'По умолчанию'; kbdCancel = 'Отмена'
    kbdSaved = 'Управление сохранено. Если игра запущена, нажми в ней F8, чтобы применить.'
    kbdNames = @('Крестик (X)', 'Кружок (O)', 'Квадрат', 'Треугольник', 'L1', 'R1', 'L2', 'R2', 'L3 (нажатие левого стика)', 'R3 (нажатие правого стика)', 'Options', 'Тачпад', 'Крестовина вверх', 'Крестовина вниз', 'Крестовина влево', 'Крестовина вправо', 'Левый стик вверх', 'Левый стик вниз', 'Левый стик влево', 'Левый стик вправо', 'Правый стик вверх', 'Правый стик вниз', 'Правый стик влево', 'Правый стик вправо')
    weakDone = "Пресет «Слабый ПК» выставлен:`n1080p (720p на картах 4 ГБ), лимит 60 FPS, PS4 Pro выкл, анизотропка выкл, резкость как в игре, меню как на консоли, стабильный режим вкл.`n`nЖми ИГРАТЬ."
    reportDone = "Отчёт о вылете сохранён на рабочий стол:`n{0}`n`nОтправь его на levspotyfy@gmail.com и в двух словах напиши, что делал, когда игра вылетела."
    reportFail = 'Не удалось создать отчёт: '
    crashAsk = "`n`nСоздать отчёт о вылете (zip на рабочем столе), чтобы отправить автору?"
    overlayWarn = "Запущено: {0}.`n`nТакие программы рисуют поверх игр и на некоторых ПК роняют эту игру при запуске или в меню. Если игра вылетает - закрой их полностью (и в трее тоже).`n`nЗапустить игру?`n`n(Для этих программ предупреждаю один раз.)"
    crashOverlay = "`n`nЕщё запущено: {0}. Если вылет повторится - закрой полностью (и в трее тоже) и попробуй снова."
    tdrAsk = "Драйвер сбросил видеокарту: один кадр считался дольше 2 секунд (лимит Windows).`n`nПоднять лимит до 10 секунд? Windows спросит права администратора, потом нужно перезагрузить ПК."
    tdrDone = "Готово. Перезагрузи ПК перед следующей игрой.`nОтменить: extras\gpu_timeout_default.reg"
    tdrPre = "Windows сбрасывает видеокарту, если один кадр считается дольше 2 секунд - это самая частая причина вылетов `"device lost`" в этой игре.`n`nПоднять лимит до 10 секунд? Windows спросит права администратора, потом нужно перезагрузить ПК.`n`n(Спрашиваю один раз. Отменить: extras\gpu_timeout_default.reg)"
    author = 'by {0}'; video = 'YouTube-канал'
    support = 'Поддержать автора'; supportTitle = 'Поддержать автора'
    supportText = 'Если сборка зашла, можно отблагодарить автора. Спасибо!'; copy = 'Копировать'; copied = 'Скопировано'; close = 'Закрыть'
    notInstalled = 'Игра не установлена - сначала запусти «Install.bat».'
    gameLine = '{0}  ·  версия {1}'
    edition = 'PC EDITION  ·  V3.2 (v0.9.3b)'
    msgNotInstalled = 'Игра не установлена. Закрой лаунчер и запусти «Install.bat».'
    msgRunning = 'Игра уже запущена.'
    msgHdr = "HDR в Windows выключен - картинка будет блёклой.`n`nВключи HDR в Windows (Win+Alt+B) и нажми «Да», или «Нет», чтобы играть без HDR."
    msgFail = 'Не удалось запустить игру: '
    tStart = 'Запуск NHL 24...'; tCompile = 'Сборка новых шейдеров: {0}  (в кэше {1})    {2}:{3:D2}'
    tLoad = 'Загрузка...  шейдеров в кэше: {0}    {1}:{2:D2}'
    tFirst = 'Первый запуск: 5-15 минут чёрного экрана - это нормально. Не закрывай игру.'
    crashTitle = 'NHL 24 PC - игра вылетела'
    fpsTitle = 'NHL 24 PC - плавность'
    fpsAdvice = "В прошлой игре FPS часто не дотягивал до лимита {0} (обычно {1} FPS). Неровные кадры ощущаются как микрофризы и задержка управления.`n`nПоставить лимит {2} FPS, чтобы игра шла ровнее?"
    crashVram = "Не хватило видеопамяти.`n`nВ лаунчере поставь разрешение 1440p или 1080p, выключи «Режим PS4 Pro» или нажми «Слабый ПК». Видеокарты на 4 ГБ игре мало: вылеты на них полностью не убрать."
    crashLost = "Драйвер видеокарты сбросил её (device lost).`n`nПонизь лимит FPS или разрешение, закрой запись и оверлеи или нажми в лаунчере «Слабый ПК»."
    crashOther = "Игра вылетела (игра {0}).`n`nЕсли вылеты повторяются, попробуй «Слабый ПК» в лаунчере."
    readme = 'README_RUS.txt'
  }
}
function L([string]$key) { return $T[$set.lang][$key] }

# ---------- form ----------
$form = New-Object Windows.Forms.Form
$form.AutoScaleMode = 'None'
$form.Text = 'NHL 24 PC  V3.2 [v0.9.3b]'
$form.ClientSize = UiSz $LayoutW $LayoutH
$form.FormBorderStyle = 'FixedSingle'
$form.MaximizeBox = $false
$form.StartPosition = 'CenterScreen'
$form.BackColor = $cBg
$form.ForeColor = $cText
$form.Font = $fBase
try { $form.Icon = [Drawing.Icon]::ExtractAssociatedIcon((Join-Path $Root $ExeName)) } catch { }
$form.Add_HandleCreated({ [NhlUi]::DarkTitle($form.Handle, $cBg) })

$tip = New-Object NhlTip
$tip.TipFont = $fSmall; $tip.Pad = (Px 10); $tip.MaxWidth = (Px 420)

function Add-Label($parent, [string]$text, $x, $y, $w = 200, $font = $fBase, $color = $cText, $h = 22) {
    $l = New-Object Windows.Forms.Label
    $l.Text = $text; $l.Location = UiPt $x $y; $l.Size = UiSz $w $h
    $l.Font = $font; $l.ForeColor = $color
    $l.BackColor = $(if ($parent -is [Windows.Forms.PictureBox]) { [Drawing.Color]::Transparent } else { $parent.BackColor })
    $l.UseMnemonic = $false
    $parent.Controls.Add($l); return $l
}
function Add-Combo($parent, $x, $y, $w = 288) {
    $c = New-Object NhlCombo
    $c.Font = $fBase; $c.BackColor = $cField; $c.ForeColor = $cText
    $c.FieldColor = $cField; $c.BorderColor = $cLine; $c.AccentColor = $cAccent; $c.TextColor = $cText; $c.MutedColor = $cMuted
    $c.Location = UiPt $x $y; $c.Width = Px $w
    $parent.Controls.Add($c); return $c
}
function Add-Check($parent, $x, $y, $w = 288, $h = 30) {
    $c = New-Object NhlToggle
    $c.Location = UiPt $x $y; $c.Size = UiSz $w $h
    $c.Font = $fBase; $c.ForeColor = $cText; $c.BackColor = $parent.BackColor
    $c.OnColor = $cAccent; $c.KnobOn = $cBg
    $parent.Controls.Add($c); return $c
}
function Add-Card($x, $y, $w, $h, $stripe = $null) {
    $p = New-Object NhlCard
    $p.Location = UiPt $x $y; $p.Size = UiSz $w $h
    $p.BackColor = $cPanel; $p.CardColor = $cPanel; $p.BorderColor = $cLine; $p.Radius = (Px 12)
    if ($stripe) { $p.StripeColor = $stripe }
    $form.Controls.Add($p)
    return $p
}
function Add-Button($parent, $x, $y, $w, $h, $font = $fBtn) {
    $b = New-Object NhlButton
    $b.Location = UiPt $x $y; $b.Size = UiSz $w $h; $b.Font = $font
    $b.BackColor = $parent.BackColor
    $b.Fill1 = $cField; $b.Fill2 = $cField
    $b.Hover1 = [NhlUi]::Mix($cField, [Drawing.Color]::White, 0.07); $b.Hover2 = $b.Hover1
    $b.Border = $cLine; $b.TextColor = $cText; $b.Radius = (Px 8)
    $parent.Controls.Add($b); return $b
}
function Set-Items($combo, [string[]]$items) {
    $i = $combo.SelectedIndex
    $combo.Items.Clear(); [void]$combo.Items.AddRange($items)
    if ($i -ge 0 -and $i -lt $items.Count) { $combo.SelectedIndex = $i }
}

# ---------- left: the game's own key art (game\sce_sys\pic1.png) fading into the background ----------
$HeroW = 384
$hw = Px $HeroW; $hh = Px $LayoutH
$header = New-Object Windows.Forms.PictureBox
$header.Location = UiPt 0 0; $header.Size = New-Object Drawing.Size($hw, $hh)
$header.SizeMode = 'Normal'; $header.BackColor = $cBg
$bmp = New-Object Drawing.Bitmap($hw, $hh)
$g = [Drawing.Graphics]::FromImage($bmp)
$g.InterpolationMode = 'HighQualityBicubic'
$g.Clear($cBg)
$art = Join-Path $Root 'game\sce_sys\pic1.png'
$artH = [int]($hh * 0.72)
$haveArt = $false
if (Test-Path -LiteralPath $art) {
    try {
        $src = [Drawing.Image]::FromFile($art)
        # cover-fit: fill the art area, crop the sides around the centre-left (where the players are)
        $k = [math]::Max($hw / $src.Width, $artH / $src.Height)
        $sw = [int]($hw / $k); $shh = [int]($artH / $k)
        $sx = [int](($src.Width - $sw) * 0.42); $sy = 0
        $g.DrawImage($src, (New-Object Drawing.Rectangle(0, 0, $hw, $artH)), (New-Object Drawing.Rectangle($sx, $sy, $sw, $shh)), 'Pixel')
        $src.Dispose(); $haveArt = $true
    } catch { }
}
if (-not $haveArt) {
    $bg = New-Object Drawing.Drawing2D.LinearGradientBrush((New-Object Drawing.Rectangle(0, 0, $hw, $artH)), $cPanel, $cBg, 90)
    $bg.WrapMode = 'TileFlipXY'
    $g.FillRectangle($bg, 0, 0, $hw, $artH)
}
# fade the bottom and the right edge into the background
$botY = [int]($artH * 0.40)
$botFade = New-Object Drawing.Drawing2D.LinearGradientBrush((New-Object Drawing.Rectangle(0, $botY, $hw, ($artH - $botY + 1))), [Drawing.Color]::FromArgb(0, $cBg), $cBg, 90)
$botFade.WrapMode = 'TileFlipXY'
$g.FillRectangle($botFade, 0, $botY, $hw, ($artH - $botY + 1))
$edge = Px 70
$rightFade = New-Object Drawing.Drawing2D.LinearGradientBrush((New-Object Drawing.Rectangle(($hw - $edge), 0, ($edge + 1), $hh)), [Drawing.Color]::FromArgb(0, $cBg), $cBg, 0)
# TileFlipXY: GDI+ otherwise wraps the gradient and paints a dark line at its first pixel column
$rightFade.WrapMode = 'TileFlipXY'
$g.FillRectangle($rightFade, ($hw - $edge), 0, $edge, $hh)
$g.Dispose()
$header.Image = $bmp
$form.Controls.Add($header)

# edition + version above the play time, on the darkened lower part of the art (the art has its own logo)
$lblEdition = Add-Label $header '' 28 368 328 $fSub $cAccent 24
$lblGame = Add-Label $header '' 28 396 328 $fSmall $cText 20
$sfo = Get-SfoValues $GameSfo

# play time + PLAY + secondary buttons (on the plain background below the art)
$lblTime = Add-Label $header '' 28 420 328 $fSmall $cMuted 20
$btnPlay = New-Object NhlButton
$btnPlay.Font = $fPlay; $btnPlay.Location = UiPt 28 448; $btnPlay.Size = UiSz 328 66
$btnPlay.BackColor = $cBg; $btnPlay.Fill1 = [NhlUi]::Mix($cRed, [Drawing.Color]::White, 0.08); $btnPlay.Fill2 = $cRedDk
$btnPlay.Hover1 = [NhlUi]::Mix($cRed, [Drawing.Color]::White, 0.22); $btnPlay.Hover2 = [NhlUi]::Mix($cRedDk, [Drawing.Color]::White, 0.12)
$btnPlay.Border = [Drawing.Color]::FromArgb(0, 0, 0, 0); $btnPlay.TextColor = [Drawing.Color]::White; $btnPlay.Radius = (Px 10); $btnPlay.Shine = $true
$form.Controls.Add($btnPlay); $form.AcceptButton = $btnPlay

$btnGuide = Add-Button $form 28 524 160 36
$btnLogs  = Add-Button $form 196 524 160 36

# ---------- right: settings cards in two columns ----------
$cA = 404; $cB = 744; $cW = 316; $iw = $cW - 32
$y0 = 56

# language switch (top right)
$lnkEn = Add-Button $form ($LayoutW - 116) 14 48 28 $fLabel
$lnkRu = Add-Button $form ($LayoutW - 64) 14 48 28 $fLabel

# DISPLAY
$pScreen = Add-Card $cA $y0 $cW 300 $cAccent
$hScreen = Add-Label $pScreen '' 18 14 200 $fHead $cAccent 22
$lRes  = Add-Label $pScreen '' 16 46 $iw $fLabel $cMuted 18; $cbRes = Add-Combo $pScreen 16 66 $iw
$lMode = Add-Label $pScreen '' 16 112 $iw $fLabel $cMuted 18; $cbWin = Add-Combo $pScreen 16 132 $iw
$lHdr  = Add-Label $pScreen '' 16 178 $iw $fLabel $cMuted 18; $cbHdr = Add-Combo $pScreen 16 198 $iw
$chkRu = Add-Check $pScreen 16 244 $iw 44
$resKeys = @('720', '1080', '1200', '1440', '1600', '2160')

# FRAME RATE
$pFps = Add-Card $cA ($y0 + 312) $cW 180 $cAccent
$hFps = Add-Label $pFps '' 18 14 160 $fHead $cAccent 22
$btnKbd = Add-Button $pFps ($cW - 16 - 120) 10 120 28 $fSmall
$lFps = Add-Label $pFps '' 16 46 $iw $fLabel $cMuted 18; $cbFps = Add-Combo $pFps 16 66 $iw
$fpsVals = @(60, 90, 120, 144)
$chkMenu = Add-Check $pFps 16 112 $iw 30
$chkVsync = Add-Check $pFps 16 142 $iw 30

# GRAPHICS
$pQ = Add-Card $cB $y0 $cW 236 $cAccent
$hQ = Add-Label $pQ '' 18 14 120 $fHead $cAccent 22
$btnWeak = Add-Button $pQ ($cW - 16 - 160) 10 160 28 $fSmall
$btnWeak.TextColor = $cWarn
$chkPro = Add-Check $pQ 16 48 $iw 30
$chkAniso = Add-Check $pQ 16 80 $iw 30
$chkFsr = Add-Check $pQ 16 112 $iw 30
$lSharp = Add-Label $pQ '' 16 150 $iw $fLabel $cMuted 18; $cbSharp = Add-Combo $pQ 16 170 $iw
$sharpKeys = @('off', 'light', 'strong')

# STABILITY
$pS = Add-Card $cB ($y0 + 248) $cW 244 $cAccent
$hS = Add-Label $pS '' 18 14 200 $fHead $cAccent 22
$chkStable = Add-Check $pS 16 46 $iw 44
$chkGpu = Add-Check $pS 16 94 $iw 44
$chkDiag = Add-Check $pS 16 142 $iw 30
# red zone protection is no longer offered: V3.1 fixes the crash it was for (hot red-zone patch)

# ---------- footer: author, channel, support ----------
$yF = 564
$foot = New-Object Windows.Forms.Panel
$foot.Location = UiPt 0 $yF; $foot.Size = UiSz $LayoutW ($LayoutH - $yF); $foot.BackColor = $cFoot
$form.Controls.Add($foot); $foot.BringToFront()
$footLine = New-Object Windows.Forms.Panel
$footLine.Location = UiPt 0 0; $footLine.Size = New-Object Drawing.Size((Px $LayoutW), [int][math]::Max(1, (Px 1))); $footLine.BackColor = $cLine
$foot.Controls.Add($footLine)
$lblAuthor = Add-Label $foot '' 28 18 150 $fLabel $cMuted 22
$lnkVideo = New-Object Windows.Forms.LinkLabel
$lnkVideo.Location = UiPt 180 18; $lnkVideo.Size = UiSz 220 22; $lnkVideo.Font = $fLabel; $lnkVideo.BackColor = $cFoot
$lnkVideo.LinkColor = $cAccent; $lnkVideo.ActiveLinkColor = $cText; $lnkVideo.VisitedLinkColor = $cAccent; $lnkVideo.LinkBehavior = 'HoverUnderline'
$foot.Controls.Add($lnkVideo)
$lnkSupport = Add-Button $foot ($LayoutW - 24 - 230) 11 230 34 $fBtn
$lnkSupport.Fill1 = [Drawing.Color]::FromArgb(40, 32, 18); $lnkSupport.Fill2 = [Drawing.Color]::FromArgb(30, 24, 14)
$lnkSupport.Hover1 = [Drawing.Color]::FromArgb(62, 48, 24); $lnkSupport.Hover2 = [Drawing.Color]::FromArgb(48, 37, 18)
$lnkSupport.Border = [NhlUi]::Mix($cGold, $cFoot, 0.45); $lnkSupport.TextColor = $cGold
# the art stays behind everything placed over it (play time, PLAY, buttons, footer)
$header.SendToBack()

# ---------- play time (the emulator keeps it in user\play_time.txt: "SERIAL h:mm:ss unixtime") ----------
function Get-PlayTimeText {
    $sec = 0
    try {
        foreach ($line in [IO.File]::ReadAllLines((Join-Path $Root 'user\play_time.txt'))) {
            if ($line -match '^\S+\s+(\d+):(\d+):(\d+)') { $sec += [int]$Matches[1] * 3600 + [int]$Matches[2] * 60 + [int]$Matches[3] }
        }
    } catch { }
    return (L 'playtime') -f [math]::Floor($sec / 3600), [math]::Floor(($sec % 3600) / 60)
}

# ---------- apply language ----------
function Set-LangButton($b, [bool]$active) {
    if ($active) { $b.Fill1 = $cField; $b.Fill2 = $cField; $b.Border = [NhlUi]::Mix($cLine, $cAccent, 0.5); $b.TextColor = $cText }
    else { $b.Fill1 = $cBg; $b.Fill2 = $cBg; $b.Border = [Drawing.Color]::FromArgb(0, 0, 0, 0); $b.TextColor = $cMuted }
    $b.Invalidate()
}
function Apply-Language {
    $hScreen.Text = L 'display'; $lRes.Text = L 'resolution'; $lMode.Text = L 'mode'; $lHdr.Text = L 'hdr'
    Set-Items $cbRes (L 'res'); Set-Items $cbWin (L 'modes')
    Set-Items $cbHdr (L 'hdrs'); $chkRu.Text = $(if ($hasUpdate) { L 'rutext' } else { L 'rutextNeed' }); $tip.SetToolTip($chkRu, (L 'rutextTip'))
    $hFps.Text = L 'frames'; $lFps.Text = L 'fpscap'; Set-Items $cbFps (L 'fps')
    $chkMenu.Text = L 'menu'; $tip.SetToolTip($chkMenu, (L 'menuTip')); $chkVsync.Text = L 'vsync'
    $hQ.Text = L 'quality'; $chkPro.Text = L 'pro'; $tip.SetToolTip($chkPro, (L 'proTip'))
    $chkAniso.Text = L 'aniso'; $tip.SetToolTip($chkAniso, (L 'anisoTip'))
    $chkFsr.Text = L 'fsr'; $tip.SetToolTip($chkFsr, (L 'fsrTip'))
    $lSharp.Text = L 'sharp'; Set-Items $cbSharp (L 'sharps')
    $hS.Text = L 'stability'
    $lblTime.Text = Get-PlayTimeText
    $chkDiag.Text = L 'diag'; $tip.SetToolTip($chkDiag, (L 'diagTip'))
    $chkStable.Text = L 'stable'; $tip.SetToolTip($chkStable, (L 'stableTip'))
    $chkGpu.Text = $(if ($pascal) { L 'gpu10' } else { L 'gpu10No' }); $tip.SetToolTip($chkGpu, (L 'gpu10Tip'))
    $btnPlay.Text = L 'play'; $btnGuide.Text = L 'guide'; $btnLogs.Text = L 'logs'; $btnWeak.Text = L 'weak'
    $btnKbd.Text = [char]0x2328 + '  ' + (L 'kbd')
    $lblEdition.Text = L 'edition'
    $lblAuthor.Text = (L 'author') -f $Author
    $lnkVideo.Text = [char]0x25B6 + '  ' + (L 'video')
    $lnkSupport.Text = [char]0x2665 + '  ' + (L 'support')
    if (-not (Test-Path -LiteralPath $Eboot)) { $lblGame.Text = L 'notInstalled'; $lblGame.ForeColor = $cWarn }
    elseif ($sfo.Count) { $lblGame.Text = (L 'gameLine') -f $sfo['TITLE_ID'], $sfo['APP_VER'] }
    $lnkEn.Text = 'EN'; $lnkRu.Text = 'RU'
    Set-LangButton $lnkEn ($set.lang -eq 'en'); Set-LangButton $lnkRu ($set.lang -eq 'ru')
    foreach ($c in @($cbRes, $cbWin, $cbHdr, $cbFps, $cbSharp)) { $c.Invalidate() }
}

# fill combos once (English), select saved values, then switch to the saved language
foreach ($pair in @(@($cbRes, 'res'), @($cbWin, 'modes'), @($cbFps, 'fps'), @($cbSharp, 'sharps'))) { [void]$pair[0].Items.AddRange($T.en[$pair[1]]) }
[void]$cbHdr.Items.AddRange(@('Off', 'On'))
# the Russian text exists only in the 1.60 update; on 1.00 it would leave the game without text
$hasUpdate = (Test-Path -LiteralPath (Join-Path $UpdateDir 'eboot.bin')) -or ($sfo.Count -and $sfo['APP_VER'] -eq '01.60')
$chkRu.Checked = $hasUpdate -and [bool]$set.ru_text
$chkRu.Enabled = $hasUpdate
# GTX 10xx fix: on by default on Pascal cards (switching it off warns); off on other cards, where it can be
# tried against constant hangs/crashes (switching it on warns about possible artifacts)
$pascal = Test-PascalGpu
$script:Gtx10Test = $env:NHLPORT_GTX10_FIX   # set by the GTX 10xx test .bat, empty otherwise
$script:isNvidia = $false
try { $script:isNvidia = [bool](@(Get-CimInstance Win32_VideoController -ErrorAction Stop) | Where-Object { $_.Name -like '*NVIDIA*' }) } catch { }
$tipGpu = $tip
$chkGpu.Checked = $(if ($pascal) { $set.gpu10_fix -ne $false } else { [bool]$set.gpu10_other })
$chkGpu.Add_CheckedChanged({
    if ($pascal -and -not $chkGpu.Checked) {
        if ((Show-Msg (L 'gpu10Warn') 'Warning' 'YesNo') -ne 'Yes') { $chkGpu.Checked = $true }
    } elseif (-not $pascal -and $chkGpu.Checked) {
        if ((Show-Msg (L 'gpu10Other') 'Warning' 'YesNo') -ne 'Yes') { $chkGpu.Checked = $false }
    }
})
if ([string]$set.resolution -eq '1800') { $set.resolution = '2160' }   # 1800p was removed in V2.2
$i = [array]::IndexOf($resKeys, [string]$set.resolution); $cbRes.SelectedIndex = $(if ($i -ge 0) { $i } else { 1 })
$cbWin.SelectedIndex = if ($set.fullscreen) { 0 } else { 1 }
$cbHdr.SelectedIndex = $(if ($set.hdr -eq 'on') { 1 } else { 0 })     # 'auto' from older versions -> off
$chkVsync.Checked = [bool]$set.vsync
$i = [array]::IndexOf($fpsVals, [int]$set.fps); $cbFps.SelectedIndex = if ($i -ge 0) { $i } else { 2 }
$chkMenu.Checked = [bool]$set.menu_full_fps
$chkPro.Checked = [bool]$set.ps4pro
$chkAniso.Checked = [bool]$set.aniso16
$chkFsr.Checked = [bool]$set.fsr
$i = [array]::IndexOf($sharpKeys, [string]$set.sharpness); $cbSharp.SelectedIndex = if ($i -ge 0) { $i } else { 1 }
$chkDiag.Checked = [bool]$set.diag
$chkStable.Checked = [bool]$set.stable
Apply-Language

$lnkEn.Add_Click({ $set.lang = 'en'; Apply-Language; try { Save-LauncherSettings $set } catch { } })
$lnkRu.Add_Click({ $set.lang = 'ru'; Apply-Language; try { Save-LauncherSettings $set } catch { } })
$lnkVideo.Add_LinkClicked({ Start-Process $ChannelUrl })

# donation details with copy buttons
$lnkSupport.Add_Click({
    $d = New-Object Windows.Forms.Form
    $d.AutoScaleMode = 'None'
    $d.Text = L 'supportTitle'; $d.FormBorderStyle = 'FixedDialog'; $d.MaximizeBox = $false; $d.MinimizeBox = $false
    $d.StartPosition = 'CenterParent'; $d.BackColor = $cBg; $d.ForeColor = $cText; $d.Font = $fBase
    $d.ClientSize = UiSz 520 224
    $d.Add_HandleCreated({ param($s, $e) [NhlUi]::DarkTitle($s.Handle, $cBg) })
    [void](Add-Label $d (L 'supportText') 24 18 472 $fBase $cText 24)
    $y = 58
    foreach ($item in $Donate) {
        [void](Add-Label $d $item[0] 24 $y 472 $fLabel $cGold 20)
        $tb = New-Object Windows.Forms.TextBox
        $tb.Text = $item[1]; $tb.ReadOnly = $true; $tb.BorderStyle = 'FixedSingle'
        $tb.BackColor = $cField; $tb.ForeColor = $cText; $tb.Font = New-UiFont @('Consolas') 14
        $tb.Location = UiPt 24 ($y + 22); $tb.Size = UiSz 340 28
        $d.Controls.Add($tb)
        $b = Add-Button $d 376 ($y + 20) 120 30 $fSmall
        $b.Text = L 'copy'; $b.Tag = $item[1]
        $b.Add_Click({ try { [Windows.Forms.Clipboard]::SetText([string]$this.Tag); $this.Text = L 'copied'; $this.Invalidate() } catch { } })
        $y += 60
    }
    $bc = Add-Button $d 376 180 120 32 $fBtn
    $bc.Text = L 'close'; $bc.Fill1 = $cRed; $bc.Fill2 = $cRedDk; $bc.Hover1 = [NhlUi]::Mix($cRed, [Drawing.Color]::White, 0.15); $bc.Hover2 = $cRed
    $bc.Border = [Drawing.Color]::FromArgb(0, 0, 0, 0); $bc.TextColor = [Drawing.Color]::White
    $bc.Add_Click({ $d.Close() }); $d.CancelButton = $bc
    [void]$d.ShowDialog($form)
})

# overlay programs that hook into games (they crash the emulator on some PCs): process -> name
function Get-RunningOverlays {
    $known = [ordered]@{ RTSS = 'RivaTuner / MSI Afterburner'; obs64 = 'OBS'; obs32 = 'OBS'; Overwolf = 'Overwolf'; bdcam = 'Bandicam'; fraps = 'Fraps' }
    $found = @()
    foreach ($k in $known.Keys) {
        if ((Get-Process -Name $k -ErrorAction SilentlyContinue) -and $found -notcontains $known[$k]) { $found += $known[$k] }
    }
    return ($found -join ', ')
}

function Show-Msg([string]$text, [string]$icon = 'Information', [string]$buttons = 'OK') {
    return [Windows.Forms.MessageBox]::Show($form, $text, 'NHL 24 PC', $buttons, $icon)
}

$btnGuide.Add_Click({
    $g = Join-Path $Root (L 'readme')
    if (Test-Path -LiteralPath $g) { Start-Process notepad.exe -ArgumentList ('"' + $g + '"') }
})
# One zip on the Desktop with everything needed to look into a crash: emulator logs, settings,
# hardware summary and the Windows crash / driver-reset events. No saves or game files.
function New-CrashReport([int]$exitCode = 0) {
    $stamp = Get-Date -Format 'yyyyMMdd_HHmm'
    $tmp = Join-Path $env:TEMP ('nhl24_report_' + $stamp)
    if (Test-Path -LiteralPath $tmp) { Remove-Item -LiteralPath $tmp -Recurse -Force }
    New-Item -ItemType Directory -Path $tmp | Out-Null
    $files = @('user\log\shad_log.txt', 'user\log\nhl24_diag.log', 'user\log\nhl24_threads.csv', 'user\config.json',
               'user\launcher_settings.json', 'user\eboot_offsets.json')
    foreach ($f in $files) {
        $src = Join-Path $Root $f
        if (-not (Test-Path -LiteralPath $src)) { continue }
        try {   # the emulator may still hold the file open
            $in = [IO.File]::Open($src, 'Open', 'Read', 'ReadWrite')
            try { $out = [IO.File]::Create((Join-Path $tmp (Split-Path -Leaf $src))); try { $in.CopyTo($out) } finally { $out.Close() } }
            finally { $in.Close() }
        } catch { }
    }
    Get-ChildItem -LiteralPath $Root -Filter '*.dmp' -Recurse -Depth 2 -ErrorAction SilentlyContinue |
        Where-Object { $_.LastWriteTime -gt (Get-Date).AddDays(-2) } | Select-Object -First 2 |
        ForEach-Object { Copy-Item -LiteralPath $_.FullName $tmp -ErrorAction SilentlyContinue }

    $info = New-Object Collections.Generic.List[string]
    $info.Add('NHL 24 PC crash report  ' + (Get-Date -Format 'yyyy-MM-dd HH:mm'))
    $info.Add('Exit code: ' + $exitCode)
    try { $info.Add('Game: ' + $sfo['TITLE_ID'] + ' v' + $sfo['APP_VER']) } catch { }
    try { $exe = Get-Item -LiteralPath (Join-Path $Root $ExeName); $info.Add('Emulator: ' + $exe.Name + ' ' + $exe.LastWriteTime.ToString('yyyy-MM-dd HH:mm') + ' ' + $exe.Length) } catch { }
    try { $os = Get-CimInstance Win32_OperatingSystem; $info.Add('Windows: ' + $os.Caption + ' ' + $os.Version + '  RAM ' + [math]::Round($os.TotalVisibleMemorySize / 1MB, 1) + ' GB') } catch { }
    try { foreach ($c in Get-CimInstance Win32_Processor) { $info.Add('CPU: ' + $c.Name.Trim() + '  cores ' + $c.NumberOfCores + ' / threads ' + $c.NumberOfLogicalProcessors) } } catch { }
    try { foreach ($g in Get-CimInstance Win32_VideoController) { $info.Add('GPU: ' + $g.Name + '  driver ' + $g.DriverVersion) } } catch { }
    $info.Add('VRAM: ' + (Get-VramGB) + ' GB')
    try { $sz = Get-ScreenSize; $info.Add('Screen: ' + $sz[0] + 'x' + $sz[1] + '  Windows HDR ' + (Get-WindowsHdr)) } catch { }
    try { $k = Get-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Control\GraphicsDrivers' -ErrorAction Stop; $info.Add('TdrDelay: ' + $k.TdrDelay) } catch { }
    $info.Add('Install path: ' + $Root)
    $info.Add('')
    $info.Add('--- Windows events (last 3 days) ---')
    try {
        Get-WinEvent -FilterHashtable @{ LogName = 'Application'; Id = 1000, 1001, 1002; StartTime = (Get-Date).AddDays(-3) } -MaxEvents 200 -ErrorAction Stop |
            Where-Object { $_.Message -match 'nhl24' } | Select-Object -First 6 |
            ForEach-Object { $info.Add('[' + $_.TimeCreated + '] Application ' + $_.Id); $info.Add($_.Message); $info.Add('') }
    } catch { }
    try {
        Get-WinEvent -FilterHashtable @{ LogName = 'System'; Id = 4101, 13, 153; StartTime = (Get-Date).AddDays(-3) } -MaxEvents 20 -ErrorAction Stop |
            ForEach-Object { $info.Add('[' + $_.TimeCreated + '] System ' + $_.Id + ' ' + $_.ProviderName + ': ' + ($_.Message -replace '\s+', ' ')) }
    } catch { }
    [IO.File]::WriteAllLines((Join-Path $tmp 'sysinfo.txt'), $info)

    $zip = Join-Path ([Environment]::GetFolderPath('Desktop')) ('NHL24_crash_report_' + $stamp + '.zip')
    if (Test-Path -LiteralPath $zip) { Remove-Item -LiteralPath $zip -Force }
    Compress-Archive -Path (Join-Path $tmp '*') -DestinationPath $zip
    Remove-Item -LiteralPath $tmp -Recurse -Force -ErrorAction SilentlyContinue
    return $zip
}

function Invoke-CrashReport([int]$exitCode = 0) {
    try {
        $zip = New-CrashReport $exitCode
        Start-Process explorer.exe -ArgumentList ('/select,"' + $zip + '"')
        [void][Windows.Forms.MessageBox]::Show(((L 'reportDone') -f $zip), 'NHL 24 PC', 'OK', 'Information')
    } catch {
        [void][Windows.Forms.MessageBox]::Show(((L 'reportFail') + $_.Exception.Message), 'NHL 24 PC', 'OK', 'Error')
    }
}

# Windows resets the GPU when one frame takes longer than 2 s (TDR). The emulator's first frames
# with new shaders can take that long on slower cards; 10 s avoids the reset.
function Test-TdrRaised {
    try { return ([int](Get-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Control\GraphicsDrivers' -ErrorAction Stop).TdrDelay -ge 10) } catch { return $false }
}
function Set-TdrDelay {
    $k = 'HKLM\SYSTEM\CurrentControlSet\Control\GraphicsDrivers'
    $cmd = "reg add `"$k`" /v TdrDelay /t REG_DWORD /d 10 /f & reg add `"$k`" /v TdrDdiDelay /t REG_DWORD /d 20 /f"
    try {
        $p = Start-Process cmd.exe -ArgumentList ('/c ' + $cmd) -Verb RunAs -WindowStyle Hidden -Wait -PassThru
        if ($p.ExitCode -eq 0 -and (Test-TdrRaised)) { [void][Windows.Forms.MessageBox]::Show((L 'tdrDone'), 'NHL 24 PC', 'OK', 'Information') }
    } catch { }   # the user declined the administrator prompt
}

$btnLogs.Add_Click({ Invoke-CrashReport })


# ---------- keyboard controls (user\input_config\default.ini, "# Keyboard bindings" section) ----------
$KbdActions = @('cross', 'circle', 'square', 'triangle', 'l1', 'r1', 'l2', 'r2', 'l3', 'r3', 'options', 'touchpad_center',
                'pad_up', 'pad_down', 'pad_left', 'pad_right',
                'axis_left_y_minus', 'axis_left_y_plus', 'axis_left_x_minus', 'axis_left_x_plus',
                'axis_right_y_minus', 'axis_right_y_plus', 'axis_right_x_minus', 'axis_right_x_plus')
$KbdDefaults = @{ cross = 'n'; circle = 'b'; square = 'v'; triangle = 'c'; l1 = 'q'; r1 = 'u'; l2 = 'e'; r2 = 'o'; l3 = 'x'; r3 = 'm'
                  options = 'enter'; touchpad_center = 'space'; pad_up = 'up'; pad_down = 'down'; pad_left = 'left'; pad_right = 'right'
                  axis_left_y_minus = 'w'; axis_left_y_plus = 's'; axis_left_x_minus = 'a'; axis_left_x_plus = 'd'
                  axis_right_y_minus = 'i'; axis_right_y_plus = 'k'; axis_right_x_minus = 'j'; axis_right_x_plus = 'l' }
$KbdIni = Join-Path $Root 'user\input_config\default.ini'

if (-not ('NhlKeyState' -as [type])) {
    Add-Type -TypeDefinition 'public static class NhlKeyState { [System.Runtime.InteropServices.DllImport("user32.dll")] public static extern short GetKeyState(int vk); public static bool Down(int vk) { return (GetKeyState(vk) & 0x8000) != 0; } }'
}

# Windows key -> shadPS4 key name (input_handler.h), or $null if not supported / reserved.
function ConvertTo-KeyName([Windows.Forms.Keys]$k) {
    $c = [int]$k
    if ($c -ge 65 -and $c -le 90) { return ([char]($c + 32)).ToString() }                 # A-Z
    if ($c -ge 48 -and $c -le 57) { return ([char]$c).ToString() }                        # 0-9
    if ($c -ge 96 -and $c -le 105) { return 'kp' + ($c - 96) }                            # numpad 0-9
    switch ($k) {
        'Space' { return 'space' }      'Return' { return 'enter' }   'Back' { return 'backspace' }
        'Tab' { return 'tab' }          'Up' { return 'up' }          'Down' { return 'down' }
        'Left' { return 'left' }        'Right' { return 'right' }    'Insert' { return 'insert' }
        'Home' { return 'home' }        'End' { return 'end' }        'PageUp' { return 'pgup' }
        'Next' { return 'pgdown' }      'Capital' { return 'capslock' }
        'Add' { return 'kpplus' }       'Subtract' { return 'kpminus' } 'Multiply' { return 'kpasterisk' }
        'Divide' { return 'kpslash' }   'Decimal' { return 'kpperiod' }
        'Oemcomma' { return 'comma' }   'OemPeriod' { return 'period' } 'OemQuestion' { return 'slash' }
        'OemSemicolon' { return 'semicolon' } 'OemQuotes' { return 'apostrophe' } 'OemOpenBrackets' { return 'lbracket' }
        'OemCloseBrackets' { return 'rbracket' } 'OemPipe' { return 'backslash' } 'OemBackslash' { return 'backslash' }
        'OemMinus' { return 'minus' }   'Oemplus' { return 'equals' }  'Oemtilde' { return 'grave' }
        'ShiftKey' { if ([NhlKeyState]::Down(0xA1)) { return 'rshift' } else { return 'lshift' } }
        'ControlKey' { if ([NhlKeyState]::Down(0xA3)) { return 'rctrl' } else { return 'lctrl' } }
        'Menu' { if ([NhlKeyState]::Down(0xA5)) { return 'ralt' } else { return 'lalt' } }
    }
    return $null
}

function Read-KbdBindings {
    $b = @{}; foreach ($a in $KbdActions) { $b[$a] = $KbdDefaults[$a] }
    if (Test-Path -LiteralPath $KbdIni) {
        $inKbd = $false
        foreach ($line in [IO.File]::ReadAllLines($KbdIni)) {
            if ($line -match '^\s*#.*Keyboard') { $inKbd = $true; continue }
            if ($line -match '^\s*#.*Controller') { $inKbd = $false; continue }
            if ($inKbd -and $line -match '^\s*([a-z0-9_]+)\s*=\s*([^#]+?)\s*$' -and $b.Contains($Matches[1])) { $b[$Matches[1]] = $Matches[2] }
        }
    }
    return $b
}

function Save-KbdBindings($b) {
    $lines = if (Test-Path -LiteralPath $KbdIni) { [Collections.Generic.List[string]]([IO.File]::ReadAllLines($KbdIni)) } else { [Collections.Generic.List[string]]@('# Keyboard bindings', '', '# Controller bindings') }
    $done = @{}; $inKbd = $false; $kbdEnd = -1
    for ($i = 0; $i -lt $lines.Count; $i++) {
        $line = $lines[$i]
        if ($line -match '^\s*#.*Keyboard') { $inKbd = $true; $kbdEnd = $i + 1; continue }
        if ($line -match '^\s*#.*Controller') { $inKbd = $false; continue }
        if ($inKbd -and $line -match '^\s*([a-z0-9_]+)\s*=' -and $b.Contains($Matches[1])) {
            $lines[$i] = $Matches[1] + ' = ' + $b[$Matches[1]]; $done[$Matches[1]] = $true; $kbdEnd = $i + 1
        }
    }
    if ($kbdEnd -lt 0) { $lines.Insert(0, '# Keyboard bindings'); $kbdEnd = 1 }
    foreach ($a in $KbdActions) { if (-not $done[$a]) { $lines.Insert($kbdEnd, ($a + ' = ' + $b[$a])); $kbdEnd++ } }
    New-Item -ItemType Directory -Path (Split-Path -Parent $KbdIni) -Force | Out-Null
    [IO.File]::WriteAllLines($KbdIni, $lines, (New-Object Text.UTF8Encoding $false))
}

function Show-KeyboardDialog {
    $b = Read-KbdBindings
    $names = L 'kbdNames'
    $d = New-Object Windows.Forms.Form
    $d.AutoScaleMode = 'None'
    $d.Add_HandleCreated({ param($s, $e) [NhlUi]::DarkTitle($s.Handle, $cBg) })
    $d.Text = L 'kbdTitle'; $d.FormBorderStyle = 'FixedDialog'; $d.MaximizeBox = $false; $d.MinimizeBox = $false
    $d.StartPosition = 'CenterParent'; $d.BackColor = $cBg; $d.ForeColor = $cText; $d.Font = $fBase; $d.KeyPreview = $true
    $rows = $KbdActions.Count; $half = [math]::Ceiling($rows / 2)
    $d.ClientSize = UiSz 700 (150 + $half * 30 + 50)
    $note = Add-Label $d (L 'kbdNote') 16 12 668 $fBase $cWarn 60
    [void](Add-Label $d (L 'kbdHint') 16 78 668 $fSmall $cMuted 34)
    $script:kbdWait = $null
    $btns = @{}
    for ($i = 0; $i -lt $rows; $i++) {
        $a = $KbdActions[$i]
        $col = [int][math]::Floor($i / $half); $row = $i % $half
        $x = 16 + $col * 340; $y = 120 + $row * 30
        [void](Add-Label $d $names[$i] $x ($y + 3) 190 $fSmall $cText)
        $kb = Add-Button $d ($x + 194) $y 130 26 $fSmall
        $kb.TextColor = $cAccent; $kb.Radius = (Px 6)
        $kb.TabStop = $false; $kb.Text = $b[$a].ToUpper(); $kb.Tag = $a
        $kb.Add_Click({ param($sender, $e)
            if ($script:kbdWait) { $script:kbdWait.Text = $script:kbdB[$script:kbdWait.Tag].ToUpper(); $script:kbdWait.Invalidate() }
            $script:kbdWait = $sender; $sender.Text = L 'kbdPress'; $sender.Invalidate(); $script:kbdDlg.ActiveControl = $null })
        $btns[$a] = $kb
    }
    $script:kbdB = $b; $script:kbdBtns = $btns; $script:kbdDlg = $d
    $d.Add_KeyDown({ param($sender, $e)
        if (-not $script:kbdWait) { return }
        $e.Handled = $true; $e.SuppressKeyPress = $true
        $act = $script:kbdWait.Tag
        if ($e.KeyCode -eq 'Escape') { $script:kbdWait.Text = $script:kbdB[$act].ToUpper(); $script:kbdWait = $null; return }
        if (($e.KeyCode -ge 'F1' -and $e.KeyCode -le 'F12') -or $e.KeyCode -eq 'Delete') { [Media.SystemSounds]::Beep.Play(); return }
        $name = ConvertTo-KeyName $e.KeyCode
        if (-not $name) { [Media.SystemSounds]::Beep.Play(); return }
        # a key can drive only one button: the action that had it takes the old key of this one
        foreach ($other in @($script:kbdB.Keys)) {
            if ($other -ne $act -and $script:kbdB[$other] -eq $name) { $script:kbdB[$other] = $script:kbdB[$act]; $script:kbdBtns[$other].Text = $script:kbdB[$other].ToUpper() }
        }
        $script:kbdB[$act] = $name; $script:kbdWait.Text = $name.ToUpper(); $script:kbdWait = $null
    })
    $yb = 150 + $half * 30 + 50 - 44
    $bSave = Add-Button $d 16 $yb 150 32; $bSave.Text = L 'kbdSave'
    $bDef = Add-Button $d 176 $yb 150 32; $bDef.Text = L 'kbdDefault'
    $bCan = Add-Button $d 534 $yb 150 32; $bCan.Text = L 'kbdCancel'
    foreach ($x in @($bSave, $bDef, $bCan)) { $x.TabStop = $false }
    $bSave.Fill1 = $cRed; $bSave.Fill2 = $cRedDk; $bSave.Hover1 = [NhlUi]::Mix($cRed, [Drawing.Color]::White, 0.15); $bSave.Hover2 = $cRed
    $bSave.Border = [Drawing.Color]::FromArgb(0, 0, 0, 0); $bSave.TextColor = [Drawing.Color]::White
    $bSave.Add_Click({
        try { Save-KbdBindings $script:kbdB; [void][Windows.Forms.MessageBox]::Show((L 'kbdSaved'), 'NHL 24 PC', 'OK', 'Information'); $script:kbdDlg.Close() }
        catch { [void][Windows.Forms.MessageBox]::Show($_.Exception.Message, 'NHL 24 PC', 'OK', 'Error') } })
    $bDef.Add_Click({
        foreach ($a in $KbdActions) { $script:kbdB[$a] = $KbdDefaults[$a]; $script:kbdBtns[$a].Text = $KbdDefaults[$a].ToUpper() }
        $script:kbdWait = $null })
    $bCan.Add_Click({ $script:kbdDlg.Close() })
    [void]$d.ShowDialog($form)
}
$btnKbd.Add_Click({ Show-KeyboardDialog })

$btnWeak.Add_Click({
    $v = Get-VramGB; $cbRes.SelectedIndex = $(if ($v -gt 0 -and $v -le 4) { 0 } else { 1 }); $cbFps.SelectedIndex = 0; $chkMenu.Checked = $false
    $chkPro.Checked = $false; $chkAniso.Checked = $false; $cbSharp.SelectedIndex = 0
    $chkDiag.Checked = $false; $chkStable.Checked = $true
    [void](Show-Msg (L 'weakDone'))
})

$btnPlay.Add_Click({
    try {
        if (-not (Test-Path -LiteralPath $Eboot)) { [void](Show-Msg (L 'msgNotInstalled') 'Warning'); return }
        if (Test-GameRunning) { [void](Show-Msg (L 'msgRunning') 'Warning'); return }

        $set.resolution    = $resKeys[$cbRes.SelectedIndex]
        $set.fullscreen    = ($cbWin.SelectedIndex -eq 0)
        $set.hdr           = @('off', 'on')[$cbHdr.SelectedIndex]
        $set.vsync         = $chkVsync.Checked
        $set.fps           = $fpsVals[$cbFps.SelectedIndex]
        $set.menu_full_fps = $chkMenu.Checked
        $set.ps4pro        = $chkPro.Checked
        $set.aniso16       = $chkAniso.Checked
        $set.fsr           = $chkFsr.Checked
        $set.sharpness     = $sharpKeys[$cbSharp.SelectedIndex]
        $set.diag          = $chkDiag.Checked
        $set.stable        = $chkStable.Checked
        $set.redzone       = $false
        $set.ru_text       = $chkRu.Checked
        if ($pascal) { $set.gpu10_fix = $chkGpu.Checked } else { $set.gpu10_other = $chkGpu.Checked }
        # GPU timeout: offered once before the first game (updating over an old folder skips the installer step)
        if (-not $set.tdr_asked -and -not (Test-TdrRaised)) {
            $set.tdr_asked = $true; Save-LauncherSettings $set
            if ((Show-Msg (L 'tdrPre') 'Question' 'YesNo') -eq 'Yes') { Set-TdrDelay; if (Test-TdrRaised) { return } }
        }
        Save-LauncherSettings $set

        # overlays: warn once per set of running programs (they are not turned off)
        $ovl = ''; try { $ovl = Get-RunningOverlays } catch { }
        if ($ovl -and $ovl -ne [string]$set.overlay_warned) {
            if ((Show-Msg ((L 'overlayWarn') -f $ovl) 'Warning' 'YesNo') -ne 'Yes') { return }
            $set.overlay_warned = $ovl; Save-LauncherSettings $set
        }

        # HDR must match Windows HDR, otherwise the picture is washed out / too dark.
        $hdrOn = $set.hdr -eq 'on'
        if ($set.hdr -eq 'on' -and $winHdr -eq 0) {
            $a = Show-Msg (L 'msgHdr') 'Warning' 'YesNoCancel'
            if ($a -eq 'Cancel') { return }
            if ($a -eq 'No') { $hdrOn = $false }
        }

        # eboot.bin: resolution + dynamic resolution off
        if ((Get-RenderRes) -ne $set.resolution) { Set-RenderRes $set.resolution }
        if ((Get-DrsState) -ne 'off') { [void](Disable-Drs) }
        # Russian text: hidden in the game, it takes the place of English (see Set-RussianText)
        try { Set-RussianText ($hasUpdate -and [bool]$set.ru_text) } catch { }
        # freeze before the opening face-off; setup patches the base game, a game update brings
        # its own eboot.bin that needs the same fix (cheap check, done once per install)
        $ffMark = Join-Path $Root ('user\freezefix_' + (Get-Item -LiteralPath $Eboot).Length + '.ok')
        if (-not (Test-Path -LiteralPath $ffMark)) {
            try { [void](Invoke-FreezeFix); [IO.File]::WriteAllText($ffMark, 'ok') } catch { }
        }

        # emulator config (written while the game is closed - it rewrites the file on exit)
        $sz = Get-ScreenSize
        $rw, $rh = $ResModes[$set.resolution]
        # Window size = the windowed size. Fullscreen sizes itself to the display anyway, and this is the
        # size F11 drops back to (it used to be the full screen size, so F11 only flickered).
        $ww = [math]::Min($rw, [int]($sz[0] * 0.85)); $wh = [int]($ww * $rh / $rw)
        if ($wh -gt [int]($sz[1] * 0.85)) { $wh = [int]($sz[1] * 0.85); $ww = [int]($wh * $rw / $rh) }
        Set-ConfigValues @{
            hdr_allowed = $hdrOn; vblank_frequency = [int]$set.fps; neo_mode = [bool]$set.ps4pro
            full_screen = [bool]$set.fullscreen; window_width = [int]$ww; window_height = [int]$wh
            extra_dmem_in_mbytes = $(if ($set.resolution -in '720', '1080', '1200') { 0 } else { 3500 })
            readbacks_mode = 1; present_mode = $(if ($set.vsync) { 'Fifo' } else { 'Immediate' }); show_fps_counter = $false; show_splash = $true; redzone_patches = [bool]$set.redzone
            fsr_enabled = [bool]$set.fsr; rcas_enabled = [bool]$set.fsr
        }

        # per-launch emulator switches
        $env:DISABLE_VULKAN_RESHADE_LAYER_1 = '1'
        $env:NHLPORT_FORCE_ANISO = $(if ($set.aniso16) { '16' } else { '0' })
        $env:NHLPORT_LOD_BIAS = switch ($set.sharpness) { 'off' { '0' } 'strong' { '-0.25' } default { '-0.1' } }
        # 2 = auto: full rate in menus / cutscenes while the PC keeps up, the game's own 30/60
        # where it cannot (otherwise frames alternate 8/25/33 ms and the menu feels laggy)
        $env:NHLPORT_IGNORE_FLIP_RATE = $(if ($set.menu_full_fps) { '2' } else { '0' })
        # The GPU image pool keeps up to 1 GB of render targets for reuse (+FPS); on cards with
        # less than 10 GB that memory is needed by the game itself, so the pool is switched off.
        $vram = Get-VramGB
        if ($vram -gt 0 -and $vram -lt 10) { $env:NHLPORT_IMAGE_POOL = '0' } else { Remove-Item Env:NHLPORT_IMAGE_POOL -ErrorAction SilentlyContinue }
        # On 8 GB or smaller GPUs (live Vulkan budget drops to ~5.5 GB with background apps),
        # trigger V3.2 texture-cache eviction earlier and ensure pageable device-local VRAM is on.
        if ($vram -gt 0 -and $vram -le 8) { $env:NHLPORT_VRAM_BUDGET_MB = '4800' } else { Remove-Item Env:NHLPORT_VRAM_BUDGET_MB -ErrorAction SilentlyContinue }
        $env:NHLPORT_VRAM_PAGING = '1'
        if ($set.diag) { $env:NHLPORT_DIAG = '1' } else { Remove-Item Env:NHLPORT_DIAG -ErrorAction SilentlyContinue }
        # Stable mode: GPU readbacks wait on the graphics queue instead of a second transfer queue
        # (several device-lost reports ended in a stuck transfer-queue readback)
        if ($set.stable) { $env:NHLPORT_READBACK_DRAIN = '1' } else { Remove-Item Env:NHLPORT_READBACK_DRAIN -ErrorAction SilentlyContinue }
        # Diagnostics on NVIDIA: GPU checkpoints, so a device lost names the draw / shader the GPU hung on
        if ($set.diag -and $script:isNvidia) { $env:NHLPORT_GPU_CHECKPOINTS = '1' } else { Remove-Item Env:NHLPORT_GPU_CHECKPOINTS -ErrorAction SilentlyContinue }
        # GTX 10xx fix: on Pascal the emulator skips the hanging face/helmet texture compressor by itself
        # (NHLPORT_GTX10_FIX = skip, its default there); 'off' turns that off, 'skip' forces it on other GPUs
        Remove-Item Env:NHLPORT_SKIP_CS -ErrorAction SilentlyContinue
        # A test mode set from outside (Play NHL 24 (GTX10 test).bat) wins while the box is on.
        if ($script:Gtx10Test -and (($pascal -and $set.gpu10_fix) -or (-not $pascal -and $set.gpu10_other))) { $env:NHLPORT_GTX10_FIX = $script:Gtx10Test }
        elseif ($pascal -and -not $set.gpu10_fix) { $env:NHLPORT_GTX10_FIX = 'off' }
        elseif (-not $pascal -and $set.gpu10_other) { $env:NHLPORT_GTX10_FIX = 'skip' }
        else { Remove-Item Env:NHLPORT_GTX10_FIX -ErrorAction SilentlyContinue }

        $script:GameProc = Start-Process -FilePath (Join-Path $Root $ExeName) -WorkingDirectory $Root -PassThru
        $null = $script:GameProc.Handle   # keep the handle so ExitCode is available later
        try { $script:GameProc.PriorityClass = 'AboveNormal' } catch { }   # ahead of browsers / Discord in the CPU queue
        $form.Close()
    } catch {
        [void](Show-Msg ((L 'msgFail') + $_.Exception.Message) 'Error')
    }
})

[void]$form.ShowDialog()

# ---------- startup status: small always-on-top note while the game starts / compiles shaders ----------
# Never takes focus from the game. Counts the emulator's translated shaders in user\cache\<title id>
# and closes itself once no new shaders appeared for a while (or when the game exits).
if ($script:GameProc) {
    if (-not ('NhlToast' -as [type])) {
        Add-Type -ReferencedAssemblies System.Windows.Forms, System.Drawing -TypeDefinition @"
public class NhlToast : System.Windows.Forms.Form {
    protected override bool ShowWithoutActivation { get { return true; } }
    protected override System.Windows.Forms.CreateParams CreateParams {
        get { var cp = base.CreateParams; cp.ExStyle |= 0x08000000 | 0x00000008 | 0x00000080; return cp; }  // NOACTIVATE | TOPMOST | TOOLWINDOW
    }
}
"@
    }
    $tid = if ($sfo.Count -and $sfo['TITLE_ID']) { $sfo['TITLE_ID'] } else { 'CUSA37934' }
    $cacheDir = Join-Path $Root ('user\cache\' + $tid)
    function Get-ShaderCount { if (Test-Path -LiteralPath $cacheDir) { return [IO.Directory]::GetFiles($cacheDir, '*.spv').Length } else { return 0 } }

    $t = New-Object NhlToast
    $t.FormBorderStyle = 'None'; $t.StartPosition = 'Manual'; $t.ShowInTaskbar = $false; $t.TopMost = $true
    $t.AutoScaleMode = 'None'
    $t.BackColor = $cPanel; $t.ForeColor = $cText; $t.Size = UiSz 540 96; $t.Opacity = 0.95
    $wa = [Windows.Forms.Screen]::PrimaryScreen.WorkingArea
    $t.Location = New-Object Drawing.Point(($wa.Left + [int](($wa.Width - $t.Width) / 2)), ($wa.Bottom - (Px 140)))
    $stripe = New-Object Windows.Forms.Panel
    $stripe.Location = UiPt 0 0; $stripe.Size = UiSz 4 96; $stripe.BackColor = $cRed
    $t.Controls.Add($stripe)
    $l1 = Add-Label $t (L 'tStart') 16 10 500 $fHead $cAccent
    $l2 = Add-Label $t '' 16 38 510 $fBase $cText
    $l3 = Add-Label $t '' 16 64 520 $fSmall $cMuted

    $script:st = @{ start = Get-Date; first = (Get-ShaderCount); last = (Get-ShaderCount); lastChange = Get-Date }
    $timer = New-Object Windows.Forms.Timer
    $timer.Interval = 1000
    $timer.Add_Tick({
        $now = Get-Date
        $el = ($now - $script:st.start).TotalSeconds
        if ($script:GameProc.HasExited) { $timer.Stop(); $t.Close(); return }
        $n = Get-ShaderCount
        if ($n -ne $script:st.last) { $script:st.last = $n; $script:st.lastChange = $now }
        $new = $n - $script:st.first
        $mm = [int][math]::Floor($el / 60); $ss = [int]($el % 60)
        if ($new -gt 0) {
            $l2.Text = (L 'tCompile') -f $new, $n, $mm, $ss
            $l3.Text = L 'tFirst'
        } else {
            $l2.Text = (L 'tLoad') -f $n, $mm, $ss
        }
        $idle = ($now - $script:st.lastChange).TotalSeconds
        if (($el -gt 20 -and $idle -gt 45) -or $el -gt 1800) { $timer.Stop(); $t.Close() }
    })
    $t.Add_Click({ $timer.Stop(); $t.Close() })
    foreach ($c in @($l1, $l2, $l3)) { $c.Add_Click({ $timer.Stop(); $t.Close() }) }
    $timer.Start()
    [Windows.Forms.Application]::Run($t)

    # ---------- after the game: if it crashed, say why (from the end of the emulator log) ----------
    $script:GameProc.WaitForExit()
    $code = 0; try { $code = [int]$script:GameProc.ExitCode } catch { }
    $tail = ''
    $log = Join-Path $Root 'user\log\shad_log.txt'
    try {
        $fs = [IO.File]::Open($log, 'Open', 'Read', 'ReadWrite')
        try { $n = [int][math]::Min($fs.Length, 65536); $fs.Position = $fs.Length - $n; $buf = New-Object byte[] $n; [void]$fs.Read($buf, 0, $n); $tail = [Text.Encoding]::UTF8.GetString($buf) }
        finally { $fs.Close() }
    } catch { }
    $end = if ($tail.Length -gt 4000) { $tail.Substring($tail.Length - 4000) } else { $tail }   # only a fatal error ends the log
    $critical = $end -match '<Critical>'
    if ($code -ne 0 -or $critical) {
        $msg = $null
        if ($end -match 'OutOfDeviceMemory|OutOfHostMemory') { $msg = L 'crashVram' }
        elseif ($end -match 'Device lost|DeviceLost|ErrorDeviceLost') { $msg = L 'crashLost' }
        else { $msg = (L 'crashOther') -f $tid }
        if (-not $set.stable -and $end -notmatch 'OutOfDeviceMemory|OutOfHostMemory') { $msg += L 'stableHint' }
        $ovl = ''; try { $ovl = Get-RunningOverlays } catch { }
        if ($ovl) { $msg += (L 'crashOverlay') -f $ovl }
        $lost = $end -match 'Device lost|DeviceLost|ErrorDeviceLost'
        if ($lost -and -not (Test-TdrRaised)) {
            [void][Windows.Forms.MessageBox]::Show($msg, (L 'crashTitle'), 'OK', 'Warning')
            if ([Windows.Forms.MessageBox]::Show((L 'tdrAsk'), (L 'crashTitle'), 'YesNo', 'Question') -eq 'Yes') { Set-TdrDelay }
            if ([Windows.Forms.MessageBox]::Show(((L 'crashAsk').Trim()), (L 'crashTitle'), 'YesNo', 'Question') -eq 'Yes') { Invoke-CrashReport $code }
        } elseif ([Windows.Forms.MessageBox]::Show(($msg + (L 'crashAsk')), (L 'crashTitle'), 'YesNo', 'Warning') -eq 'Yes') {
            Invoke-CrashReport $code
        }
    }

    # ---------- frame pacing: if the PC could not hold the cap, offer a lower one ----------
    # The emulator logs "frame stats: N fps" every 5 s. If FPS was often well below the cap, frames
    # alternate between one and two vblanks (8 / 16 ms at 120 Hz), which reads as stutter and lag.
    $cap = [int]$set.fps
    if ($cap -gt 60) {
        try {
            $fs = [IO.File]::Open($log, 'Open', 'Read', 'ReadWrite')
            try { $n = [int][math]::Min($fs.Length, 4MB); $fs.Position = $fs.Length - $n; $buf = New-Object byte[] $n; [void]$fs.Read($buf, 0, $n); $big = [Text.Encoding]::UTF8.GetString($buf) }
            finally { $fs.Close() }
            $vals = @([regex]::Matches($big, 'frame stats: ([0-9.]+) fps') | ForEach-Object { [double]$_.Groups[1].Value } | Where-Object { $_ -gt 20 })
            if ($vals.Count -ge 24) {                                  # at least ~2 minutes of play
                $low = @($vals | Where-Object { $_ -lt $cap * 0.85 }).Count
                $sorted = $vals | Sort-Object
                $median = [int]$sorted[[int]($sorted.Count / 2)]
                $lowPart = @($sorted | Where-Object { $_ -lt $cap * 0.85 })
                $typical = if ($lowPart.Count) { [int]$lowPart[[int]($lowPart.Count / 2)] } else { $median }
                if ($low / $vals.Count -ge 0.35) {
                    $new = if ($cap -gt 90 -and $typical -ge 85) { 90 } else { 60 }
                    $a = [Windows.Forms.MessageBox]::Show(((L 'fpsAdvice') -f $cap, $typical, $new), (L 'fpsTitle'), 'YesNo', 'Question')
                    if ($a -eq 'Yes') { $set.fps = $new; Save-LauncherSettings $set }
                }
            }
        } catch { }
    }
}
