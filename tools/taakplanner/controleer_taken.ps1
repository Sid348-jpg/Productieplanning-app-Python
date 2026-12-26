# Controleert of de herinneringen in de Windows Taakplanner staan.
# Alleen controleren (verandert niets):
#   powershell -ExecutionPolicy Bypass -File tools\taakplanner\controleer_taken.ps1
# Ontbrekende taken aanmaken:
#   powershell -ExecutionPolicy Bypass -File tools\taakplanner\controleer_taken.ps1 -Aanmaken
# (Alleen ASCII in dit bestand: Windows PowerShell leest accenten anders verkeerd.)
param([switch]$Aanmaken)

$projectmap = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$verwacht = @(
    @{ Script = "gereed_herinnering.py"; Naam = "Productieplanning - gereed herinnering"
       Tijden = @("07:00", "09:00", "11:00", "13:00", "15:00") },
    @{ Script = "vertand_herinnering.py"; Naam = "Productieplanning - vertand herinnering"
       Tijden = @("07:00") },
    @{ Script = "onderhoud_herinnering.py"; Naam = "Productieplanning - onderhoud herinnering"
       Tijden = @("07:00"); Dagelijks = $true },
    @{ Script = "assemblage_herinnering.py"; Naam = "Productieplanning - assemblage klaar"
       Tijden = @("08:30", "15:30"); Weekdagen = @("Monday", "Tuesday", "Thursday"); Bits = 22 },
    @{ Script = "order_volgen.py"; Naam = "Productieplanning - orders volgen"
       Tijden = @("06:00", "12:00", "20:00"); Dagelijks = $true; ElkeMinuten = 10; Uren = 14 },
    @{ Script = "klant_doorgeven.py"; Naam = "Productieplanning - klantenapp"
       Tijden = @("06:00", "12:00", "20:00"); Dagelijks = $true; ElkeMinuten = 10; Uren = 14 }
)

# Alle tijdstippen van een taak op de gevraagde dagen, ook bij "herhaal elke x uur".
function Get-Tijden($taak, $dagen) {
    foreach ($t in $taak.Triggers) {
        if (-not $t.Enabled -or -not $t.StartBoundary) { continue }
        $soort = $t.CimClass.CimClassName
        $elkeDag = $soort -eq "MSFT_TaskDailyTrigger" -and $t.DaysInterval -eq 1
        # dagen als bits: zo=1, ma=2, di=4 ... za=64 (ma t/m vr = 62, elke dag = 127)
        $werkweek = $soort -eq "MSFT_TaskWeeklyTrigger" -and $t.WeeksInterval -eq 1 -and ($t.DaysOfWeek -band $dagen) -eq $dagen
        if (-not ($elkeDag -or $werkweek)) { continue }
        $start = [datetime]$t.StartBoundary
        $start.ToString("HH:mm")
        if ($t.Repetition.Interval) {
            $stap = [System.Xml.XmlConvert]::ToTimeSpan($t.Repetition.Interval)
            $duur = [timespan]::FromDays(1)
            if ($t.Repetition.Duration) { $duur = [System.Xml.XmlConvert]::ToTimeSpan($t.Repetition.Duration) }
            for ($na = $stap; $na -le $duur -and $na.TotalDays -lt 1; $na += $stap) {
                $start.Add($na).ToString("HH:mm")
            }
        }
    }
}

$alleTaken = @(Get-ScheduledTask -ErrorAction Stop)
$allesGoed = $true

foreach ($v in $verwacht) {
    $dagen = 62
    $wanneer = "werkdagen"
    $weekdagen = @("Monday", "Tuesday", "Wednesday", "Thursday", "Friday")
    if ($v.Dagelijks) { $dagen = 127; $wanneer = "elke dag" }
    if ($v.Weekdagen) { $dagen = $v.Bits; $wanneer = "ma, di en do"; $weekdagen = $v.Weekdagen }
    Write-Host ""
    Write-Host $v.Script
    $gevonden = @($alleTaken | Where-Object {
        $tekst = "$($_.TaskName) " + (($_.Actions | ForEach-Object { "$($_.Execute) $($_.Arguments)" }) -join " ")
        $tekst -like "*$($v.Script)*" -or $_.TaskName -eq $v.Naam
    })

    if ($gevonden.Count -eq 0) {
        if (-not $Aanmaken) {
            Write-Host "  ONTBREEKT in de Taakplanner."
            $allesGoed = $false
            continue
        }
        $python = Join-Path $projectmap ".venv\Scripts\pythonw.exe"
        $bestand = Join-Path $projectmap $v.Script
        if (-not (Test-Path $python) -or -not (Test-Path $bestand)) {
            Write-Host "  NIET aangemaakt: $python of $bestand niet gevonden."
            $allesGoed = $false
            continue
        }
        $actie = New-ScheduledTaskAction -Execute $python -Argument "`"$bestand`"" -WorkingDirectory $projectmap
        $starttijden = $v.Tijden
        if ($v.ElkeMinuten) { $starttijden = @($v.Tijden[0]) }
        $triggers = @($starttijden | ForEach-Object {
            if ($v.Dagelijks) { New-ScheduledTaskTrigger -Daily -At $_ }
            else { New-ScheduledTaskTrigger -Weekly -DaysOfWeek $weekdagen -At $_ }
        })
        if ($v.ElkeMinuten) {
            $herhaal = New-ScheduledTaskTrigger -Once -At $v.Tijden[0] -RepetitionInterval (New-TimeSpan -Minutes $v.ElkeMinuten) -RepetitionDuration (New-TimeSpan -Hours $v.Uren)
            $triggers[0].Repetition = $herhaal.Repetition
        }
        $instellingen = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
        try {
            Register-ScheduledTask -TaskName $v.Naam -Action $actie -Trigger $triggers -Settings $instellingen -ErrorAction Stop | Out-Null
            $om = "om $($v.Tijden -join ', ')"
            if ($v.ElkeMinuten) { $om = "vanaf $($v.Tijden[0]), elke $($v.ElkeMinuten) minuten, $($v.Uren) uur lang" }
            Write-Host "  AANGEMAAKT als '$($v.Naam)' ($wanneer $om)."
        } catch {
            Write-Host "  NIET aangemaakt: $_"
            $allesGoed = $false
        }
        continue
    }

    if ($gevonden.Count -gt 1) {
        Write-Host "  LET OP: $($gevonden.Count) taken gevonden, dan kan een melding dubbel komen."
        $allesGoed = $false
    }
    foreach ($taak in $gevonden) {
        $info = $taak | Get-ScheduledTaskInfo
        Write-Host "  Taak '$($taak.TaskName)': $($taak.State)"
        Write-Host "  Laatste keer: $($info.LastRunTime), resultaat $($info.LastTaskResult) (0 = goed)"
        Write-Host "  Volgende keer: $($info.NextRunTime)"
        if ("$($taak.State)" -eq "Disabled") {
            Write-Host "  PROBLEEM: de taak staat uitgeschakeld."
            $allesGoed = $false
        }
        $tijden = @(Get-Tijden $taak $dagen)
        $mist = @($v.Tijden | Where-Object { $tijden -notcontains $_ })
        if ($mist.Count -gt 0) {
            Write-Host "  PROBLEEM: draait niet $wanneer om: $($mist -join ', ')"
            $allesGoed = $false
        }
    }
}

Write-Host ""
if ($allesGoed) { Write-Host "Alles staat goed." } else { Write-Host "Niet alles staat goed, zie hierboven." }
