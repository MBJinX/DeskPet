param([string]$OutDir, [switch]$Test)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
if (-not $OutDir) { $OutDir = Join-Path $root 'local\jinx-desktop\Classic' }
New-Item -ItemType Directory -Path $OutDir -Force | Out-Null
$OutDir = (Resolve-Path -LiteralPath $OutDir).Path
$art = Join-Path $root 'images\sprites\cast'
$compiler = "$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319\csc.exe"
$refs = Join-Path ([Environment]::GetFolderPath('ProgramFilesX86')) 'Reference Assemblies\Microsoft\Framework\.NETFramework\v4.8'
$temp = Join-Path $root 'local\jinx-desktop\build'
New-Item -ItemType Directory -Path $temp -Force | Out-Null
# Package a high-DPI window icon using the existing classic wardrobe portrait.
Add-Type -AssemblyName System.Drawing
$head = [Drawing.Bitmap]::FromFile((Join-Path $art 'd-icon.png'))
$icon = Join-Path $temp 'JinxPet.ico'
$entries = foreach ($s in 16,24,32,48,64,128) {
    $b = [Drawing.Bitmap]::new($s,$s)
    $g = [Drawing.Graphics]::FromImage($b)
    $g.InterpolationMode = [Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    $g.DrawImage($head,[Drawing.Rectangle]::new(0,0,$s,$s),28,-4,104,104,[Drawing.GraphicsUnit]::Pixel)
    $buf = [IO.MemoryStream]::new()
    $b.Save($buf,[Drawing.Imaging.ImageFormat]::Png)
    [PSCustomObject]@{Side=$s;Data=$buf.ToArray()}
    $g.Dispose(); $b.Dispose(); $buf.Dispose()
}
$head.Dispose()
$writer = [IO.BinaryWriter]::new([IO.File]::Create($icon))
try {
    $writer.Write([uint16]0);$writer.Write([uint16]1);$writer.Write([uint16]$entries.Count)
    $offset = 6 + 16 * $entries.Count
    foreach ($entry in $entries) {
        $writer.Write([byte]$entry.Side);$writer.Write([byte]$entry.Side)
        $writer.Write([uint16]0);$writer.Write([uint16]1);$writer.Write([uint16]32)
        $writer.Write([int]$entry.Data.Length);$writer.Write([int]$offset)
        $offset += $entry.Data.Length
    }
    foreach ($entry in $entries) { $writer.Write([byte[]]$entry.Data) }
} finally { $writer.Dispose() }
$exe = Join-Path $OutDir 'JinxPet-Classic.exe'
& python -B (Join-Path $PSScriptRoot 'motions.py')
if ($LASTEXITCODE) {throw 'Standing atlas failed to build'}
$options = @('/nologo','/target:winexe','/platform:x64','/optimize+','/utf8output','/codepage:65001',"/win32manifest:$PSScriptRoot\JinxPet.manifest","/win32icon:$icon","/out:$exe")
$options += '/noconfig',"/resource:$temp\stand.json,stand.json","/resource:$temp\stand.png,stand.png"
foreach($ref in 'System','WindowsBase','PresentationCore','PresentationFramework','System.Xaml','System.Web.Extensions','System.Drawing','System.Windows.Forms','System.Core','System.Xml') {
    $path = Join-Path $refs "$ref.dll"
    if(-not (Test-Path -LiteralPath $path)){
        $path = Join-Path (Split-Path $compiler) "WPF\$ref.dll"
        if(-not (Test-Path -LiteralPath $path)){ $path = "$ref.dll" }
    }
    $options += "/reference:$path"
}
$options += "/resource:$root\assets\jinx-cast.json,cast.json","/resource:$art\travel\index.json,travel.json","/resource:$PSScriptRoot\Panel.xaml,Panel.xaml"
foreach($file in (Get-ChildItem -LiteralPath $art -File -Filter '*.png' | Where-Object Name -Match '^d(-ride|-icon)?\.png$')) {
    $options += "/resource:$($file.FullName),$($file.Name)"
}
foreach($file in (Get-ChildItem -LiteralPath (Join-Path $art 'travel') -File -Filter 'classic-*.png')) {
    $options += "/resource:$($file.FullName),travel-$($file.Name)"
}
$options += (Get-ChildItem -LiteralPath $PSScriptRoot -Filter '*.cs' -File).FullName
& $compiler @options
if ($LASTEXITCODE) { throw 'Build failed' }
Write-Output $exe
if ($Test) {
    $audit = Join-Path $root 'local\jinx-desktop\qa'
    New-Item -ItemType Directory -Path $audit -Force | Out-Null
    $proc = Start-Process -FilePath $exe -ArgumentList @('--test',('"' + $audit + '"')) -WindowStyle Hidden -Wait -PassThru
    Get-Content -LiteralPath (Join-Path $audit 'checks.txt') -Encoding UTF8
    if($proc.ExitCode -ne 0) { throw 'Desktop tests failed' }
}
