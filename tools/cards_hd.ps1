# Draws, at 1920x1080, the word cards STATE, OF, THE and ART for a 16:9 screen, with any letters the 4:3 originals cut off at the sides
# completed. Coordinates are the originals' pixels (352x283); x runs from -58.7 to 410.7 across the wide screen.
Add-Type -AssemblyName System.Drawing
$dark = [System.Drawing.Color]::FromArgb(0, 0, 17)
$light = [System.Drawing.Color]::FromArgb(221, 255, 238)

function New-Shape($commands) {
    # "M x y", "L x y" and "C x1 y1 x2 y2 x y", each M starting an outline; later outlines cut holes.
    $path = New-Object System.Drawing.Drawing2D.GraphicsPath
    $path.FillMode = "Alternate"
    $at = $null
    foreach ($command in $commands) {
        $part = -split $command
        $n = @($part[1..($part.Count - 1)] | ForEach-Object { [single]$_ })
        if ($part[0] -eq "M") { $path.StartFigure() }
        elseif ($part[0] -eq "L") { $path.AddLine($at[0], $at[1], $n[0], $n[1]) }
        else { $path.AddBezier($at[0], $at[1], $n[0], $n[1], $n[2], $n[3], $n[4], $n[5]) }
        $at = @($n[($n.Count - 2)], $n[($n.Count - 1)])
    }
    $path.CloseAllFigures()
    return $path
}

function Box($left, $top, $right, $bottom) {
    return New-Shape @("M $left $top", "L $right $top", "L $right $bottom", "L $left $bottom")
}

function Save-Half($name, $big) {
    $small = New-Object System.Drawing.Bitmap 1920, 1080, ([System.Drawing.Imaging.PixelFormat]::Format24bppRgb)
    $s = [System.Drawing.Graphics]::FromImage($small)
    $s.InterpolationMode = "HighQualityBilinear"
    $s.PixelOffsetMode = "HighQuality"
    $edges = New-Object System.Drawing.Imaging.ImageAttributes
    $edges.SetWrapMode("TileFlipXY")   # or the border pixels blend with nothing
    $s.DrawImage($big, (New-Object System.Drawing.Rectangle 0, 0, 1920, 1080), 0, 0, 3840, 2160, "Pixel", $edges)
    $small.Save("$PSScriptRoot/../media/sota/main/asset/$name", [System.Drawing.Imaging.ImageFormat]::Png)
}

function Save-Card($name, $background, $ink, $shapes, $over, $top = 0, $stretch = 1) {
    $big = New-Object System.Drawing.Bitmap 3840, 2160
    $g = [System.Drawing.Graphics]::FromImage($big)
    $g.Clear($background)
    $g.SmoothingMode = "AntiAlias"
    $g.ScaleTransform([single](2 * 1440 / 352), [single](2 * 1080 / 283))
    $g.TranslateTransform([single](160 * 352 / 960), 0)
    $g.TranslateTransform(0, [single]$top)
    $g.ScaleTransform(1, [single]$stretch)
    $brush = New-Object System.Drawing.SolidBrush $ink
    foreach ($shape in $shapes) { $g.FillPath($brush, $shape) }
    $brush = New-Object System.Drawing.SolidBrush $background   # for what lies on top of those
    foreach ($shape in $over) { $g.FillPath($brush, $shape) }
    Save-Half $name $big

}

# STATE
$s = New-Shape @(
    "M 49.5 80.5", "C 47 35 30 0 2 0", "C -24 0 -40 24 -40 62", "C -40 100 -24 125 0 143",
    "C 8 149 14.5 162 14.5 180", "C 14.5 202 9 222 2 222", "C -3 222 -3 208 -3 189", "L -40 189",
    "C -38 236 -22 266.5 2 266.5", "C 30 264 54 232 54 180", "C 54 142 40 123 26 112", "L 0 93",
    "C -4 89 -6 80 -6 69", "C -6 55 -3 45 0 45", "C 7 48 11.5 62 11.5 80.5")
$a = New-Shape @(
    "M 146.5 0", "L 190.5 0", "L 228.5 266.5", "L 193 266.5", "L 185 212.5", "L 152 212.5", "L 144 266.5",
    "L 108.5 266.5", "M 168.5 94", "L 180 174.5", "L 157 174.5")
$e = New-Shape @(
    "M 299.5 0", "L 378 0", "L 378 30", "L 337.5 30", "L 337.5 102.5", "L 373 102.5", "L 373 139", "L 337.5 139",
    "L 337.5 231", "L 379 231", "L 379 266.5", "L 299.5 266.5")
Save-Card "card1_hd.png" $dark $light @($s, (Box 39 0 138.7 30), (Box 69.5 29 107.5 266.5), $a,
    (Box 198.5 0 298.5 30), (Box 229.5 29 267.5 266.5), $e) @() 3 (276.5 / 266.5)   # the same slight margins as THE

# OF, with as much room between the letters as THE has.
$o = New-Shape @(
    "M 173 0", "C 196 32 205 70 205 130", "L 205 175", "C 205 230 197 264 186 290", "L 13 290",
    "C 2 264 -6 230 -6 175", "L -6 130", "C -6 70 3 32 26 0",
    "M 99.5 38.5", "C 125 38.5 137.5 62 137.5 95", "L 137.5 210", "C 137.5 245 125 266.5 99.5 266.5",
    "C 74 266.5 61.5 245 61.5 210", "L 61.5 95", "C 61.5 62 74 38.5 99.5 38.5")
$left = New-Object System.Drawing.Drawing2D.Matrix
$left.Translate(-4, 0)
$o.Transform($left)
$f = New-Shape @(
    "M 208.5 0", "L 349 0", "L 349 40", "L 274.5 40", "L 274.5 108.5", "L 340.5 108.5", "L 340.5 174",
    "L 274.5 174", "L 274.5 290", "L 208.5 290")
Save-Card "card2_hd.png" $light $dark @($o, $f)

# THE
$e = New-Shape @(
    "M 250.5 3", "L 372 3", "L 372 50", "L 303 50", "L 303 105", "L 366 105", "L 366 162", "L 303 162",
    "L 303 222", "L 373 222", "L 373 279", "L 250.5 279")
Save-Card "card3_hd.png" $dark $light @((Box -22.5 3 106.5 50), (Box 15.5 49 68.5 279), (Box 113.5 3 166.5 279),
    (Box 190.5 3 243.5 279), (Box 166 104.5 191 161), $e)

# ART, light on a dark panel
$a = New-Shape @(
    "M 59 45.5", "L 96 45.5", "L 135 241", "L 135 245.5", "L 101.5 245.5", "L 96.5 220", "L 58.5 220",
    "L 53.5 245.5", "L 19.5 245.5", "M 77.5 126.5", "L 89 183.5", "L 66 183.5")
$r = New-Shape @(
    "M 134.5 45.5", "L 186 45.5", "C 220 45.5 243 72 243 108", "C 243 130 236 144 225 155", "L 250 245.5",
    "L 212 245.5", "L 191 169.5", "L 171.5 169.5", "L 171.5 245.5", "L 134.5 245.5",
    "M 171.5 82.5", "L 182 82.5", "C 196 82.5 206 93 206 107.5", "C 206 122 196 132.5 182 132.5", "L 171.5 132.5")
$t = New-Shape @(
    "M 243.5 45.5", "L 336.5 45.5", "L 336.5 82.5", "L 308.5 82.5", "L 308.5 245.5", "L 271.5 245.5",
    "L 271.5 82.5", "L 243.5 82.5")
Save-Card "card4_hd.png" $light $dark @((Box 13 42 341 250)) @($a, $r, $t)

# The credits: the disk's small lettering, enlarged to be read, its pixels kept square-edged, on a 16:9 background.
$credits = [System.Drawing.Image]::FromFile("$PSScriptRoot/../media/sota/main/asset/card5.png")
$big = New-Object System.Drawing.Bitmap 3840, 2160
$g = [System.Drawing.Graphics]::FromImage($big)
$g.Clear([System.Drawing.Color]::FromArgb(221, 238, 255))
$g.InterpolationMode = "NearestNeighbor"
$g.PixelOffsetMode = "Half"
# The lettering is the 80x28 at (139, 135); with a margin it goes in the middle, each pixel 10 across at 1080p.
$from = New-Object System.Drawing.Rectangle 137, 133, 84, 32
$to = New-Object System.Drawing.Rectangle 1080, 760, 1680, 640
$g.DrawImage($credits, $to, $from, "Pixel")
Save-Half "card5_hd.png" $big
