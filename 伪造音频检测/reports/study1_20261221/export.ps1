$word=New-Object -ComObject Word.Application
$word.Visible=$false
$word.DisplayAlerts=0
try {
$doc=$word.Documents.Open((Resolve-Path RawNet2_report.docx).Path,$false,$true)
$doc.ExportAsFixedFormat((Join-Path (Get-Location) 'RawNet2_report.pdf'),17)
$doc.Close(0)
} finally {$word.Quit()}
