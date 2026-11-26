param([string]$In, [string]$OutDir)
$pp = New-Object -ComObject PowerPoint.Application
try {
    $p = $pp.Presentations.Open($In, $true, $false, $false)
    $p.Slides(1).Export((Join-Path $OutDir "Graphic_Abstract.png"), "PNG", 1890, 1181)
    $p.Slides(1).Export((Join-Path $OutDir "Graphic_Abstract.tif"), "TIF", 3780, 2362)
    $p.SaveAs((Join-Path $OutDir "Graphic_Abstract.pdf"), 32)
    $p.Close()
} finally { $pp.Quit() }
"exported"
