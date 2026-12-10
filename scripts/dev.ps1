param([ValidateSet('up','down','test','status','monitoring')][string]$Action = 'up', [ValidateSet('dev','staging')][string]$Environment = 'dev')
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
$secretDir = Join-Path '.secrets' $Environment
$secretPath = Join-Path $secretDir 'admin_token'
if (!(Test-Path -LiteralPath $secretPath)) {
    New-Item -ItemType Directory -Force -Path $secretDir | Out-Null
    $bytes = New-Object byte[] 48
    $rng = [Security.Cryptography.RandomNumberGenerator]::Create()
    $rng.GetBytes($bytes)
    $rng.Dispose()
    [IO.File]::WriteAllText((Join-Path (Get-Location) $secretPath), [Convert]::ToBase64String($bytes))
}
$composeArgs = @('compose','--env-file',"deploy/$Environment.env")
switch ($Action) {
    'up' { & docker @composeArgs up -d --build --wait }
    'down' { & docker @composeArgs down }
    'status' { & docker @composeArgs ps }
    'test' {
        $localPath = (Get-Location).Path.Replace('\','/')
        $dockerPath = $null
        foreach ($prefix in @('/host_mnt','/run/desktop/mnt/host')) {
            $candidate = $prefix + '/' + $localPath.Substring(0,1).ToLowerInvariant() + $localPath.Substring(2)
            & docker run --rm --mount "type=bind,source=$candidate,target=/work,readonly" python:3.13-alpine@sha256:758d04216452bb905dc25d2c34792b88c111eb4306b754a4cabb655293fca8a5 python -c "from pathlib import Path; assert Path('/work/Dockerfile').is_file()" 2>$null
            if ($LASTEXITCODE -eq 0) { $dockerPath = $candidate; break }
        }
        if (!$dockerPath) { throw 'Nem található a Docker Desktop host-megosztása.' }
        & docker run --rm --mount "type=bind,source=$dockerPath,target=/work,readonly" -w /work python:3.13-alpine@sha256:758d04216452bb905dc25d2c34792b88c111eb4306b754a4cabb655293fca8a5 python -m unittest discover -v
    }
    'monitoring' { & docker @composeArgs -f compose.yaml -f compose.monitoring.yaml up -d --wait }
}
if ($LASTEXITCODE -ne 0) { throw "A Docker parancs sikertelen: $LASTEXITCODE" }
