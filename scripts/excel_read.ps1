# Opens the workbook in real Microsoft Excel (COM), recalculates, reads every
# computed SKU row, then applies a +10% FX shock and reads again.
# Writes eval/excel_values.json. Does not save the workbook.
param([string]$Xlsx, [string]$Out)
$ErrorActionPreference = "Stop"
$xl = New-Object -ComObject Excel.Application
$xl.Visible = $false
$xl.DisplayAlerts = $false
try {
    $wb = $xl.Workbooks.Open((Resolve-Path $Xlsx).Path)
    $xl.CalculateFull()
    $ws = $wb.Worksheets.Item("Costing")
    function Read-Rows {
        $rows = @()
        $r = 2
        while ($ws.Cells.Item($r, 1).Text -like "SKU-*") {
            $rows += [ordered]@{
                sku         = $ws.Cells.Item($r, 1).Text
                landed_unit = [double]$ws.Cells.Item($r, 21).Value2
                target_price= [double]$ws.Cells.Item($r, 24).Value2
                list_price  = [double]$ws.Cells.Item($r, 25).Value2
                net_margin  = [double]$ws.Cells.Item($r, 26).Value2
                flags       = [string]$ws.Cells.Item($r, 28).Value2
                error       = [string]$ws.Cells.Item($r, 25).Text
            }
            $r++
        }
        return ,$rows
    }
    $base = Read-Rows
    $sm = $wb.Worksheets.Item("Summary")
    $summary = [ordered]@{}
    for ($i = 3; $i -le 16; $i++) { $summary[$sm.Cells.Item($i, 1).Text] = $sm.Cells.Item($i, 2).Value2 }
    $wb.Names.Item("FxShock").RefersToRange.Value2 = 0.10
    $xl.CalculateFull()
    $shock = Read-Rows
    $result = [ordered]@{ excel_version = $xl.Version; base = $base; summary = $summary; fx_shock_10pct = $shock }
    $result | ConvertTo-Json -Depth 5 | Set-Content -Encoding utf8 $Out
    $wb.Close($false)
} finally {
    $xl.Quit()
    [System.Runtime.InteropServices.Marshal]::ReleaseComObject($xl) | Out-Null
}
