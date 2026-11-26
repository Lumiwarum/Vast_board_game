param([Parameter(Mandatory = $true)][string]$Archive)

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.IO.Compression.FileSystem
Add-Type -AssemblyName System.Drawing
$repo = Resolve-Path (Join-Path $PSScriptRoot '../..')
$catalog = Get-Content (Join-Path $repo 'src/vast/packs/base/workshop_tiles.json') -Raw | ConvertFrom-Json
$destination = Join-Path $repo 'assets/private'
New-Item -ItemType Directory -Path $destination -Force | Out-Null
$zip = [IO.Compression.ZipFile]::OpenRead((Resolve-Path -LiteralPath $Archive).Path)

function Read-Entry($relativePath) {
    $entry = $zip.GetEntry('TTS_Assets_1226877155/' + $relativePath.Replace('\', '/'))
    if ($null -eq $entry) { throw "Missing archive entry $relativePath" }
    return $entry.Open()
}

function Read-Json($name) {
    $reader = [IO.StreamReader]::new((Read-Entry $name))
    try { return ($reader.ReadToEnd() | ConvertFrom-Json) }
    finally { $reader.Dispose() }
}

function Export-Tile($image, $grid, $index, $name, $rotate = $false) {
    if ($image.Width -ne $image.Height) { throw "Expected square atlas for $name" }
    $column = $index % $grid
    $row = [Math]::Floor($index / $grid)
    $left = [int][Math]::Floor($column * $image.Width / $grid)
    $top = [int][Math]::Floor($row * $image.Height / $grid)
    $right = [int][Math]::Floor(($column + 1) * $image.Width / $grid)
    $bottom = [int][Math]::Floor(($row + 1) * $image.Height / $grid)
    $area = [Drawing.Rectangle]::new($left, $top, $right - $left, $bottom - $top)
    $tile = $image.Clone($area, [Drawing.Imaging.PixelFormat]::Format24bppRgb)
    try {
        if ($rotate) { $tile.RotateFlip([Drawing.RotateFlipType]::Rotate90FlipNone) }
        $tile.Save((Join-Path $destination "workshop-tile-$name.png"), [Drawing.Imaging.ImageFormat]::Png)
    }
    finally { $tile.Dispose() }
}

function Export-Atlas($url, $grid, $names) {
    $stream = Read-Entry $paths[$url]
    $image = $null
    try {
        $image = [Drawing.Bitmap]::new($stream)
        for ($index = 0; $index -lt $names.Count; $index++) {
            Export-Tile $image $grid $index $names[$index] ($names[$index] -eq 'tile-entrance')
        }
    }
    finally {
        if ($null -ne $image) { $image.Dispose() }
        $stream.Dispose()
    }
}

try {
    $workshop = Read-Json '1226877155.json'
    $paths = @{}
    foreach ($entry in (Read-Json 'manifest.json')) { $paths[$entry.url] = $entry.file }
    $rooms = ($workshop.ObjectStates | Where-Object Nickname -EQ 'Manor Tiles').CustomDeck.'1'
    $armories = ($workshop.ObjectStates | Where-Object Nickname -EQ 'Armory Tiles').CustomDeck.'2'
    if ($rooms.NumWidth -ne 7 -or $rooms.NumHeight -ne 7 -or $armories.NumWidth -ne 3 -or $armories.NumHeight -ne 3) {
        throw 'Unexpected Workshop atlas layout'
    }
    Export-Atlas $rooms.FaceURL 7 $catalog.rooms
    Export-Atlas $armories.FaceURL 3 (@('tile-entrance', 'sheet-1-01') + $catalog.armories)
    Export-Atlas $rooms.BackURL 1 @('sheet-back-dark')
    $stream = Read-Entry $paths[$armories.BackURL]
    $image = $null
    try {
        $image = [Drawing.Bitmap]::new($stream)
        Export-Tile $image 3 2 'sheet-back-armory'
    }
    finally {
        if ($null -ne $image) { $image.Dispose() }
        $stream.Dispose()
    }
}
finally { $zip.Dispose() }
