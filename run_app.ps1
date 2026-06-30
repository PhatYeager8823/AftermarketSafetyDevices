if (Test-Path ".\.env") {
    Get-Content ".\.env" | ForEach-Object {
        $line = $_.Trim()
        if ($line -and -not $line.StartsWith("#") -and $line.Contains("=")) {
            $name, $value = $line.Split("=", 2)
            [Environment]::SetEnvironmentVariable($name.Trim(), $value.Trim(), "Process")
        }
    }
}

.\drowsy_env\Scripts\Activate.ps1
& ".\drowsy_env\Scripts\python.exe" -m uvicorn src.main:app --reload --port 8005
