param(
    [switch]$Watch
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Web

$SourcePath = Join-Path $PSScriptRoot "get_trip.json"
$OutputPath = Join-Path $PSScriptRoot "get_trip_columns.csv"

function Convert-GetTripJsonToCsv {
    param(
        [string]$JsonPath,
        [string]$CsvPath
    )

    if (-not (Test-Path $JsonPath)) {
        Write-Host "[skip] Source file not found: $JsonPath"
        return $false
    }

    $sourceInfo = Get-Item $JsonPath
    if ($sourceInfo.Length -eq 0) {
        Write-Host "[skip] Source file is empty: $JsonPath"
        return $false
    }

    $raw = Get-Content -Path $JsonPath -Raw -Encoding UTF8
    if ([string]::IsNullOrWhiteSpace($raw)) {
        Write-Host "[skip] Source text is blank"
        return $false
    }

    $json = $raw | ConvertFrom-Json
    if ($null -eq $json -or $null -eq $json.data -or $null -eq $json.data.data) {
        Write-Host "[skip] Missing expected path: data.data"
        return $false
    }

    $url = [string]$json.url
    $fieldsMatch = [regex]::Match($url, "[?&]fields=([^&]+)")
    $fieldsRaw = if ($fieldsMatch.Success) { $fieldsMatch.Groups[1].Value } else { "" }
    $fieldsDecoded = [System.Web.HttpUtility]::UrlDecode($fieldsRaw)
    $fields = @()
    if (-not [string]::IsNullOrWhiteSpace($fieldsDecoded)) {
        $fields = $fieldsDecoded.Split(",", [System.StringSplitOptions]::RemoveEmptyEntries)
    }

    $rows = @($json.data.data)
    if ($rows.Count -eq 0) {
        Write-Host "[ok] No rows in source. Writing empty CSV."
        @() | Export-Csv -Path $CsvPath -Encoding UTF8 -NoTypeInformation
        return $true
    }

    $results = foreach ($row in $rows) {
        $rowValues = @($row)
        $obj = [ordered]@{}
        $maxCount = [Math]::Max($fields.Count, $rowValues.Count)

        for ($i = 0; $i -lt $maxCount; $i++) {
            $colName = if ($i -lt $fields.Count) { $fields[$i] } else { "extra_$($i - $fields.Count + 1)" }
            $val = if ($i -lt $rowValues.Count) { $rowValues[$i] } else { $null }

            if ($val -is [System.Collections.IEnumerable] -and -not ($val -is [string])) {
                $val = $val | ConvertTo-Json -Compress -Depth 100
            }

            if ($val -is [psobject] -and -not ($val -is [string])) {
                $val = $val | ConvertTo-Json -Compress -Depth 100
            }

            $obj[$colName] = $val
        }

        [pscustomobject]$obj
    }

    $results | Export-Csv -Path $CsvPath -Encoding UTF8 -NoTypeInformation

    $csv = Import-Csv -Path $CsvPath
    $headerList = @()
    if ($csv.Count -gt 0) {
        $headerList = @($csv[0].PSObject.Properties.Name)
    }

    Write-Host "[ok] Output file: $CsvPath"
    Write-Host "[ok] Row count: $($csv.Count)"
    if ($headerList.Count -gt 0) {
        $preview = $headerList | Select-Object -First 2
        Write-Host "[ok] First headers: $($preview -join ', ')"
    }

    return $true
}

if (-not $Watch) {
    [void](Convert-GetTripJsonToCsv -JsonPath $SourcePath -CsvPath $OutputPath)
    exit 0
}

Write-Host "[watch] Monitoring: $SourcePath"
Write-Host "[watch] Output to: $OutputPath"

# Try once immediately (safe if file is currently empty).
[void](Convert-GetTripJsonToCsv -JsonPath $SourcePath -CsvPath $OutputPath)

$watcher = New-Object System.IO.FileSystemWatcher
$watcher.Path = (Split-Path -Path $SourcePath -Parent)
$watcher.Filter = (Split-Path -Path $SourcePath -Leaf)
$watcher.NotifyFilter = [System.IO.NotifyFilters]'LastWrite, Size, FileName'
$watcher.IncludeSubdirectories = $false
$watcher.EnableRaisingEvents = $true

$action = {
    try {
        Start-Sleep -Milliseconds 250
        [void](Convert-GetTripJsonToCsv -JsonPath $using:SourcePath -CsvPath $using:OutputPath)
    }
    catch {
        Write-Host "[error] $($_.Exception.Message)"
    }
}

$subs = @(
    (Register-ObjectEvent -InputObject $watcher -EventName Changed -Action $action)
    (Register-ObjectEvent -InputObject $watcher -EventName Created -Action $action)
    (Register-ObjectEvent -InputObject $watcher -EventName Renamed -Action $action)
)

try {
    while ($true) {
        Wait-Event -Timeout 1 | Out-Null
    }
}
finally {
    foreach ($s in $subs) {
        Unregister-Event -SourceIdentifier $s.Name -ErrorAction SilentlyContinue
        Remove-Job -Id $s.Id -Force -ErrorAction SilentlyContinue
    }

    $watcher.Dispose()
}
