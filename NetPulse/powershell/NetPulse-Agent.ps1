param([string]$ServerUrl=$env:NETPULSE_URL,[string]$AgentToken=$env:NETPULSE_AGENT_TOKEN,[switch]$DryRun)
$ErrorActionPreference='Stop'
$os=Get-CimInstance Win32_OperatingSystem
$cpu=(Get-CimInstance Win32_Processor | Measure-Object -Property LoadPercentage -Average).Average
$memory=[math]::Round((1-($os.FreePhysicalMemory/$os.TotalVisibleMemorySize))*100,1)
$disk=Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='$env:SystemDrive'"
$diskUsed=[math]::Round((1-($disk.FreeSpace/$disk.Size))*100,1)
$ip=(Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue | Where-Object {$_.IPAddress -notlike '127.*' -and $_.IPAddress -notlike '169.254*'} | Select-Object -First 1 -ExpandProperty IPAddress)
$body=@{hostname=$env:COMPUTERNAME;ip_address=$ip;os_name=$os.Caption;device_type='Endpoint';department='Unassigned';cpu=$cpu;memory=$memory;disk=$diskUsed;latency=0;packet_loss=0} | ConvertTo-Json
if($DryRun){$body;exit 0}
if(-not $ServerUrl -or -not $AgentToken){throw 'Set NETPULSE_URL and NETPULSE_AGENT_TOKEN first.'}
Invoke-RestMethod -Method Post -Uri ($ServerUrl.TrimEnd('/')+'/api/ingest') -Headers @{'X-Agent-Key'=$AgentToken} -ContentType 'application/json' -Body $body -TimeoutSec 15
