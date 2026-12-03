param([Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-fA-F]{16}$')][string]$NetworkId)
$ErrorActionPreference='Stop'
if (!([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) { throw 'Запусти этот скрипт из PowerShell администратора.' }
$submission=Split-Path -Parent $PSScriptRoot
$private=Join-Path $submission 'evidence\lab8\zerotier-private'
New-Item -ItemType Directory -Path $private -Force | Out-Null
$service=Get-Service -Name 'ZeroTierOneService' -ErrorAction SilentlyContinue
if (!$service) {
 $installer='C:\Web\toolchains\zerotier\ZeroTier-One.msi'
 $signature=Get-AuthenticodeSignature -LiteralPath $installer
 if ($signature.Status -ne 'Valid' -or $signature.SignerCertificate.Subject -notmatch 'ZEROTIER, INC') { throw 'Подпись установщика ZeroTier не прошла проверку.' }
 $installLog=Join-Path $private 'install.log'
 $installed=Start-Process msiexec.exe -ArgumentList ('/i "'+$installer+'" /qn /norestart /l*v "'+$installLog+'"') -WindowStyle Hidden -Wait -PassThru
 if ($installed.ExitCode -notin @(0,3010)) { throw ('Установщик завершился с кодом '+$installed.ExitCode+'. Лог: '+$installLog) }
}
$service=Get-Service -Name 'ZeroTierOneService'
if ($service.Status -ne 'Running') { Start-Service -Name $service.Name }
$working=Join-Path $env:ProgramData 'ZeroTier\One'
$tokenFile=Join-Path $working 'authtoken.secret'
for($attempt=0;$attempt -lt 20 -and !(Test-Path -LiteralPath $tokenFile);$attempt++){Start-Sleep -Seconds 1}
$token=[IO.File]::ReadAllText($tokenFile).Trim()
$portFile=Join-Path $working 'zerotier-one.port'
$port=9993
if(Test-Path -LiteralPath $portFile){$port=[int][IO.File]::ReadAllText($portFile).Trim()}
$headers=@{'X-ZT1-AUTH'=$token}
$base='http://127.0.0.1:'+$port
$settings=@{allowManaged=$true;allowGlobal=$false;allowDefault=$false;allowDNS=$false} | ConvertTo-Json
$network=Invoke-RestMethod -Uri ($base+'/network/'+$NetworkId.ToLower()) -Method Post -Headers $headers -ContentType 'application/json' -Body $settings
$node=Invoke-RestMethod -Uri ($base+'/status') -Headers $headers
$result=[ordered]@{Date=(Get-Date).ToUniversalTime().ToString('o');NodeId=$node.address;NetworkId=$NetworkId.ToLower();Status=$network.status;AssignedAddresses=$network.assignedAddresses;AllowManaged=$network.allowManaged;AllowDefault=$network.allowDefault;AllowGlobal=$network.allowGlobal;AllowDNS=$network.allowDNS}
[IO.File]::WriteAllText((Join-Path $private 'status.json'),($result|ConvertTo-Json -Depth 5),[Text.UTF8Encoding]::new($false))
Write-Host ('Node ID компьютера: '+$node.address)
Write-Host ('Статус сети: '+$network.status)
Write-Host 'В ZeroTier Central открой эту сеть, найди указанный Node ID в Members и включи Authorized.'
Write-Host 'После авторизации повтори этот же скрипт: он только обновит состояние подключения.'
