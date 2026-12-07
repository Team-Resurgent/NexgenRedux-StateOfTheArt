# Makes the HD production picture from art/dragon.png: sky added above the title and to the right to make it 16:9,
# then scaled to 1280x720. The dragon stays against the left and bottom edges, and the title is centred.
Add-Type -AssemblyName System.Drawing
$art = [System.Drawing.Image]::FromFile("$PSScriptRoot\..\art\dragon.png")
$top = 70
$height = $art.Height + $top
$width = [int][Math]::Round($height * 16 / 9)

function New-Canvas($w, $h) {
    $bitmap = New-Object System.Drawing.Bitmap $w, $h, ([System.Drawing.Imaging.PixelFormat]::Format24bppRgb)
    $graphics = [System.Drawing.Graphics]::FromImage($bitmap)
    $graphics.InterpolationMode = "HighQualityBicubic"
    $graphics.PixelOffsetMode = "HighQuality"
    return $bitmap, $graphics
}
$wrap = New-Object System.Drawing.Imaging.ImageAttributes
$wrap.SetWrapMode("TileFlipXY")
function Copy-Area($graphics, $image, $to, $x, $y, $w, $h) {
    $graphics.DrawImage($image, $to, $x, $y, $w, $h, [System.Drawing.GraphicsUnit]::Pixel, $wrap)
}

$full, $g = New-Canvas $width $height
Copy-Area $g $art (New-Object System.Drawing.Rectangle 0, $top, $art.Width, $art.Height) 0 0 $art.Width $art.Height
# The sky above and beside is the picture's own edge, drawn out.
Copy-Area $g $art (New-Object System.Drawing.Rectangle 0, 0, $art.Width, $top) 0 1 $art.Width 3
# Move the title to the middle of the wider picture. Above row 197 of the art there is only the title and sky, so
# that band is slid right, faded in at its left end and its foot to leave no join.
$shift = [int][Math]::Round($width / 2 - 835.5)
$foot = $top + 198
$band = $full.Clone((New-Object System.Drawing.Rectangle 0, 0, $art.Width, $foot), $full.PixelFormat)
for ($y = 0; $y -lt $foot; $y++) {
    $down = [Math]::Min(1.0, ($foot - $y) / 6.0)
    for ($x = $shift; $x -lt $art.Width; $x++) {
        $k = $down * [Math]::Min(1.0, ($x - $shift) / 100.0)
        $from = $band.GetPixel($x - $shift, $y)
        if ($k -lt 1) {
            $was = $full.GetPixel($x, $y)
            $from = [System.Drawing.Color]::FromArgb([int]($was.R + ($from.R - $was.R) * $k),
                [int]($was.G + ($from.G - $was.G) * $k), [int]($was.B + ($from.B - $was.B) * $k))
        }
        $full.SetPixel($x, $y, $from)
    }
}
$edge = $full.Clone((New-Object System.Drawing.Rectangle ($art.Width - 4), 0, 3, $height), $full.PixelFormat)
Copy-Area $g $edge (New-Object System.Drawing.Rectangle $art.Width, 0, ($width - $art.Width), $height) 0 0 3 $height

$small, $s = New-Canvas 1280 720
Copy-Area $s $full (New-Object System.Drawing.Rectangle 0, 0, 1280, 720) 0 0 $width $height
$small.Save("$PSScriptRoot\..\media\sota\main\asset\picture_hd.png", [System.Drawing.Imaging.ImageFormat]::Png)
