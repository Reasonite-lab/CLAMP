param(
    [string]$Output = (Join-Path $PSScriptRoot 'S25_CLAMP_Climate.exe')
)
$parts = Get-ChildItem -LiteralPath $PSScriptRoot -Filter 'S25_CLAMP_Climate.exe.part*' -File | Sort-Object Name
if ($parts.Count -lt 1) { throw 'No EXE part files found beside this script.' }
$out = [System.IO.File]::Open($Output, [System.IO.FileMode]::Create, [System.IO.FileAccess]::Write)
try {
    foreach ($part in $parts) {
        $in = [System.IO.File]::OpenRead($part.FullName)
        try { $in.CopyTo($out) } finally { $in.Dispose() }
    }
} finally { $out.Dispose() }
$hash = Get-FileHash -Algorithm SHA256 -LiteralPath $Output
Write-Host "Joined $($parts.Count) parts."
Write-Host "SHA256: $($hash.Hash)"
Write-Host "Output: $Output"

