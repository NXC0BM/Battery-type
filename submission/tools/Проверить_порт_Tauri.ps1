param([switch]$Capture, [switch]$UseVm, [switch]$AllowWslApi)
$ErrorActionPreference='Stop'
$submission=Split-Path -Parent $PSScriptRoot
$exe=Join-Path $submission 'native\battery_type-native.exe'
$private=Join-Path $submission 'evidence\lab8\native-trace-private'
New-Item -ItemType Directory -Path $private -Force | Out-Null
if (!(Test-Path -LiteralPath $exe)) { throw 'Не найден собранный exe в submission/native' }
if ($Capture -and !([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) { throw 'Для -Capture запусти PowerShell от администратора. Без -Capture доступны проверка сокетов и скрытый запуск exe.' }
if ($UseVm) {
 $addressText=(& wsl.exe -d Ubuntu-24.04 -- sh -c 'ip -4 -o addr show dev eth0' | Out-String)
 $vmAddress=[regex]::Match($addressText,'inet\s+(\d+\.\d+\.\d+\.\d+)/').Groups[1].Value
 if (!$vmAddress) { throw 'Не найден IPv4 интерфейса Ubuntu/WSL.' }
 if ($AllowWslApi) {
  if (!([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) { throw 'Для AllowWslApi нужны права администратора.' }
  $ruleName='battery_type_wsl_api'
  $rule=Get-NetFirewallRule -Name $ruleName -ErrorAction SilentlyContinue
  if (!$rule) {
   New-NetFirewallRule -Name $ruleName -DisplayName 'battery_type API from WSL' -Direction Inbound -Action Allow -Protocol TCP -LocalPort 5400 -RemoteAddress $vmAddress -Program 'C:\Program Files\nodejs\node.exe' -Profile Any | Out-Null
  } elseif ($rule.DisplayName -eq 'battery_type API from WSL') {
   $rule | Get-NetFirewallAddressFilter | Set-NetFirewallAddressFilter -RemoteAddress $vmAddress | Out-Null
  } else { throw 'Имя firewall-правила занято чужой конфигурацией.' }
 }
 $vmUrl='http://'+$vmAddress+':5400/api'
 $probe=Invoke-RestMethod -Uri ($vmUrl+'/battery_type?limit=1') -TimeoutSec 10
 if (!$probe.items) { throw 'VM-прокси не вернул каталог API.' }
 [IO.File]::WriteAllText((Join-Path $submission 'native\battery_type-api.txt'),$vmUrl,[Text.UTF8Encoding]::new($false))
}
$filterName='battery_type_native_check'
$startedCapture=$false
$createdFilter=$false
try {
 if ($Capture) {
  & logman query PktMon -ets 2>$null | Out-Null
  if ($LASTEXITCODE -eq 0) { throw 'Уже идёт чужая сессия PktMon; она оставлена без изменений.' }
  $filters=(& pktmon filter list 2>&1 | Out-String)
  if ($LASTEXITCODE -ne 0) { throw 'PktMon недоступен. Не удалось прочитать фильтры.' }
  if ($filters -match '(?m)^\s*\d+\s+') { throw 'Есть сохранённые фильтры PktMon. Скрипт не изменяет чужую конфигурацию.' }
  & pktmon filter add $filterName -t TCP -p 5400 | Out-Null
  if ($LASTEXITCODE) { throw 'Не удалось создать фильтр только для TCP 5400.' }
  $createdFilter=$true
  & pktmon start --capture --comp all --pkt-size 128 --file-name (Join-Path $private 'native.etl') --file-size 16 | Out-Null
  if ($LASTEXITCODE) { throw 'Не удалось начать запись пакетов.' }
  $startedCapture=$true
 }
 # The packaged application itself creates an invisible WebView for this flag.
 $native=Start-Process -FilePath $exe -ArgumentList '--network-check' -WindowStyle Hidden -PassThru
 $records=@();$timer=[Diagnostics.Stopwatch]::StartNew()
 while (!$native.HasExited -and $timer.Elapsed.TotalSeconds -lt 30) {
  $processes=@(Get-CimInstance Win32_Process -Filter "name='msedgewebview2.exe' OR name='battery_type-native.exe'")
  $owned=@([int]$native.Id)
  do {
   $before=$owned.Count
   foreach ($p in $processes) { if ($owned -contains [int]$p.ParentProcessId -and $owned -notcontains [int]$p.ProcessId) { $owned += [int]$p.ProcessId } }
  } while ($owned.Count -gt $before)
  $connections=@(Get-NetTCPConnection -RemotePort 5400 -State Established -ErrorAction SilentlyContinue | Where-Object { $owned -contains $_.OwningProcess })
  foreach ($connection in $connections) { $records += [pscustomobject]@{At=(Get-Date).ToUniversalTime().ToString('o');Pid=$connection.OwningProcess;LocalAddress=$connection.LocalAddress;LocalPort=$connection.LocalPort;RemoteAddress=$connection.RemoteAddress;RemotePort=$connection.RemotePort} }
  Start-Sleep -Milliseconds 250
  $native.Refresh()
 }
 if (!$native.HasExited) { $native.WaitForExit(5000) | Out-Null }
 $records | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path $private 'sockets.json') -Encoding utf8
 $ports=@($records | Select-Object -ExpandProperty LocalPort -Unique)
 if ($ports.Count -eq 0) { throw 'Не обнаружено TCP-соединение WebView нативной сборки с API :5400. Проверить доступность API по LAN.' }
 if ($Capture) {
  & pktmon stop | Out-Null;$startedCapture=$false
  & pktmon etl2pcap (Join-Path $private 'native.etl') --out (Join-Path $private 'native.pcapng') | Out-Null
  if ($LASTEXITCODE) { throw 'Не удалось преобразовать ETL в pcapng.' }
 }
 $summary=[ordered]@{Date=(Get-Date).ToUniversalTime().ToString('o');PackagedExe=$true;WindowShown=$false;NativePid=$native.Id;ServerPort=5400;ClientPorts=$ports;SocketObservations=$records.Count;WindowsSocketsVerified=$true;CaptureRequested=[bool]$Capture;ViaVm=[bool]$UseVm;PcapPresent=(Test-Path -LiteralPath (Join-Path $private 'native.pcapng'));PcapBytes=$(if(Test-Path -LiteralPath (Join-Path $private 'native.pcapng')){(Get-Item -LiteralPath (Join-Path $private 'native.pcapng')).Length}else{0});PacketCaptureVerified=$false;ExeSha256=(Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash}
 $summary | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path $submission 'evidence\lab8\native-live-network.json') -Encoding utf8
 Write-Host ('TCP-порт(ы) Tauri/WebView: '+($ports -join ', '))
 Write-Host 'Сводка: evidence/lab8/native-live-network.json. Сырые данные — только локально в native-trace-private.'
} finally {
 if ($startedCapture) { & pktmon stop | Out-Null }
 if ($createdFilter) { & pktmon filter remove $filterName | Out-Null }
}
