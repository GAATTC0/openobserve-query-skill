param(
    [ValidateSet('Health', 'Request')]
    [string]$Action = 'Health',
    [ValidateSet('GET', 'POST')]
    [string]$Method = 'GET',
    [string]$Path = '/api/organizations',
    [string]$BodyFile,
    [string]$Environment
)

$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)

function Stop-Query {
    param([string]$Category, [int]$Status = 0, [string]$Message = '')
    [Console]::Error.WriteLine((@{ error = $Category; status = $Status; message = $Message } | ConvertTo-Json -Compress))
    exit 1
}

$configPath = Join-Path (Split-Path $PSScriptRoot) 'config/config.json'
if (-not (Test-Path -LiteralPath $configPath)) {
    Stop-Query 'config_required' 0 'Please provide environment name, URL, organization, email and password; run python scripts/openobserve_client.py setup'
}
try {
    $configData = Get-Content -LiteralPath $configPath -Raw -Encoding UTF8 | ConvertFrom-Json
} catch { Stop-Query 'config_invalid' }
if ($configData.schemaVersion -ne 1 -or -not $configData.environments) { Stop-Query 'config_invalid' }
$environments = $configData.environments.PSObject.Properties
if (-not $Environment) {
    $realEnvironments = @($environments | Where-Object {
        $_.Value.base_url -ne 'https://openobserve.example.invalid' -or
        $_.Value.organization -ne 'default' -or $_.Value.email -ne 'user@example.invalid' -or
        $_.Value.password -ne 'replace-with-your-password'
    })
    if ($realEnvironments.Count -eq 0) {
        Stop-Query 'config_required' 0 'Please provide environment name, URL, organization, email and password; run python scripts/openobserve_client.py setup'
    }
    if ($realEnvironments.Count -gt 1) {
        Stop-Query 'environment_required' 0 ('Select -Environment: ' + ($realEnvironments.Name -join ', '))
    }
    $Environment = $realEnvironments[0].Name
}
$config = $configData.environments.$Environment
if (-not $config) { Stop-Query 'environment_not_found' }
if (-not $config.base_url -or $config.base_url -eq 'https://openobserve.example.invalid' -or
    -not $config.organization -or -not $config.email -or $config.email -eq 'user@example.invalid' -or
    -not $config.password -or $config.password -eq 'replace-with-your-password') {
    Stop-Query 'config_required' 0 'Please provide real URL, organization, email and password; run python scripts/openobserve_client.py setup'
}
$baseUrl = $config.base_url.TrimEnd('/')

if ($Action -eq 'Health') {
    $Path = '/healthz'
    $Method = 'GET'
} else {
    if ($Path -notlike '/api/*' -or ($Method -eq 'POST' -and $Path -notmatch '^/api/[^/]+/_search(?:\?|$)')) {
        Stop-Query 'readonly_request_required'
    }
}

$request = @{ Uri = "$baseUrl$Path"; Method = $Method; TimeoutSec = 60; UseBasicParsing = $true }
if ($Action -ne 'Health') {
    $basicToken = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes("$($config.email):$($config.password)"))
    $request.Headers = @{ Authorization = "Basic $basicToken" }
}
if ($Method -eq 'POST') {
    if (-not $BodyFile) { Stop-Query 'query_body_required' }
    $request.ContentType = 'application/json'
    $request.Body = [IO.File]::ReadAllBytes((Resolve-Path -LiteralPath $BodyFile).Path)
}
try {
    $response = Invoke-WebRequest @request
} catch {
    if ($_.Exception.Response) {
        $status = [int]$_.Exception.Response.StatusCode
        if ($status -eq 401) { Stop-Query 'authentication_failed' $status }
        if ($status -eq 403) { Stop-Query 'permission_denied' $status }
        Stop-Query 'http_error' $status
    }
    Stop-Query 'endpoint_unreachable'
}
try { $null = $response.Content | ConvertFrom-Json } catch { Stop-Query 'invalid_json_response' }
$response.Content
