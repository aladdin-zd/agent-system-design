# NAIVE counter-example: kills every WINWORD.EXE, including the user's own documents
param([string]$DocPath, [string]$PdfPath)

$timeoutSeconds = 60
$code = {
    param($in, $out)
    $word = New-Object -ComObject Word.Application
    $word.Visible = $false
    $word.DisplayAlerts = 0 # wdAlertsNone
    # Force disable macros to prevent execution prompts
    $word.AutomationSecurity = 3 # msoAutomationSecurityForceDisable

    try {
        $doc = $word.Documents.Open($in, $false, $true) # ReadOnly = True
        $doc.ExportAsFixedFormat($out, 17) # 17 = wdExportFormatPDF
        $doc.Close([ref]0) # wdDoNotSaveChanges
    } finally {
        $word.Quit()
        [System.Runtime.Interopservices.Marshal]::ReleaseComObject($word) | Out-Null
    }
}

$job = Start-Job -ScriptBlock $code -ArgumentList $DocPath, $PdfPath
if (-not (Wait-Job $job -Timeout $timeoutSeconds)) {
    Stop-Job $job
    # NAIVE: matches by name, so it also kills Word windows the user has open
    Get-Process -Name "WINWORD" -ErrorAction SilentlyContinue | Stop-Process -Force
    throw "Word COM operation timed out after $timeoutSeconds seconds (Hanging dialog killed)"
}
Receive-Job $job
