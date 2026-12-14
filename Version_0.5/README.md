# AI Media Watermarking Service — Version 0.5

This open-source software is intended as a tool to assist with the labeling and identification of Generative AI outputs, in accordance with the EU Artificial Intelligence Act 2024/1689. 

## Usage and Limitations
**Available File Sizes**
| File Type | Minimum Size | Max Size - Source Code | Max File Size | Recommended Max - Server Limits |
| --- | --- | --- | --- | --- |
| Image | `256 px` <br>*(16x16, 8x32, 2x128 supported)* | 178,956,970 px | 500 MiB | 4K UHD (~15,000,000 px) |
| Audio | `1.28 seconds` | 45 minutes for WAV <br> 3.5 hours for MP3 and M4A | 500 MiB | 10 minutes | 
| Video | `256 px` and `1.28 seconds` | 45 minutes for 360p <br> 14 minutes for 720p <br> 6 minutes for 1080p <br> 1.2 minutes for 4K UHD | 500 MiB | 60 seconds for 360p <br> 30 seconds for 720p <br> 10 seconds for 1080p <br> 3 seconds for 4K UHD |

*Please note that even if the above limitations are met, watermarking may fail if the server timeout limitation threshold is exceeded.*
*The above are estimations, not promises.*
<br><br>

**Expected Time Complexity**
| File Type | Size | Estimated Application | Estimated Detection |
| --- | --- | --- | --- |
| Image | Small - `256 px` to `640,000 px` | 0.01-0.1 seconds | 0.01-0.1 seconds |
| Image | Med - `640,001 px` to `4,194,304 px` | 1-4 seconds | 0.1-0.4 seconds |
| Image | Large - `4,194,305 px` to `15,439,100 px` | 4-12 seconds | 0.4-0.9 seconds |
| - |  |  |  |
| Audio | Small - `1.28 s` to `10 s` | 0.1-0.4 seconds | 0.01-0.15 seconds |
| Audio | Med - `10 s` to `1 min` | 0.4-2 seconds | 0.15-0.75 seconds |
| Audio | Large - `1 min` to `10 mins` | 2-20 seconds | 0.75-1.5 seconds |
| - |  |  |  |
| Video | `60 second`, `360p` | 5-12 seconds | 0.1-0.4 seconds |
| Video | `30 second`, `720p` | 7.5-20 seconds | 0.15-0.45 seconds |
| Video | `10 second`, `1080p` | 10-25 seconds | 0.3-0.8 seconds |
| Video | `3 second`, `4K UHD` | 20-30 seconds | 2-4 seconds |

*The above are estimations, not promises.*
<br><br>

## Send tests directly from a remote computer

Paste one **complete** command below into PowerShell or Bash from any computer with access to the public URLs. No repository, Git, Python client, downloaded launcher, local web server or media fixtures are required. The selected hosted tester executes on its server. Only JSON session/report/evidence data is saved on the calling computer. PowerShell 5.1/7 uses built-in .NET HTTP; Bash needs curl and jq 1.6+.

Each complete command prepares a fresh session, sends one run POST and retrieves the stored report. Pasting it again starts another suite. Select the correct direction before running it. The self/companion commands already contain all required public URLs. The reverse commands ask for the companion's confirmed tester address before any HTTP request; AI agents can put that address in the clearly marked variable inside the block.

### Windows PowerShell: complete commands

Copy from the opening **`& {`** through the final **`}`**, inclusive. Keep the opening `&` call operator. There are no arguments after the closing brace, no separate closing-line replacements, and no placeholders to send as URLs. The command leaves the console open. The mode is assigned inside each block.

**AIMArk tests the companion — complete command:**

```powershell
& {
    $Mode = 'companion'
    $CompanionTester = ''
    $ErrorActionPreference = 'Stop'
    $global:LASTEXITCODE = 2
    $Mode = $Mode.ToLowerInvariant()
    if ($Mode -cnotin @('self','companion','reverse')) { throw 'Mode must be self, companion or reverse.' }
    $Tester = 'http://aimark-env.eba-vhpawqa3.us-east-2.elasticbeanstalk.com/tester'
    $Target = 'http://aimark-env.eba-vhpawqa3.us-east-2.elasticbeanstalk.com/system'
    $Profile = 'text-v1'
    if ($Mode -eq 'companion') {
        $Target = 'https://watermarking-photos.yawvjzrj1m7q6.us-east-2.cs.amazonlightsail.com/system'
        $Profile = 'companion-survey-v1'
    }
    if ($Mode -eq 'reverse') {
        if (-not $CompanionTester) { $CompanionTester = Read-Host 'Confirmed companion TESTER API base URL (not its /system URL)' }
        if ($CompanionTester -match '(?i)CONFIRMED-COMPANION-TESTER-BASE|ACTUAL-CONFIRMED|REPLACE_WITH') { throw 'That is a placeholder, not a tester URL. No HTTP requests were sent.' }
        $U = $null
        if (-not $CompanionTester -or -not [Uri]::TryCreate($CompanionTester,[UriKind]::Absolute,[ref]$U) -or $U.Scheme -notin @('http','https') -or $U.UserInfo -or $U.Query -or $U.Fragment -or $U.IsLoopback) { throw 'Supply the confirmed public companion tester URL.' }
        $HostName = $U.DnsSafeHost.TrimEnd('.')
        if ($HostName -ieq 'aimark-env.eba-vhpawqa3.us-east-2.elasticbeanstalk.com' -or ($HostName -ieq 'watermarking-photos.yawvjzrj1m7q6.us-east-2.cs.amazonlightsail.com' -and $U.AbsolutePath.TrimEnd('/') -ceq '/system')) { throw 'The known companion /system base and AIMArk itself are not companion runners.' }
        $Tester = $U.AbsoluteUri.TrimEnd('/'); $Profile = ''
    }
    $Folder = Join-Path (Get-Location) ('remote-test-' + [Guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory -Path $Folder -ErrorAction Stop | Out-Null
    [Console]::Error.WriteLine("Saved data: $Folder")
    function Save-Json($Name,$Value) {
        [IO.File]::WriteAllText((Join-Path $Folder $Name), ((ConvertTo-Json -InputObject $Value -Depth 64) + [Environment]::NewLine), [Text.UTF8Encoding]::new($false))
    }
    function Read-Object([string]$Text) {
        if (-not $Text.Trim().StartsWith('{')) { throw 'Expected JSON, not HTML or an empty response.' }
        $Object = ConvertFrom-Json -InputObject $Text -ErrorAction Stop
        if ($Object -isnot [pscustomobject]) { throw 'Expected one JSON object.' }
        return $Object
    }
    Add-Type -AssemblyName System.Net.Http
    $Handler = [Net.Http.HttpClientHandler]::new(); $Handler.AllowAutoRedirect = $false
    $Client = [Net.Http.HttpClient]::new($Handler); $Client.Timeout = [Threading.Timeout]::InfiniteTimeSpan
    function Http($Method,$Url,$Seconds,$Body,$Evidence) {
        $Request = [Net.Http.HttpRequestMessage]::new([Net.Http.HttpMethod]::new($Method),$Url)
        $Request.Headers.Accept.ParseAdd('application/json')
        if ($null -ne $Body) { $Request.Content = [Net.Http.StringContent]::new((ConvertTo-Json -InputObject $Body -Compress),[Text.Encoding]::UTF8,'application/json') }
        $Cancel = [Threading.CancellationTokenSource]::new(); $Cancel.CancelAfter([TimeSpan]::FromSeconds($Seconds))
        $Response = $null; $Record = @{method=$Method;url=$Url;status=0;body='';error=$null}
        try { $Response=$Client.SendAsync($Request,$Cancel.Token).GetAwaiter().GetResult(); $Record.status=[int]$Response.StatusCode; $Record.body=$Response.Content.ReadAsStringAsync().GetAwaiter().GetResult() }
        catch { $Record.error=$_.Exception.GetBaseException().Message }
        finally { if ($Response) {$Response.Dispose()}; $Request.Dispose(); $Cancel.Dispose() }
        Save-Json $Evidence $Record
        return [pscustomobject]$Record
    }
    try {
        if ($Profile) {
            $H = Http GET "$Tester/openapi.json" 30 $null 'schema-http.json'
            if ($H.status -ne 200) { throw "Schema HTTP $($H.status); cannot confirm requested profile." }
            $Schema = Read-Object $H.body
            if (@($Schema.paths.'/test/setup'.post.requestBody.content.'application/json'.schema.properties.profile.enum) -cnotcontains $Profile) { throw 'Requested profile is not advertised; no setup sent.' }
        }
        $Body = @{target_url=$Target}; if ($Profile) {$Body.profile=$Profile}
        $H = Http POST "$Tester/test/setup" 30 $Body 'setup-http.json'
        if ($H.status -ne 201) { throw "Setup HTTP $($H.status): $($H.body) $($H.error). No run sent." }
        $Id = (Read-Object $H.body).session_id
        if ($Id -isnot [string] -or [string]::IsNullOrWhiteSpace($Id) -or $Id.Length -gt 200) { throw 'Setup returned no valid session_id.' }
        Save-Json 'session.json' @{format='aimark-hosted-session-v1';mode=$Mode;tester_url=$Tester;target_url=$Target;profile=$Profile;session_id=$Id}
        [IO.File]::WriteAllText((Join-Path $Folder 'run-post-attempted.txt'),'Run POST must not be repeated.')
        $H = Http POST "$Tester/test/run" 240 @{session_id=$Id} 'run-http.json'
        if ($H.status -ne 200) { [Console]::Error.WriteLine("Run HTTP $($H.status); retrieving the saved report using GET only.") }
        $Deadline = [DateTime]::UtcNow.AddSeconds(240); $Attempt = 0
        while ($true) {
            $Left = [int][Math]::Ceiling(($Deadline-[DateTime]::UtcNow).TotalSeconds)
            if ($Left -le 0) { throw "Report deadline exceeded. Keep $Folder/session.json for GET-only recovery." }
            $Attempt++
            $H = Http GET "$Tester/test/report?session_id=$([Uri]::EscapeDataString($Id))" ([Math]::Min(30,$Left)) $null "report-http-$Attempt.json"
            if ($H.status -eq 200) { $Report = Read-Object $H.body; break }
            if ($H.status -notin @(0,409) -and $H.status -lt 500) { throw "Report HTTP $($H.status): $($H.body)" }
            Start-Sleep -Seconds 2
        }
        Save-Json 'report.json' $Report
        if ($Report.session_id -cne $Id -or $Report.target_url -isnot [string] -or $Report.target_url.TrimEnd('/') -cne $Target -or ($Profile -and $Report.profile -cne $Profile)) { throw 'Wrong report session, target or profile.' }
        if ($Report.results -isnot [array] -or $Report.results.Count -eq 0 -or $null -eq $Report.coverage) { throw 'Report has no results or coverage.' }
        $Seen = [Collections.Generic.HashSet[string]]::new([StringComparer]::Ordinal)
        foreach ($Case in $Report.results) {
            if ($Case.test_id -isnot [string] -or [string]::IsNullOrWhiteSpace($Case.test_id) -or -not $Seen.Add($Case.test_id) -or $Case.outcome -cnotin @('pass','fail','error','skip') -or $Case.message -isnot [string] -or [string]::IsNullOrWhiteSpace($Case.message)) { throw 'Invalid or duplicate test cases.' }
        }
        $Bad = @($Report.results | Where-Object {$_.outcome -cne 'pass'}).Count
        $global:LASTEXITCODE = [int]($Bad -gt 0)
        [Console]::Error.WriteLine("$($Report.results.Count) cases; $Bad non-passing. Report: $Folder/report.json")
        ConvertTo-Json -InputObject $Report -Depth 64
    } catch { $global:LASTEXITCODE=2; Write-Error -ErrorAction Continue $_ }
    finally { $Client.Dispose() }
}
```

<details>
<summary>AIMArk tests itself — complete PowerShell command</summary>

```powershell
& {
    $Mode = 'self'
    $CompanionTester = ''
    $ErrorActionPreference = 'Stop'
    $global:LASTEXITCODE = 2
    $Mode = $Mode.ToLowerInvariant()
    if ($Mode -cnotin @('self','companion','reverse')) { throw 'Mode must be self, companion or reverse.' }
    $Tester = 'http://aimark-env.eba-vhpawqa3.us-east-2.elasticbeanstalk.com/tester'
    $Target = 'http://aimark-env.eba-vhpawqa3.us-east-2.elasticbeanstalk.com/system'
    $Profile = 'text-v1'
    if ($Mode -eq 'companion') {
        $Target = 'https://watermarking-photos.yawvjzrj1m7q6.us-east-2.cs.amazonlightsail.com/system'
        $Profile = 'companion-survey-v1'
    }
    if ($Mode -eq 'reverse') {
        if (-not $CompanionTester) { $CompanionTester = Read-Host 'Confirmed companion TESTER API base URL (not its /system URL)' }
        if ($CompanionTester -match '(?i)CONFIRMED-COMPANION-TESTER-BASE|ACTUAL-CONFIRMED|REPLACE_WITH') { throw 'That is a placeholder, not a tester URL. No HTTP requests were sent.' }
        $U = $null
        if (-not $CompanionTester -or -not [Uri]::TryCreate($CompanionTester,[UriKind]::Absolute,[ref]$U) -or $U.Scheme -notin @('http','https') -or $U.UserInfo -or $U.Query -or $U.Fragment -or $U.IsLoopback) { throw 'Supply the confirmed public companion tester URL.' }
        $HostName = $U.DnsSafeHost.TrimEnd('.')
        if ($HostName -ieq 'aimark-env.eba-vhpawqa3.us-east-2.elasticbeanstalk.com' -or ($HostName -ieq 'watermarking-photos.yawvjzrj1m7q6.us-east-2.cs.amazonlightsail.com' -and $U.AbsolutePath.TrimEnd('/') -ceq '/system')) { throw 'The known companion /system base and AIMArk itself are not companion runners.' }
        $Tester = $U.AbsoluteUri.TrimEnd('/'); $Profile = ''
    }
    $Folder = Join-Path (Get-Location) ('remote-test-' + [Guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory -Path $Folder -ErrorAction Stop | Out-Null
    [Console]::Error.WriteLine("Saved data: $Folder")
    function Save-Json($Name,$Value) {
        [IO.File]::WriteAllText((Join-Path $Folder $Name), ((ConvertTo-Json -InputObject $Value -Depth 64) + [Environment]::NewLine), [Text.UTF8Encoding]::new($false))
    }
    function Read-Object([string]$Text) {
        if (-not $Text.Trim().StartsWith('{')) { throw 'Expected JSON, not HTML or an empty response.' }
        $Object = ConvertFrom-Json -InputObject $Text -ErrorAction Stop
        if ($Object -isnot [pscustomobject]) { throw 'Expected one JSON object.' }
        return $Object
    }
    Add-Type -AssemblyName System.Net.Http
    $Handler = [Net.Http.HttpClientHandler]::new(); $Handler.AllowAutoRedirect = $false
    $Client = [Net.Http.HttpClient]::new($Handler); $Client.Timeout = [Threading.Timeout]::InfiniteTimeSpan
    function Http($Method,$Url,$Seconds,$Body,$Evidence) {
        $Request = [Net.Http.HttpRequestMessage]::new([Net.Http.HttpMethod]::new($Method),$Url)
        $Request.Headers.Accept.ParseAdd('application/json')
        if ($null -ne $Body) { $Request.Content = [Net.Http.StringContent]::new((ConvertTo-Json -InputObject $Body -Compress),[Text.Encoding]::UTF8,'application/json') }
        $Cancel = [Threading.CancellationTokenSource]::new(); $Cancel.CancelAfter([TimeSpan]::FromSeconds($Seconds))
        $Response = $null; $Record = @{method=$Method;url=$Url;status=0;body='';error=$null}
        try { $Response=$Client.SendAsync($Request,$Cancel.Token).GetAwaiter().GetResult(); $Record.status=[int]$Response.StatusCode; $Record.body=$Response.Content.ReadAsStringAsync().GetAwaiter().GetResult() }
        catch { $Record.error=$_.Exception.GetBaseException().Message }
        finally { if ($Response) {$Response.Dispose()}; $Request.Dispose(); $Cancel.Dispose() }
        Save-Json $Evidence $Record
        return [pscustomobject]$Record
    }
    try {
        if ($Profile) {
            $H = Http GET "$Tester/openapi.json" 30 $null 'schema-http.json'
            if ($H.status -ne 200) { throw "Schema HTTP $($H.status); cannot confirm requested profile." }
            $Schema = Read-Object $H.body
            if (@($Schema.paths.'/test/setup'.post.requestBody.content.'application/json'.schema.properties.profile.enum) -cnotcontains $Profile) { throw 'Requested profile is not advertised; no setup sent.' }
        }
        $Body = @{target_url=$Target}; if ($Profile) {$Body.profile=$Profile}
        $H = Http POST "$Tester/test/setup" 30 $Body 'setup-http.json'
        if ($H.status -ne 201) { throw "Setup HTTP $($H.status): $($H.body) $($H.error). No run sent." }
        $Id = (Read-Object $H.body).session_id
        if ($Id -isnot [string] -or [string]::IsNullOrWhiteSpace($Id) -or $Id.Length -gt 200) { throw 'Setup returned no valid session_id.' }
        Save-Json 'session.json' @{format='aimark-hosted-session-v1';mode=$Mode;tester_url=$Tester;target_url=$Target;profile=$Profile;session_id=$Id}
        [IO.File]::WriteAllText((Join-Path $Folder 'run-post-attempted.txt'),'Run POST must not be repeated.')
        $H = Http POST "$Tester/test/run" 240 @{session_id=$Id} 'run-http.json'
        if ($H.status -ne 200) { [Console]::Error.WriteLine("Run HTTP $($H.status); retrieving the saved report using GET only.") }
        $Deadline = [DateTime]::UtcNow.AddSeconds(240); $Attempt = 0
        while ($true) {
            $Left = [int][Math]::Ceiling(($Deadline-[DateTime]::UtcNow).TotalSeconds)
            if ($Left -le 0) { throw "Report deadline exceeded. Keep $Folder/session.json for GET-only recovery." }
            $Attempt++
            $H = Http GET "$Tester/test/report?session_id=$([Uri]::EscapeDataString($Id))" ([Math]::Min(30,$Left)) $null "report-http-$Attempt.json"
            if ($H.status -eq 200) { $Report = Read-Object $H.body; break }
            if ($H.status -notin @(0,409) -and $H.status -lt 500) { throw "Report HTTP $($H.status): $($H.body)" }
            Start-Sleep -Seconds 2
        }
        Save-Json 'report.json' $Report
        if ($Report.session_id -cne $Id -or $Report.target_url -isnot [string] -or $Report.target_url.TrimEnd('/') -cne $Target -or ($Profile -and $Report.profile -cne $Profile)) { throw 'Wrong report session, target or profile.' }
        if ($Report.results -isnot [array] -or $Report.results.Count -eq 0 -or $null -eq $Report.coverage) { throw 'Report has no results or coverage.' }
        $Seen = [Collections.Generic.HashSet[string]]::new([StringComparer]::Ordinal)
        foreach ($Case in $Report.results) {
            if ($Case.test_id -isnot [string] -or [string]::IsNullOrWhiteSpace($Case.test_id) -or -not $Seen.Add($Case.test_id) -or $Case.outcome -cnotin @('pass','fail','error','skip') -or $Case.message -isnot [string] -or [string]::IsNullOrWhiteSpace($Case.message)) { throw 'Invalid or duplicate test cases.' }
        }
        $Bad = @($Report.results | Where-Object {$_.outcome -cne 'pass'}).Count
        $global:LASTEXITCODE = [int]($Bad -gt 0)
        [Console]::Error.WriteLine("$($Report.results.Count) cases; $Bad non-passing. Report: $Folder/report.json")
        ConvertTo-Json -InputObject $Report -Depth 64
    } catch { $global:LASTEXITCODE=2; Write-Error -ErrorAction Continue $_ }
    finally { $Client.Dispose() }
}
```

</details>

<details>
<summary>Companion tests AIMArk — complete PowerShell command</summary>

Enter the companion's real tester API base when prompted. The known companion `/system` address prepares application sessions and does not launch its own suite. For automation, set `$CompanionTester` inside this complete block to the confirmed tester address instead of leaving it blank.

```powershell
& {
    $Mode = 'reverse'
    $CompanionTester = ''
    $ErrorActionPreference = 'Stop'
    $global:LASTEXITCODE = 2
    $Mode = $Mode.ToLowerInvariant()
    if ($Mode -cnotin @('self','companion','reverse')) { throw 'Mode must be self, companion or reverse.' }
    $Tester = 'http://aimark-env.eba-vhpawqa3.us-east-2.elasticbeanstalk.com/tester'
    $Target = 'http://aimark-env.eba-vhpawqa3.us-east-2.elasticbeanstalk.com/system'
    $Profile = 'text-v1'
    if ($Mode -eq 'companion') {
        $Target = 'https://watermarking-photos.yawvjzrj1m7q6.us-east-2.cs.amazonlightsail.com/system'
        $Profile = 'companion-survey-v1'
    }
    if ($Mode -eq 'reverse') {
        if (-not $CompanionTester) { $CompanionTester = Read-Host 'Confirmed companion TESTER API base URL (not its /system URL)' }
        if ($CompanionTester -match '(?i)CONFIRMED-COMPANION-TESTER-BASE|ACTUAL-CONFIRMED|REPLACE_WITH') { throw 'That is a placeholder, not a tester URL. No HTTP requests were sent.' }
        $U = $null
        if (-not $CompanionTester -or -not [Uri]::TryCreate($CompanionTester,[UriKind]::Absolute,[ref]$U) -or $U.Scheme -notin @('http','https') -or $U.UserInfo -or $U.Query -or $U.Fragment -or $U.IsLoopback) { throw 'Supply the confirmed public companion tester URL.' }
        $HostName = $U.DnsSafeHost.TrimEnd('.')
        if ($HostName -ieq 'aimark-env.eba-vhpawqa3.us-east-2.elasticbeanstalk.com' -or ($HostName -ieq 'watermarking-photos.yawvjzrj1m7q6.us-east-2.cs.amazonlightsail.com' -and $U.AbsolutePath.TrimEnd('/') -ceq '/system')) { throw 'The known companion /system base and AIMArk itself are not companion runners.' }
        $Tester = $U.AbsoluteUri.TrimEnd('/'); $Profile = ''
    }
    $Folder = Join-Path (Get-Location) ('remote-test-' + [Guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory -Path $Folder -ErrorAction Stop | Out-Null
    [Console]::Error.WriteLine("Saved data: $Folder")
    function Save-Json($Name,$Value) {
        [IO.File]::WriteAllText((Join-Path $Folder $Name), ((ConvertTo-Json -InputObject $Value -Depth 64) + [Environment]::NewLine), [Text.UTF8Encoding]::new($false))
    }
    function Read-Object([string]$Text) {
        if (-not $Text.Trim().StartsWith('{')) { throw 'Expected JSON, not HTML or an empty response.' }
        $Object = ConvertFrom-Json -InputObject $Text -ErrorAction Stop
        if ($Object -isnot [pscustomobject]) { throw 'Expected one JSON object.' }
        return $Object
    }
    Add-Type -AssemblyName System.Net.Http
    $Handler = [Net.Http.HttpClientHandler]::new(); $Handler.AllowAutoRedirect = $false
    $Client = [Net.Http.HttpClient]::new($Handler); $Client.Timeout = [Threading.Timeout]::InfiniteTimeSpan
    function Http($Method,$Url,$Seconds,$Body,$Evidence) {
        $Request = [Net.Http.HttpRequestMessage]::new([Net.Http.HttpMethod]::new($Method),$Url)
        $Request.Headers.Accept.ParseAdd('application/json')
        if ($null -ne $Body) { $Request.Content = [Net.Http.StringContent]::new((ConvertTo-Json -InputObject $Body -Compress),[Text.Encoding]::UTF8,'application/json') }
        $Cancel = [Threading.CancellationTokenSource]::new(); $Cancel.CancelAfter([TimeSpan]::FromSeconds($Seconds))
        $Response = $null; $Record = @{method=$Method;url=$Url;status=0;body='';error=$null}
        try { $Response=$Client.SendAsync($Request,$Cancel.Token).GetAwaiter().GetResult(); $Record.status=[int]$Response.StatusCode; $Record.body=$Response.Content.ReadAsStringAsync().GetAwaiter().GetResult() }
        catch { $Record.error=$_.Exception.GetBaseException().Message }
        finally { if ($Response) {$Response.Dispose()}; $Request.Dispose(); $Cancel.Dispose() }
        Save-Json $Evidence $Record
        return [pscustomobject]$Record
    }
    try {
        if ($Profile) {
            $H = Http GET "$Tester/openapi.json" 30 $null 'schema-http.json'
            if ($H.status -ne 200) { throw "Schema HTTP $($H.status); cannot confirm requested profile." }
            $Schema = Read-Object $H.body
            if (@($Schema.paths.'/test/setup'.post.requestBody.content.'application/json'.schema.properties.profile.enum) -cnotcontains $Profile) { throw 'Requested profile is not advertised; no setup sent.' }
        }
        $Body = @{target_url=$Target}; if ($Profile) {$Body.profile=$Profile}
        $H = Http POST "$Tester/test/setup" 30 $Body 'setup-http.json'
        if ($H.status -ne 201) { throw "Setup HTTP $($H.status): $($H.body) $($H.error). No run sent." }
        $Id = (Read-Object $H.body).session_id
        if ($Id -isnot [string] -or [string]::IsNullOrWhiteSpace($Id) -or $Id.Length -gt 200) { throw 'Setup returned no valid session_id.' }
        Save-Json 'session.json' @{format='aimark-hosted-session-v1';mode=$Mode;tester_url=$Tester;target_url=$Target;profile=$Profile;session_id=$Id}
        [IO.File]::WriteAllText((Join-Path $Folder 'run-post-attempted.txt'),'Run POST must not be repeated.')
        $H = Http POST "$Tester/test/run" 240 @{session_id=$Id} 'run-http.json'
        if ($H.status -ne 200) { [Console]::Error.WriteLine("Run HTTP $($H.status); retrieving the saved report using GET only.") }
        $Deadline = [DateTime]::UtcNow.AddSeconds(240); $Attempt = 0
        while ($true) {
            $Left = [int][Math]::Ceiling(($Deadline-[DateTime]::UtcNow).TotalSeconds)
            if ($Left -le 0) { throw "Report deadline exceeded. Keep $Folder/session.json for GET-only recovery." }
            $Attempt++
            $H = Http GET "$Tester/test/report?session_id=$([Uri]::EscapeDataString($Id))" ([Math]::Min(30,$Left)) $null "report-http-$Attempt.json"
            if ($H.status -eq 200) { $Report = Read-Object $H.body; break }
            if ($H.status -notin @(0,409) -and $H.status -lt 500) { throw "Report HTTP $($H.status): $($H.body)" }
            Start-Sleep -Seconds 2
        }
        Save-Json 'report.json' $Report
        if ($Report.session_id -cne $Id -or $Report.target_url -isnot [string] -or $Report.target_url.TrimEnd('/') -cne $Target -or ($Profile -and $Report.profile -cne $Profile)) { throw 'Wrong report session, target or profile.' }
        if ($Report.results -isnot [array] -or $Report.results.Count -eq 0 -or $null -eq $Report.coverage) { throw 'Report has no results or coverage.' }
        $Seen = [Collections.Generic.HashSet[string]]::new([StringComparer]::Ordinal)
        foreach ($Case in $Report.results) {
            if ($Case.test_id -isnot [string] -or [string]::IsNullOrWhiteSpace($Case.test_id) -or -not $Seen.Add($Case.test_id) -or $Case.outcome -cnotin @('pass','fail','error','skip') -or $Case.message -isnot [string] -or [string]::IsNullOrWhiteSpace($Case.message)) { throw 'Invalid or duplicate test cases.' }
        }
        $Bad = @($Report.results | Where-Object {$_.outcome -cne 'pass'}).Count
        $global:LASTEXITCODE = [int]($Bad -gt 0)
        [Console]::Error.WriteLine("$($Report.results.Count) cases; $Bad non-passing. Report: $Folder/report.json")
        ConvertTo-Json -InputObject $Report -Depth 64
    } catch { $global:LASTEXITCODE=2; Write-Error -ErrorAction Continue $_ }
    finally { $Client.Dispose() }
}
```

</details>

After the complete command, `$LASTEXITCODE` is 0 if every case passed, 1 if any case failed/errored/was skipped, and 2 for usage/protocol/transport failures. Final JSON is printed and saved as UTF-8 `report.json` in the new `remote-test-...` directory. For another stdout copy, add `> ./report-copy.json` after the final `}`. The automatically saved report remains UTF-8 regardless of shell redirection encoding.

### Unix Bash: complete commands

Copy the complete subshell from `(` through `)`. It leaves the terminal open and saves report/session/HTTP evidence in a new `hosted-test-...` directory. For reverse automation, supply the confirmed tester URL inside the command; an interactive terminal otherwise prompts for it.

**AIMArk tests the companion — complete command:**

```bash
(
  # Paste this entire compound command into Bash. Requires curl + jq 1.6+ only.
  # f TESTER_BASE SYSTEM_BASE [PROFILE] [reverse]; edit ONE invocation below.
  # Exit 0: all cases pass; 1: fail/error/skip; 2: protocol/connection error.
  set -Eeuo pipefail
  folder=''
  trap 'printf "Command failed; retain saved data: %s\n" "${folder:-not-created}" >&2; exit 2' ERR
  die() { printf '%s\n' "$*" >&2; exit 2; }
  command -v curl >/dev/null || die 'curl is required.'
  command -v jq >/dev/null || die 'jq 1.6+ is required; no Python is used.'
  f() {
    local tester=$1 target=$2 profile=${3:-} direction=${4:-} n=0 status rc body id file deadline left
    while [[ $tester == */ ]]; do tester=${tester%/}; done
    while [[ $target == */ ]]; do target=${target%/}; done
    jq -ne --arg t "$tester" --arg u "$target" '
      [$t,$u]|all(.[];test("^https?://[^/?#@[:space:]]+(/[^?#[:space:]]*)?$") and
      (contains("\\")|not) and (test("(?i)^https?://(localhost([:/]|$)|127\\.|0\\.0\\.0\\.0|\\[::(1)?\\])")|not))' >/dev/null || die 'Use public HTTP(S) base URLs, without credentials/query/fragment.'
    [[ -z $direction || $direction == reverse ]] || die 'Optional direction must be reverse.'
    if [[ $direction == reverse ]]; then
      local authority=${tester#*://}; authority=${authority%%/*}
      local host=${authority%%:*} path=${tester#*://}; path=${path#"$authority"}
      host=$(printf '%s' "${host%.}" | tr '[:upper:]' '[:lower:]')
      [[ $host != aimark-env.eba-vhpawqa3.us-east-2.elasticbeanstalk.com && ! ( $host == watermarking-photos.yawvjzrj1m7q6.us-east-2.cs.amazonlightsail.com && $path == /system ) ]] || die 'Reverse needs the confirmed companion runner, not AIMArk or its known system base.'
    fi
    folder=$(mktemp -d "$PWD/hosted-test-$(date -u +%Y%m%dT%H%M%SZ)-XXXXXX")
    printf 'Saved data: %s\n' "$folder" >&2
    req() {
      local method=$1 url=$2 seconds=$3 request=${4:-}
      n=$((n+1)); body="$folder/http-$n.body"; rc=0
      local args=(--disable --globoff --silent --show-error --proto '=http,https' --connect-timeout 10 --max-time "$seconds" --request "$method" --header 'Accept: application/json' --header 'Accept-Encoding: identity' --dump-header "$folder/http-$n.headers.txt" --output "$body" --stderr "$folder/http-$n.stderr.txt" --write-out '%{http_code}')
      [[ -z $request ]] || args+=(--header 'Content-Type: application/json' --data-binary "@$request")
      status=$(curl "${args[@]}" "$url") || rc=$?
      [[ $status =~ ^[0-9]{3}$ ]] || status=000
      jq -n --arg m "$method" --arg u "$url" --arg s "$status" --argjson c "$rc" '{method:$m,url:$u,status:($s|tonumber),curl_exit:$c}' > "$folder/http-$n.json"
      printf '%s: HTTP %s; curl exit %s\n' "$method" "$status" "$rc" >&2
    }
    object() { jq -se 'length==1 and (.[0]|type=="object")' "$body" >/dev/null || die "Expected one JSON object; inspect $body."; }
    if [[ -n $profile ]]; then
      req GET "$tester/openapi.json" 30
      [[ $rc -eq 0 && $status == 200 ]] || die 'Cannot confirm requested profile; no setup sent.'
      object
      jq -e --arg p "$profile" '.paths["/test/setup"].post.requestBody.content["application/json"].schema.properties.profile.enum as $e|($e|type=="array") and ($e|index($p)!=null)' "$body" >/dev/null || die 'Deployed tester does not advertise requested profile; no setup sent.'
    fi
    jq -n --arg t "$target" --arg p "$profile" '{target_url:$t}+(if $p=="" then {} else {profile:$p} end)' > "$folder/setup-request.json"
    req POST "$tester/test/setup" 30 "$folder/setup-request.json"
    [[ $rc -eq 0 && $status == 201 ]] || die "Setup must return HTTP 201; got $status. No run sent; inspect $body."
    object
    id=$(jq -er '.session_id|select(type=="string" and length>0 and length<=200 and test("\\S"))' "$body") || die 'Setup returned no valid session_id.'
    jq -n --arg t "$tester" --arg u "$target" --arg p "$profile" --arg id "$id" --arg m "${direction:-custom}" '{format:"aimark-hosted-session-v1",mode:$m,tester_url:$t,target_url:$u,profile:$p,session_id:$id}' > "$folder/session.json"
    jq -n --arg id "$id" '{session_id:$id}' > "$folder/run-request.json"
    (set -o noclobber; : > "$folder/run-post-attempted.txt") || die 'Run already attempted.'
    # Context and marker are durable BEFORE this single run POST. Never retry it.
    req POST "$tester/test/run" 240 "$folder/run-request.json"
    if [[ $rc -ne 0 || $status != 200 ]]; then printf 'Run response lost/failed; recovering the SAME ID with GET only.\n' >&2; fi
    id_query=$(jq -rn --arg id "$id" '$id|@uri'); deadline=$((SECONDS+240))
    while true; do
      left=$((deadline-SECONDS)); (( left>0 )) || die "Report pending/unavailable. Keep $folder/session.json; retrieve with GET later, never repeat POST."
      (( left<=30 )) || left=30
      req GET "$tester/test/report?session_id=$id_query" "$left"
      if [[ $rc -eq 0 && $status == 200 ]]; then object; jq . "$body" > "$folder/report.json"; break; fi
      if [[ $rc -eq 0 && $status != 000 && $status != 409 && $status -lt 500 ]]; then die "Report HTTP $status; inspect $body. Keep the session; do not repeat POST."; fi
      sleep 2
    done
    file="$folder/report.json"
    jq -e --arg id "$id" --arg u "$target" --arg p "$profile" '
      def text: type=="string" and test("\\S");
      .session_id==$id and .target_url==$u and ($p=="" or .profile==$p) and
      (.results|type=="array" and length>0) and
      all(.results[];type=="object" and (.test_id|text) and (.message|text) and
        (.outcome|IN("pass","fail","error","skip")) and
        (if .outcome=="error" then (.source|IN("tester","system","communication","unknown")) else true end)) and
      ((.results|map(.test_id)|length)==(.results|map(.test_id)|unique|length))' "$file" >/dev/null || die "Wrong session/target/profile or malformed report. Original saved: $file."
    printf 'Final report: %s\n' "$file" >&2
    jq . "$file"
    if jq -e 'all(.results[];.outcome=="pass")' "$file" >/dev/null; then exit 0; else exit 1; fi
  }
  f 'http://aimark-env.eba-vhpawqa3.us-east-2.elasticbeanstalk.com/tester' 'https://watermarking-photos.yawvjzrj1m7q6.us-east-2.cs.amazonlightsail.com/system' 'companion-survey-v1'
)
```

<details>
<summary>AIMArk tests itself — complete Bash command</summary>

```bash
(
  # Paste this entire compound command into Bash. Requires curl + jq 1.6+ only.
  # f TESTER_BASE SYSTEM_BASE [PROFILE] [reverse]; edit ONE invocation below.
  # Exit 0: all cases pass; 1: fail/error/skip; 2: protocol/connection error.
  set -Eeuo pipefail
  folder=''
  trap 'printf "Command failed; retain saved data: %s\n" "${folder:-not-created}" >&2; exit 2' ERR
  die() { printf '%s\n' "$*" >&2; exit 2; }
  command -v curl >/dev/null || die 'curl is required.'
  command -v jq >/dev/null || die 'jq 1.6+ is required; no Python is used.'
  f() {
    local tester=$1 target=$2 profile=${3:-} direction=${4:-} n=0 status rc body id file deadline left
    while [[ $tester == */ ]]; do tester=${tester%/}; done
    while [[ $target == */ ]]; do target=${target%/}; done
    jq -ne --arg t "$tester" --arg u "$target" '
      [$t,$u]|all(.[];test("^https?://[^/?#@[:space:]]+(/[^?#[:space:]]*)?$") and
      (contains("\\")|not) and (test("(?i)^https?://(localhost([:/]|$)|127\\.|0\\.0\\.0\\.0|\\[::(1)?\\])")|not))' >/dev/null || die 'Use public HTTP(S) base URLs, without credentials/query/fragment.'
    [[ -z $direction || $direction == reverse ]] || die 'Optional direction must be reverse.'
    if [[ $direction == reverse ]]; then
      local authority=${tester#*://}; authority=${authority%%/*}
      local host=${authority%%:*} path=${tester#*://}; path=${path#"$authority"}
      host=$(printf '%s' "${host%.}" | tr '[:upper:]' '[:lower:]')
      [[ $host != aimark-env.eba-vhpawqa3.us-east-2.elasticbeanstalk.com && ! ( $host == watermarking-photos.yawvjzrj1m7q6.us-east-2.cs.amazonlightsail.com && $path == /system ) ]] || die 'Reverse needs the confirmed companion runner, not AIMArk or its known system base.'
    fi
    folder=$(mktemp -d "$PWD/hosted-test-$(date -u +%Y%m%dT%H%M%SZ)-XXXXXX")
    printf 'Saved data: %s\n' "$folder" >&2
    req() {
      local method=$1 url=$2 seconds=$3 request=${4:-}
      n=$((n+1)); body="$folder/http-$n.body"; rc=0
      local args=(--disable --globoff --silent --show-error --proto '=http,https' --connect-timeout 10 --max-time "$seconds" --request "$method" --header 'Accept: application/json' --header 'Accept-Encoding: identity' --dump-header "$folder/http-$n.headers.txt" --output "$body" --stderr "$folder/http-$n.stderr.txt" --write-out '%{http_code}')
      [[ -z $request ]] || args+=(--header 'Content-Type: application/json' --data-binary "@$request")
      status=$(curl "${args[@]}" "$url") || rc=$?
      [[ $status =~ ^[0-9]{3}$ ]] || status=000
      jq -n --arg m "$method" --arg u "$url" --arg s "$status" --argjson c "$rc" '{method:$m,url:$u,status:($s|tonumber),curl_exit:$c}' > "$folder/http-$n.json"
      printf '%s: HTTP %s; curl exit %s\n' "$method" "$status" "$rc" >&2
    }
    object() { jq -se 'length==1 and (.[0]|type=="object")' "$body" >/dev/null || die "Expected one JSON object; inspect $body."; }
    if [[ -n $profile ]]; then
      req GET "$tester/openapi.json" 30
      [[ $rc -eq 0 && $status == 200 ]] || die 'Cannot confirm requested profile; no setup sent.'
      object
      jq -e --arg p "$profile" '.paths["/test/setup"].post.requestBody.content["application/json"].schema.properties.profile.enum as $e|($e|type=="array") and ($e|index($p)!=null)' "$body" >/dev/null || die 'Deployed tester does not advertise requested profile; no setup sent.'
    fi
    jq -n --arg t "$target" --arg p "$profile" '{target_url:$t}+(if $p=="" then {} else {profile:$p} end)' > "$folder/setup-request.json"
    req POST "$tester/test/setup" 30 "$folder/setup-request.json"
    [[ $rc -eq 0 && $status == 201 ]] || die "Setup must return HTTP 201; got $status. No run sent; inspect $body."
    object
    id=$(jq -er '.session_id|select(type=="string" and length>0 and length<=200 and test("\\S"))' "$body") || die 'Setup returned no valid session_id.'
    jq -n --arg t "$tester" --arg u "$target" --arg p "$profile" --arg id "$id" --arg m "${direction:-custom}" '{format:"aimark-hosted-session-v1",mode:$m,tester_url:$t,target_url:$u,profile:$p,session_id:$id}' > "$folder/session.json"
    jq -n --arg id "$id" '{session_id:$id}' > "$folder/run-request.json"
    (set -o noclobber; : > "$folder/run-post-attempted.txt") || die 'Run already attempted.'
    # Context and marker are durable BEFORE this single run POST. Never retry it.
    req POST "$tester/test/run" 240 "$folder/run-request.json"
    if [[ $rc -ne 0 || $status != 200 ]]; then printf 'Run response lost/failed; recovering the SAME ID with GET only.\n' >&2; fi
    id_query=$(jq -rn --arg id "$id" '$id|@uri'); deadline=$((SECONDS+240))
    while true; do
      left=$((deadline-SECONDS)); (( left>0 )) || die "Report pending/unavailable. Keep $folder/session.json; retrieve with GET later, never repeat POST."
      (( left<=30 )) || left=30
      req GET "$tester/test/report?session_id=$id_query" "$left"
      if [[ $rc -eq 0 && $status == 200 ]]; then object; jq . "$body" > "$folder/report.json"; break; fi
      if [[ $rc -eq 0 && $status != 000 && $status != 409 && $status -lt 500 ]]; then die "Report HTTP $status; inspect $body. Keep the session; do not repeat POST."; fi
      sleep 2
    done
    file="$folder/report.json"
    jq -e --arg id "$id" --arg u "$target" --arg p "$profile" '
      def text: type=="string" and test("\\S");
      .session_id==$id and .target_url==$u and ($p=="" or .profile==$p) and
      (.results|type=="array" and length>0) and
      all(.results[];type=="object" and (.test_id|text) and (.message|text) and
        (.outcome|IN("pass","fail","error","skip")) and
        (if .outcome=="error" then (.source|IN("tester","system","communication","unknown")) else true end)) and
      ((.results|map(.test_id)|length)==(.results|map(.test_id)|unique|length))' "$file" >/dev/null || die "Wrong session/target/profile or malformed report. Original saved: $file."
    printf 'Final report: %s\n' "$file" >&2
    jq . "$file"
    if jq -e 'all(.results[];.outcome=="pass")' "$file" >/dev/null; then exit 0; else exit 1; fi
  }
  f 'http://aimark-env.eba-vhpawqa3.us-east-2.elasticbeanstalk.com/tester' 'http://aimark-env.eba-vhpawqa3.us-east-2.elasticbeanstalk.com/system' 'text-v1'
)
```

</details>

<details>
<summary>Companion tests AIMArk — complete Bash command</summary>

```bash
(
  # Paste this entire compound command into Bash. Requires curl + jq 1.6+ only.
  # f TESTER_BASE SYSTEM_BASE [PROFILE] [reverse]; edit ONE invocation below.
  # Exit 0: all cases pass; 1: fail/error/skip; 2: protocol/connection error.
  set -Eeuo pipefail
  folder=''
  trap 'printf "Command failed; retain saved data: %s\n" "${folder:-not-created}" >&2; exit 2' ERR
  die() { printf '%s\n' "$*" >&2; exit 2; }
  command -v curl >/dev/null || die 'curl is required.'
  command -v jq >/dev/null || die 'jq 1.6+ is required; no Python is used.'
  f() {
    local tester=$1 target=$2 profile=${3:-} direction=${4:-} n=0 status rc body id file deadline left
    while [[ $tester == */ ]]; do tester=${tester%/}; done
    while [[ $target == */ ]]; do target=${target%/}; done
    jq -ne --arg t "$tester" --arg u "$target" '
      [$t,$u]|all(.[];test("^https?://[^/?#@[:space:]]+(/[^?#[:space:]]*)?$") and
      (contains("\\")|not) and (test("(?i)^https?://(localhost([:/]|$)|127\\.|0\\.0\\.0\\.0|\\[::(1)?\\])")|not))' >/dev/null || die 'Use public HTTP(S) base URLs, without credentials/query/fragment.'
    [[ -z $direction || $direction == reverse ]] || die 'Optional direction must be reverse.'
    if [[ $direction == reverse ]]; then
      local authority=${tester#*://}; authority=${authority%%/*}
      local host=${authority%%:*} path=${tester#*://}; path=${path#"$authority"}
      host=$(printf '%s' "${host%.}" | tr '[:upper:]' '[:lower:]')
      [[ $host != aimark-env.eba-vhpawqa3.us-east-2.elasticbeanstalk.com && ! ( $host == watermarking-photos.yawvjzrj1m7q6.us-east-2.cs.amazonlightsail.com && $path == /system ) ]] || die 'Reverse needs the confirmed companion runner, not AIMArk or its known system base.'
    fi
    folder=$(mktemp -d "$PWD/hosted-test-$(date -u +%Y%m%dT%H%M%SZ)-XXXXXX")
    printf 'Saved data: %s\n' "$folder" >&2
    req() {
      local method=$1 url=$2 seconds=$3 request=${4:-}
      n=$((n+1)); body="$folder/http-$n.body"; rc=0
      local args=(--disable --globoff --silent --show-error --proto '=http,https' --connect-timeout 10 --max-time "$seconds" --request "$method" --header 'Accept: application/json' --header 'Accept-Encoding: identity' --dump-header "$folder/http-$n.headers.txt" --output "$body" --stderr "$folder/http-$n.stderr.txt" --write-out '%{http_code}')
      [[ -z $request ]] || args+=(--header 'Content-Type: application/json' --data-binary "@$request")
      status=$(curl "${args[@]}" "$url") || rc=$?
      [[ $status =~ ^[0-9]{3}$ ]] || status=000
      jq -n --arg m "$method" --arg u "$url" --arg s "$status" --argjson c "$rc" '{method:$m,url:$u,status:($s|tonumber),curl_exit:$c}' > "$folder/http-$n.json"
      printf '%s: HTTP %s; curl exit %s\n' "$method" "$status" "$rc" >&2
    }
    object() { jq -se 'length==1 and (.[0]|type=="object")' "$body" >/dev/null || die "Expected one JSON object; inspect $body."; }
    if [[ -n $profile ]]; then
      req GET "$tester/openapi.json" 30
      [[ $rc -eq 0 && $status == 200 ]] || die 'Cannot confirm requested profile; no setup sent.'
      object
      jq -e --arg p "$profile" '.paths["/test/setup"].post.requestBody.content["application/json"].schema.properties.profile.enum as $e|($e|type=="array") and ($e|index($p)!=null)' "$body" >/dev/null || die 'Deployed tester does not advertise requested profile; no setup sent.'
    fi
    jq -n --arg t "$target" --arg p "$profile" '{target_url:$t}+(if $p=="" then {} else {profile:$p} end)' > "$folder/setup-request.json"
    req POST "$tester/test/setup" 30 "$folder/setup-request.json"
    [[ $rc -eq 0 && $status == 201 ]] || die "Setup must return HTTP 201; got $status. No run sent; inspect $body."
    object
    id=$(jq -er '.session_id|select(type=="string" and length>0 and length<=200 and test("\\S"))' "$body") || die 'Setup returned no valid session_id.'
    jq -n --arg t "$tester" --arg u "$target" --arg p "$profile" --arg id "$id" --arg m "${direction:-custom}" '{format:"aimark-hosted-session-v1",mode:$m,tester_url:$t,target_url:$u,profile:$p,session_id:$id}' > "$folder/session.json"
    jq -n --arg id "$id" '{session_id:$id}' > "$folder/run-request.json"
    (set -o noclobber; : > "$folder/run-post-attempted.txt") || die 'Run already attempted.'
    # Context and marker are durable BEFORE this single run POST. Never retry it.
    req POST "$tester/test/run" 240 "$folder/run-request.json"
    if [[ $rc -ne 0 || $status != 200 ]]; then printf 'Run response lost/failed; recovering the SAME ID with GET only.\n' >&2; fi
    id_query=$(jq -rn --arg id "$id" '$id|@uri'); deadline=$((SECONDS+240))
    while true; do
      left=$((deadline-SECONDS)); (( left>0 )) || die "Report pending/unavailable. Keep $folder/session.json; retrieve with GET later, never repeat POST."
      (( left<=30 )) || left=30
      req GET "$tester/test/report?session_id=$id_query" "$left"
      if [[ $rc -eq 0 && $status == 200 ]]; then object; jq . "$body" > "$folder/report.json"; break; fi
      if [[ $rc -eq 0 && $status != 000 && $status != 409 && $status -lt 500 ]]; then die "Report HTTP $status; inspect $body. Keep the session; do not repeat POST."; fi
      sleep 2
    done
    file="$folder/report.json"
    jq -e --arg id "$id" --arg u "$target" --arg p "$profile" '
      def text: type=="string" and test("\\S");
      .session_id==$id and .target_url==$u and ($p=="" or .profile==$p) and
      (.results|type=="array" and length>0) and
      all(.results[];type=="object" and (.test_id|text) and (.message|text) and
        (.outcome|IN("pass","fail","error","skip")) and
        (if .outcome=="error" then (.source|IN("tester","system","communication","unknown")) else true end)) and
      ((.results|map(.test_id)|length)==(.results|map(.test_id)|unique|length))' "$file" >/dev/null || die "Wrong session/target/profile or malformed report. Original saved: $file."
    printf 'Final report: %s\n' "$file" >&2
    jq . "$file"
    if jq -e 'all(.results[];.outcome=="pass")' "$file" >/dev/null; then exit 0; else exit 1; fi
  }
  companion_tester='' # Automation can fill in the confirmed tester base here.
  if [[ -z $companion_tester ]]; then
    read -r -p 'Confirmed companion TESTER API base URL (not /system): ' companion_tester </dev/tty || die 'Supply a confirmed companion tester URL.'
  fi
  case $companion_tester in *CONFIRMED-COMPANION-TESTER-BASE*|*REPLACE_WITH*) die 'That is a placeholder; no HTTP requests were sent.' ;; esac
  f "$companion_tester" 'http://aimark-env.eba-vhpawqa3.us-east-2.elasticbeanstalk.com/system' '' reverse
)
```

</details>

Use `echo "$?"` immediately afterward: 0 all-pass, 1 failed/errored/skipped cases, 2 usage/protocol/transport failure. Add `> ./report-copy.json` after the closing `)` to also redirect stdout. These are inline commands; there is no executable helper file to install.

### Recover the same session with HTTP GET only

The commands save `session.json` before sending the run POST once. If its response is lost or returns a proxy/server error, they retrieve the same stored report. A report GET returning 409 is pending. Run and report-poll phases each have a 240-second bound; schema/setup calls have 30-second bounds. If interrupted or that window expires, keep the session data and use GET-only recovery. Do not repeat setup/run as recovery.

```powershell
& {
    $S = Get-Content -LiteralPath './REPLACE_WITH_SAVED_DIRECTORY/session.json' -Raw | ConvertFrom-Json
    Invoke-RestMethod -TimeoutSec 30 -Uri ("$($S.tester_url)/test/report?session_id=$([Uri]::EscapeDataString($S.session_id))") | ConvertTo-Json -Depth 64
}
```

```bash
(
  S='./REPLACE_WITH_SAVED_DIRECTORY/session.json'
  T=$(jq -er '.tester_url' "$S") && I=$(jq -er '.session_id|@uri' "$S") &&
  curl --disable --globoff --silent --show-error --fail --max-time 30 "$T/test/report?session_id=$I"
)
```

Recovery retrieves data. Check the HTTP response, returned session, target, requested profile and all case outcomes. HTTP 200 alone is not a passing verdict. Session data can become unavailable after a hosted service restart or on a different instance.

### Readable JSON for every test

Test reports use two-space JSON indentation with each test entry on separate lines and a final newline. The direct commands also format JSON on the calling computer, including responses from a companion that sends compact JSON. Saved `report.json` files are expanded; raw HTTP evidence retains the original response bytes.

The edited AIMArk backend applies the same formatting to run/report responses, all-tests streaming responses, browser report downloads and system test reports after redeployment. API fields, statuses and report values are unchanged. The local tester OpenAPI description was corrected to describe the selected profile's 17 or 15 planned cases; the shared project/system specification was not changed. Log/message strings still contain valid JSON escapes such as `\n`; the terminal views below display those embedded line breaks normally without changing the JSON schema:

```powershell
$R = Get-Content -LiteralPath './report.json' -Raw | ConvertFrom-Json
if ($R.results) {
    $R.results | ForEach-Object { "{0} {1}" -f $_.outcome,$_.test_id; $_.message; '' }
} elseif ($R.output) { $R.output }
```

```bash
jq -r 'if has("results") then .results[] | "\(.outcome) \(.test_id)\n\(.message)\n" else .output // empty end' ./report.json
```

### All installed AIMArk server tests: a single console command

The README records a December 12, 2026 read-only check in which
`OPTIONS /tester/run-all` reportedly returned **HTTP 200** with
**`Allow: OPTIONS, POST`**, and the tester schema reportedly returned HTTP
200. The raw request/response evidence is not preserved in this repository, so
these observations are not independently verifiable here. They do not establish
that the suite passed or identify the deployed commit.

The following commands need no source checkout or launcher file:

```powershell
& {
    $Http = Invoke-WebRequest -UseBasicParsing -Method Post -MaximumRedirection 0 -TimeoutSec 660 -Headers @{Accept='application/json';'Accept-Encoding'='identity'} -Uri 'http://aimark-env.eba-vhpawqa3.us-east-2.elasticbeanstalk.com/tester/run-all'
    $Json = [string]$Http.Content
    if ($PSVersionTable.PSVersion.Major -ge 7) {
        Add-Type -AssemblyName System.Text.Json
        $Doc = [System.Text.Json.JsonDocument]::Parse($Json)
        $Options = [System.Text.Json.JsonSerializerOptions]::new()
        $Options.WriteIndented = $true
        $Options.Encoder = [System.Text.Encodings.Web.JavaScriptEncoder]::UnsafeRelaxedJsonEscaping
        try { [System.Text.Json.JsonSerializer]::Serialize($Doc.RootElement,$Doc.RootElement.GetType(),$Options) }
        finally { $Doc.Dispose() }
    } else {
        $Json | ConvertFrom-Json | ConvertTo-Json -Depth 64
    }
}
```

```bash
( set -o pipefail; curl --disable --globoff --silent --show-error --fail --connect-timeout 10 --max-time 660 --request POST --header 'Accept: application/json' --header 'Accept-Encoding: identity' 'http://aimark-env.eba-vhpawqa3.us-east-2.elasticbeanstalk.com/tester/run-all' | jq . )
```

Add `> ./aimark-all-tests.json` after the complete command to save its formatted JSON instead of printing it. The combined suite runs installed tests with temporary databases and in-process HTTP fixtures; the live API tests above exercise the selected public system. The combined suite preserves intentional long-audio skips. Inspect `status` and `report.successful`; HTTP success is not a passing test verdict. If this POST response is lost before a complete record arrives, do not automatically retry it: it exposes no early ID for recovery.

### Cross-team execution evidence

The committed reports in this version directory are dated **November 21,
2026**, not December 12. They record an AIMArk self-test with **15 pass, 0
fail**; a companion-profile test with **13 pass, 2 fail**; and a strict
optional-text companion test with **7 pass, 8 fail**. See
[`aimark-report.json`](aimark-report.json),
[`companion-report.json`](companion-report.json), and
[`companion-strict-report.json`](companion-strict-report.json), plus
[`docs/companion-verification/`](docs/companion-verification/).

The README previously reported December 12 outcomes of 16/1 for AIMArk and
13/2 for the companion, but matching dated JSON artifacts or raw execution
logs were not found in the repository. Treat those counts and their described
failure details as **unverified claims**, not as evidence. The read-only route
check above does not replace suite reports or claim new outcomes.

The companion YAML describes application operations and system session setup/report, not a companion suite-launching tester. A confirmed companion tester base implementing setup/run/report remains necessary for reverse execution. No companion runner URL is guessed, no placeholder is sent, and AIMArk's deployment cannot publish the companion's tests. AIMArk accepts incoming system sessions on its public `/system` base. If outgoing setup returns 403, the deployed target policy needs operator approval. HTTP commands cannot bypass it.

The backend structure and AWS configuration are unchanged. The local
`tester.openapi.yaml` now describes profile-specific case counts; no deployed
API schema or AWS configuration was changed. Optional file-based launchers
remain in `scripts/`; these direct commands do not use them.

## Optional file-based all-tests PowerShell launcher

After deploying this version to AIMArk's Elastic Beanstalk environment, run
the script from the Version 0.5 directory in Windows PowerShell 5.1 or PowerShell 7.

```powershell
.\scripts\run-all-tests.ps1
```

For a Windows PowerShell session that blocks scripts, launch this script with
`powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\run-all-tests.ps1`.

The script sends one empty POST to
`http://aimark-env.eba-vhpawqa3.us-east-2.elasticbeanstalk.com/tester/run-all`.
It accepts the approved public hostname and rejects loopback URLs. The server
runs the combined regression, unit, integration, and contract suite in a
worker and returns one JSON report on the same connection. Tests use temporary
databases and in-process HTTP fixtures. Use `> all-tests.json` to save the JSON.
The script exits 0 for a passing suite, 1 for test failures, and 2 for request
or runner errors. A different suite already running on the instance returns
HTTP 409. The worker's limit is 600 seconds.

Run the same suite directly with `python tester.py --all`. The existing
full-length audio stress case is reported as skipped unless the runner's
environment enables `ECE30861_LONG_AUDIO_TESTS=1`.

## Test AIMArk and the companion service

The tester now accepts both the Elastic Beanstalk and Lightsail system bases.
The original `text-v1` suite remains the default. Select
`profile: "companion-survey-v1"` during setup to test the companion's observed
survey and audio interface. Reports retain the profile and any failed cases.
See [companion commands and live results](docs/companion-verification/README.md)
for Windows and Unix examples, contract differences, and deployment settings.
Deployment state is independent of this checkout; inspect the public tester schema before selecting a profile.

The `text-v1` profile runs seventeen cases and `companion-survey-v1` runs
fifteen. Both include five shared upload and download checks. See
[PC startup commands](docs/companion-verification/PC-STARTUP.md)
for PowerShell and Unix setup, foreground startup, and commands for both hosted
systems. Launcher scripts are available in `scripts/`.

## Test the hosted services from any terminal

These commands contact the public deployments. The selected tester generates its fixtures and runs on its server; the calling laptop needs no Git, backend source, Python client, or local server. Windows examples use PowerShell 5.1/7 and `curl.exe`; Unix examples use Bash, curl, and ordinary shell utilities. Use a new empty working folder for each run because the examples write JSON and header files there. Paste a complete setup block, including its assignments, before using the shared run/report commands.

| Workflow | Tester that executes the suite | Target system | Setup profile |
| --- | --- | --- | --- |
| AIMArk standalone API self-test | `http://aimark-env.eba-vhpawqa3.us-east-2.elasticbeanstalk.com/tester` | `http://aimark-env.eba-vhpawqa3.us-east-2.elasticbeanstalk.com/system` | `text-v1` |
| AIMArk tests the companion | Same AIMArk tester | `https://watermarking-photos.yawvjzrj1m7q6.us-east-2.cs.amazonlightsail.com/system` | `companion-survey-v1` |
| Companion tests AIMArk | The companion team's **confirmed tester API base** | AIMArk's public `/system` base above | Omitted unless their contract defines one |

The companion's `/system` address is its system under test, not a confirmed remote runner. Obtain the actual tester address and confirm its `POST /test/setup`, `POST /test/run`, and `GET /test/report` interface before using the reverse example. Do not guess a `/tester` URL or substitute AIMArk's own tester. If their runner has a different interface, use their documented commands with AIMArk's `/system` as the target.

Tester setup sends `target_url` and receives a new ID. System setup instead receives a caller-owned `session_id` and `setup:{}`; it does not launch a suite. There is no `/system/test/run`. Keep each ID with the tester and target that created it.

### Check the deployed API before selecting a profile

Deployment state is separate from this checkout. Inspect the public setup schema and confirm that it advertises the requested profile. These read-only commands do not start a test:

```powershell
$Live = Invoke-RestMethod -TimeoutSec 30 -Uri 'http://aimark-env.eba-vhpawqa3.us-east-2.elasticbeanstalk.com/tester/openapi.json'
$Live.info.version
$Live.paths.'/test/setup'.post.requestBody.content.'application/json'.schema.properties.profile.enum
Invoke-RestMethod -TimeoutSec 30 -Uri 'http://aimark-env.eba-vhpawqa3.us-east-2.elasticbeanstalk.com/system/health'
```

```bash
curl --fail --silent --show-error --max-time 30 --output live-tester-schema.json 'http://aimark-env.eba-vhpawqa3.us-east-2.elasticbeanstalk.com/tester/openapi.json'
cat live-tester-schema.json
curl --fail --silent --show-error --max-time 30 'http://aimark-env.eba-vhpawqa3.us-east-2.elasticbeanstalk.com/system/health'
```

Select `companion-survey-v1` explicitly for the companion's survey/audio protocol. It does not establish conformance to the optional-text contract. Keep `text-v1` for AIMArk's own optional-text API. Do not silently switch profiles after failures or infer the deployed case count from this README; use the returned report.

In this checkout, `text-v1` defines 17 cases and `companion-survey-v1`
defines 15. The tester OpenAPI describes the selected profile rather than
assigning one fixed case count to both.

### PowerShell: choose one setup, then run and retrieve its report

**AIMArk standalone API self-test — setup:**

```powershell
$Tester = 'http://aimark-env.eba-vhpawqa3.us-east-2.elasticbeanstalk.com/tester'
$Target = 'http://aimark-env.eba-vhpawqa3.us-east-2.elasticbeanstalk.com/system'
$ExpectedProfile = 'text-v1'
$SessionId = $null
$SetupHttp = $null
$SetupHttp = Invoke-WebRequest -UseBasicParsing -Method Post -TimeoutSec 30 -ErrorAction Stop -Uri 'http://aimark-env.eba-vhpawqa3.us-east-2.elasticbeanstalk.com/tester/test/setup' -ContentType 'application/json' -Body '{"target_url":"http://aimark-env.eba-vhpawqa3.us-east-2.elasticbeanstalk.com/system","profile":"text-v1"}'
```

**AIMArk tests the companion — setup:** This uses the corrected literal URL and JSON, so the setup request itself has no dependency on previously initialized URL variables.

```powershell
$Tester = 'http://aimark-env.eba-vhpawqa3.us-east-2.elasticbeanstalk.com/tester'
$Target = 'https://watermarking-photos.yawvjzrj1m7q6.us-east-2.cs.amazonlightsail.com/system'
$ExpectedProfile = 'companion-survey-v1'
$SessionId = $null
$SetupHttp = $null
$SetupHttp = Invoke-WebRequest -UseBasicParsing -Method Post -TimeoutSec 30 -ErrorAction Stop -Uri 'http://aimark-env.eba-vhpawqa3.us-east-2.elasticbeanstalk.com/tester/test/setup' -ContentType 'application/json' -Body '{"target_url":"https://watermarking-photos.yawvjzrj1m7q6.us-east-2.cs.amazonlightsail.com/system","profile":"companion-survey-v1"}'
```

**Companion tests AIMArk — conditional setup:** Enter their actual confirmed tester base without a `/test/setup` suffix. This assumes their tester implements the shared lifecycle; no AIMArk-specific profile field is sent.

```powershell
$Tester = (Read-Host 'Confirmed COMPANION TESTER API base URL').Trim().TrimEnd('/')
$TesterUri = $null
if (-not [Uri]::TryCreate($Tester,[UriKind]::Absolute,[ref]$TesterUri) -or $TesterUri.Scheme -notin @('http','https') -or -not $TesterUri.Host -or $TesterUri.UserInfo -or $TesterUri.Query -or $TesterUri.Fragment) { throw 'Supply the confirmed HTTP(S) tester base.' }
$KnownSystem = $TesterUri.Scheme -eq 'https' -and $TesterUri.Host -ieq 'watermarking-photos.yawvjzrj1m7q6.us-east-2.cs.amazonlightsail.com' -and $TesterUri.Port -eq 443 -and $TesterUri.AbsolutePath.TrimEnd('/') -ceq '/system'
$OwnTester = $TesterUri.Scheme -eq 'http' -and $TesterUri.Host -ieq 'aimark-env.eba-vhpawqa3.us-east-2.elasticbeanstalk.com' -and $TesterUri.Port -eq 80 -and $TesterUri.AbsolutePath.TrimEnd('/') -ceq '/tester'
if ($KnownSystem -or $OwnTester) { throw 'Do not use the companion system or AIMArk tester as the companion runner.' }
$Target = 'http://aimark-env.eba-vhpawqa3.us-east-2.elasticbeanstalk.com/system'
$ExpectedProfile = $null
$SessionId = $null
$SetupHttp = $null
$SetupHttp = Invoke-WebRequest -UseBasicParsing -Method Post -TimeoutSec 30 -ErrorAction Stop -Uri "$Tester/test/setup" -ContentType 'application/json' -Body '{"target_url":"http://aimark-env.eba-vhpawqa3.us-east-2.elasticbeanstalk.com/system"}'
```

**Shared run/report commands:** Execute this once after exactly one successful setup above. Setup must return **201**. The run body contains only its returned ID. Results print to the terminal and are saved in `report.json`.

```powershell
if (Test-Path -LiteralPath run-post-attempted.txt) { throw 'Use GET-only recovery in this folder, or a new empty folder for a new suite.' }
if ($null -eq $SetupHttp -or $SetupHttp.StatusCode -ne 201) { throw 'Setup must succeed with HTTP 201 before run.' }
$SetupHttp.Content | Set-Content -LiteralPath setup-response.json -Encoding UTF8
$SessionId = ($SetupHttp.Content | ConvertFrom-Json).session_id
if ([string]::IsNullOrWhiteSpace($SessionId)) { throw 'Setup returned no session ID.' }
@{tester_url=$Tester;target_url=$Target;profile=$ExpectedProfile;session_id=$SessionId} | ConvertTo-Json | Set-Content -LiteralPath session-context.json -Encoding UTF8
Write-Host "Keep this session ID: $SessionId"
# This marker prevents accidentally repeating the POST in the same folder.
New-Item -ItemType File -Path run-post-attempted.txt -ErrorAction Stop | Out-Null
try {
    $Run = Invoke-RestMethod -Method Post -TimeoutSec 180 -ErrorAction Stop -Uri "$Tester/test/run" -ContentType 'application/json' -Body (@{session_id=$SessionId} | ConvertTo-Json -Compress)
    $Run | ConvertTo-Json -Depth 30 | Set-Content -LiteralPath run-response.json -Encoding UTF8
} catch {
    $Status = 0
    if ($_.Exception.Response) { $Status = [int]$_.Exception.Response.StatusCode }
    $_.ToString() | Set-Content -LiteralPath run-error.txt -Encoding UTF8
    if ($Status -ne 0 -and $Status -ne 409 -and $Status -lt 500) { throw }
    Write-Warning "Run response unavailable (HTTP $Status); retrieving the SAME report without another POST."
}
```

The following **GET-only** block completes report retrieval and is also the recovery command after a lost run response. It bounds each request by the remaining 180-second polling budget.

```powershell
$Deadline = [DateTime]::UtcNow.AddSeconds(180)
do {
    $Remaining = [int][Math]::Ceiling(($Deadline - [DateTime]::UtcNow).TotalSeconds)
    if ($Remaining -le 0) { throw 'Report still unavailable. Keep the ID and retrieve later; do not repeat run.' }
    try {
        $ReportHttp = Invoke-WebRequest -UseBasicParsing -TimeoutSec ([Math]::Min(20,$Remaining)) -ErrorAction Stop -Uri "$Tester/test/report?session_id=$([Uri]::EscapeDataString($SessionId))"
    } catch {
        $Status = 0
        if ($_.Exception.Response) { $Status = [int]$_.Exception.Response.StatusCode }
        if ($Status -ne 0 -and $Status -ne 409 -and $Status -lt 500) { throw }
        Start-Sleep -Seconds 1
        continue
    }
    if ($ReportHttp.StatusCode -ne 200) { throw 'Expected a finalized HTTP 200 report.' }
    $Report = $ReportHttp.Content | ConvertFrom-Json
    break
} while ($true)
$Json = $Report | ConvertTo-Json -Depth 30
$Json
$Json | Set-Content -LiteralPath report.json -Encoding UTF8
if ($Report.session_id -cne $SessionId -or $Report.target_url -cne $Target) { throw 'Report session or target mismatch.' }
if ($ExpectedProfile -and $Report.profile -cne $ExpectedProfile) { throw 'Report did not confirm the requested profile.' }
if ($null -eq $Report.results -or @($Report.results).Count -eq 0) { throw 'Report contains no cases.' }
$Cases = @($Report.results)
if (@($Cases | Where-Object {[string]::IsNullOrWhiteSpace([string]$_.test_id)}).Count -gt 0 -or @($Cases.test_id | Select-Object -Unique).Count -ne $Cases.Count) { throw 'Report has missing or duplicate test IDs.' }
$Report.results | Format-Table test_id,outcome,message -Wrap
if (@($Report.results | Where-Object {$_.outcome -cne 'pass'}).Count -gt 0) { Write-Warning 'Suite completed with nonpassing cases; preserve report.json.' }
```

To recover in a new terminal, enter the same output folder, restore these variables, and run only the GET-only block above:

```powershell
$Saved = Get-Content -LiteralPath session-context.json -Raw -Encoding UTF8 | ConvertFrom-Json
$Tester = $Saved.tester_url
$Target = $Saved.target_url
$ExpectedProfile = $Saved.profile
$SessionId = $Saved.session_id
```

### Bash: choose one setup, then run and retrieve its report

These examples use curl without Python or jq. Copy the fresh returned ID manually and inspect the final JSON, or let your agent parse that JSON. Never substitute a historical example ID. Run each workflow in a new empty folder.

**AIMArk standalone API self-test — setup:**

```bash
TESTER='http://aimark-env.eba-vhpawqa3.us-east-2.elasticbeanstalk.com/tester'
TARGET='http://aimark-env.eba-vhpawqa3.us-east-2.elasticbeanstalk.com/system'
EXPECTED_PROFILE='text-v1'
STATUS=$(curl --silent --show-error --max-time 30 -H 'Content-Type: application/json' --data '{"target_url":"http://aimark-env.eba-vhpawqa3.us-east-2.elasticbeanstalk.com/system","profile":"text-v1"}' -D setup.headers -o setup-response.json -w '%{http_code}' "$TESTER/test/setup")
printf 'Setup HTTP %s\n' "$STATUS"
cat setup-response.json
```

**AIMArk tests the companion — setup:**

```bash
TESTER='http://aimark-env.eba-vhpawqa3.us-east-2.elasticbeanstalk.com/tester'
TARGET='https://watermarking-photos.yawvjzrj1m7q6.us-east-2.cs.amazonlightsail.com/system'
EXPECTED_PROFILE='companion-survey-v1'
STATUS=$(curl --silent --show-error --max-time 30 -H 'Content-Type: application/json' --data '{"target_url":"https://watermarking-photos.yawvjzrj1m7q6.us-east-2.cs.amazonlightsail.com/system","profile":"companion-survey-v1"}' -D setup.headers -o setup-response.json -w '%{http_code}' "$TESTER/test/setup")
printf 'Setup HTTP %s\n' "$STATUS"
cat setup-response.json
```

**Companion tests AIMArk — conditional setup:** The other team must confirm this runner address and lifecycle. Enter neither their known `/system` address nor AIMArk's tester.

```bash
IFS= read -r -p 'Confirmed COMPANION TESTER API base URL: ' TESTER
while [[ $TESTER == */ ]]; do TESTER=${TESTER%/}; done
TARGET='http://aimark-env.eba-vhpawqa3.us-east-2.elasticbeanstalk.com/system'
EXPECTED_PROFILE=''
STATUS=000
CHECK_BASE=$(printf '%s' "$TESTER" | tr '[:upper:]' '[:lower:]')
URL_PATTERN='^https?://[A-Za-z0-9]([A-Za-z0-9.-]*[A-Za-z0-9])?(:[0-9]{1,5})?(/[A-Za-z0-9._~/-]*)?$'
OWN_PATTERN='^http://aimark-env\.eba-vhpawqa3\.us-east-2\.elasticbeanstalk\.com(:80)?/tester$'
SYSTEM_PATTERN='^https://watermarking-photos\.yawvjzrj1m7q6\.us-east-2\.cs\.amazonlightsail\.com(:443)?/system$'
if [[ ! $TESTER =~ $URL_PATTERN ]] || [[ $CHECK_BASE =~ $OWN_PATTERN ]] || [[ $CHECK_BASE =~ $SYSTEM_PATTERN ]]; then
    printf 'STOP: obtain the actual companion tester base.\n' >&2
else
    STATUS=$(curl --silent --show-error --max-time 30 -H 'Content-Type: application/json' --data '{"target_url":"http://aimark-env.eba-vhpawqa3.us-east-2.elasticbeanstalk.com/system"}' -D setup.headers -o setup-response.json -w '%{http_code}' "$TESTER/test/setup")
    printf 'Setup HTTP %s\n' "$STATUS"
    cat setup-response.json
fi
```

**Shared run/report block:** Paste only after setup **201**. The block saves the issuing tester, selected target/profile, and new ID before sending one run POST. It prints and saves the stored JSON. A subshell keeps an error from closing your terminal.

```bash
(
  [[ ${STATUS:-000} == 201 ]] || { printf 'Setup must return 201; no run sent.\n' >&2; exit 2; }
  [[ ! -e run-post-attempted.txt ]] || { printf 'Use report GET only in this folder.\n' >&2; exit 2; }
  IFS= read -r -p 'Copy only session_id from the setup response: ' SID
  [[ $SID =~ ^[A-Za-z0-9][A-Za-z0-9._-]{0,199}$ ]] || { printf 'Copy the exact simple returned ID.\n' >&2; exit 2; }
  printf '%s\n' "$TESTER" > tester-base.txt
  printf '%s\n' "$TARGET" > target-base.txt
  printf '%s\n' "$EXPECTED_PROFILE" > selected-profile.txt
  printf '%s\n' "$SID" > session-id.txt
  printf '{"session_id":"%s"}\n' "$SID" > run-request.json
  printf 'attempted\n' > run-post-attempted.txt
  if RUN_STATUS=$(curl --silent --show-error --max-time 180 -H 'Content-Type: application/json' --data-binary @run-request.json -D run.headers -o run-response.json -w '%{http_code}' "$TESTER/test/run"); then
    printf 'Run HTTP %s\n' "$RUN_STATUS"
    case "$RUN_STATUS" in 200|409|5??) ;; *) cat run-response.json; exit 2 ;; esac
  else
    printf 'Run response lost; GET the same report, do not repeat POST.\n' >&2
  fi
  END_SECONDS=$((SECONDS + 180))
  REPORT_STATUS=000
  while (( SECONDS < END_SECONDS )); do
    LEFT=$((END_SECONDS - SECONDS))
    (( LEFT > 0 )) || break
    LIMIT=$LEFT
    if (( LIMIT > 20 )); then LIMIT=20; fi
    if REPORT_STATUS=$(curl --silent --show-error --max-time "$LIMIT" --get --data-urlencode "session_id=$SID" -D report.headers -o report.json -w '%{http_code}' "$TESTER/test/report"); then
      case "$REPORT_STATUS" in
        200) break ;;
        409|5??) ;;
        *) cat report.json; exit 2 ;;
      esac
    else
      REPORT_STATUS=000
    fi
    sleep 1
  done
  [[ $REPORT_STATUS == 200 ]] || { printf 'Keep the ID and GET later; do not repeat run.\n' >&2; exit 2; }
  cat report.json
  printf '\nExpected tester: %s\nTarget: %s\nProfile, if selected: %s\nSession: %s\n' "$TESTER" "$TARGET" "$EXPECTED_PROFILE" "$SID"
)
```

Without a JSON parser, the reader must verify that report HTTP 200 contains the expected `session_id`, exact `target_url`, requested profile, a nonempty results array with unique test IDs, and all outcomes `pass`. A `fail`, `error`, or `skip` means it is not an all-pass result. Preserve those outcomes. To recover later from the same folder, send only GET; on 409 wait briefly and repeat GET within your chosen deadline:

```bash
IFS= read -r TESTER < tester-base.txt
IFS= read -r SID < session-id.txt
curl --silent --show-error --max-time 30 --get --data-urlencode "session_id=$SID" -D recovery.headers -o recovery-report.json -w 'Report HTTP %{http_code}\n' "$TESTER/test/report"
cat recovery-report.json
```

### Standalone browser tester: full or quick mode on AIMArk

This is a separate server-local regression suite. It uses form `mode=full|quick`, a 32-character browser run ID, and a 303 redirect. It does not accept `target_url`, has no setup call, and is different from the JSON API tester above. An active run may be reused; check the returned mode before describing it as a new full/quick run.

PowerShell: change only `$Mode` to `quick` for the faster run. It saves `browser-report.json` and the HTML result page.

```powershell
$Site = 'http://aimark-env.eba-vhpawqa3.us-east-2.elasticbeanstalk.com'
$Mode = 'full' # or 'quick'
$Status = curl.exe --silent --show-error --max-time 30 -D browser-start.headers -o browser-start.html -w '%{http_code}' --data-urlencode "mode=$Mode" "$Site/tester/run"
if ($LASTEXITCODE -ne 0 -or $Status -ne '303') { throw 'Browser start failed; inspect the saved response.' }
$BrowserId = [regex]::Match((Get-Content browser-start.headers -Raw), '[?&]run=([0-9a-f]{32})').Groups[1].Value
if (-not $BrowserId) { throw 'No browser run ID in Location.' }
$BrowserId | Set-Content -LiteralPath browser-run-id.txt -Encoding ASCII
$Deadline = [DateTime]::UtcNow.AddSeconds(210)
do {
    $Browser = Invoke-RestMethod -TimeoutSec 20 -Uri "$Site/tester/report/$BrowserId"
    $Browser | ConvertTo-Json -Depth 30 | Set-Content -LiteralPath browser-report.json -Encoding UTF8
    if ($Browser.status -ne 'running') { break }
    if ([DateTime]::UtcNow -ge $Deadline) { throw 'Keep the browser ID and query its report later.' }
    Start-Sleep -Seconds 2
} while ($true)
if ($Browser.id -cne $BrowserId -or $Browser.mode -cne $Mode) { throw 'Browser run ID or mode differs; inspect browser-report.json.' }
$Browser | ConvertTo-Json -Depth 30
curl.exe --fail --silent --show-error --max-time 30 -o browser-results.html "$Site/tester?run=$BrowserId"
if ($Browser.status -ne 'passed' -or $Browser.report.successful -ne $true -or $Browser.report.tests_run -le 0 -or $Browser.report.failures -ne 0 -or $Browser.report.errors -ne 0 -or $Browser.report.skipped -ne 0) { Write-Warning 'Browser suite did not pass every test group; read browser-report.json.' }
```

Bash: set `MODE=quick` for quick mode. Copy the 32-character ID from the returned `Location: /tester?run=...` header. Only proceed after HTTP 303.

```bash
SITE='http://aimark-env.eba-vhpawqa3.us-east-2.elasticbeanstalk.com'
MODE='full' # or 'quick'
curl --silent --show-error --max-time 30 --data-urlencode "mode=$MODE" -D - -o browser-start.html -w 'Start HTTP %{http_code}\n' "$SITE/tester/run"
```

```bash
IFS= read -r -p 'Browser run ID from Location (32 lowercase hex characters): ' BROWSER_ID
printf '%s\n' "$BROWSER_ID" > browser-run-id.txt
curl --silent --show-error --max-time 30 -o browser-report.json -w 'Report HTTP %{http_code}\n' "$SITE/tester/report/$BROWSER_ID"
cat browser-report.json
curl --fail --silent --show-error --max-time 30 --get --data-urlencode "run=$BROWSER_ID" -o browser-results.html "$SITE/tester"
printf 'Live HTML: %s/tester?run=%s\n' "$SITE" "$BROWSER_ID"
```

If `status` is `running`, repeat only the report/HTML GETs every two seconds, with an overall waiting limit such as 210 seconds; preserve the ID for later. A complete pass requires matching ID/mode, `status: passed`, `report.successful: true`, positive `tests_run`, and zero failures/errors/skips. Saved server HTML may reference site-relative assets; use the printed live HTML URL for original styling.

### Companion-owned tests calling AIMArk's system directly

The companion's own runner uses AIMArk's public `/system` base. Its tester prepares a caller-owned ID, sends its project calls, and reads coverage. These readiness commands do **not** launch the companion's suite or replace its own runner. Keep `X-Test-Session-Id` consistent on health, upload, polling, download, and detection; changing/dropping it makes scoped jobs unavailable. AIMArk's `POD_SYSTEM_URLS` controls outbound targets, not incoming system requests.

```powershell
$System = 'http://aimark-env.eba-vhpawqa3.us-east-2.elasticbeanstalk.com/system'
$CallerId = 'companion-' + [Guid]::NewGuid().ToString('N')
$Ready = Invoke-WebRequest -UseBasicParsing -Method Post -TimeoutSec 30 -ErrorAction Stop -Uri "$System/test/setup" -ContentType 'application/json' -Body (@{session_id=$CallerId;setup=@{}} | ConvertTo-Json -Compress)
if ($Ready.StatusCode -ne 201 -or ($Ready.Content | ConvertFrom-Json).session_id -cne $CallerId) { throw 'System did not prepare the requested caller ID.' }
Invoke-RestMethod -TimeoutSec 30 -Headers @{'X-Test-Session-Id'=$CallerId} -Uri "$System/health"
# Their runner now sends its own watermark-jobs/status/result/detect calls.
Invoke-RestMethod -TimeoutSec 30 -Uri "$System/test/report?session_id=$([Uri]::EscapeDataString($CallerId))" | ConvertTo-Json -Depth 20
```

```bash
SYSTEM='http://aimark-env.eba-vhpawqa3.us-east-2.elasticbeanstalk.com/system'
CALLER_ID="companion-$(date -u +%Y%m%dT%H%M%S)-$$-$RANDOM"
printf '{"session_id":"%s","setup":{}}\n' "$CALLER_ID" > system-setup-request.json
curl --silent --show-error --max-time 30 -H 'Content-Type: application/json' --data-binary @system-setup-request.json -D system-setup.headers -o system-setup-response.json -w 'Setup HTTP %{http_code}\n' "$SYSTEM/test/setup"
cat system-setup-response.json
# Require 201 and the same CALLER_ID before project calls.
curl --fail --silent --show-error --max-time 30 -H "X-Test-Session-Id: $CALLER_ID" "$SYSTEM/health"
# Their runner now sends its own watermark-jobs/status/result/detect calls.
curl --silent --show-error --max-time 30 --get --data-urlencode "session_id=$CALLER_ID" -o system-coverage.json -w 'Coverage HTTP %{http_code}\n' "$SYSTEM/test/report"
cat system-coverage.json
```

The checked-in system API accepts multipart `file` plus optional text `payload`
(at most 64 characters), not the survey fields `ai_status` and repeated
`ai_tools` described in the pod project contract. It implements metadata-based
watermarking in `system_service/media.py`; this is separate from the browser,
CLI, and FH-v1 content-based methods. Do not treat its local OpenAPI as proof
of conformance to a different or protected shared contract. Record the
discrepancy for pod/team resolution rather than silently changing the contract.
Upload returns 202; poll the job, download when completed, then detect that
download. The system coverage report contains `coverage.code`; it is not the
tester suite's `results`. Null coverage counts mean unavailable measurement.

### Error handling and server settings

- A fresh suite needs a fresh setup and ID. Never automatically repeat setup/upload/run POSTs after an uncertain response. Recover through job-status or report GETs.
- Tester setup 403 means the selected server rejects that target. `POD_SYSTEM_URLS`, when set, **replaces** defaults. The operator must retain every required target, for example both public system bases: `http://aimark-env.eba-vhpawqa3.us-east-2.elasticbeanstalk.com/system,https://watermarking-photos.yawvjzrj1m7q6.us-east-2.cs.amazonlightsail.com/system`. The companion may have its own target policy. These terminal calls do not edit AWS configuration.
- HTTP 200 is not an all-pass verdict. Read every case outcome and preserve failures/errors/skips. Do not assume a fixed case count or a coverage percentage.
- API tester IDs, browser run IDs, and watermark job IDs are different. Do not send one kind to another endpoint, duplicate `/system` in returned links, or use loopback URLs for remote tests.
- The examples use the public deployment names configured for this project. They are not a claim that the current checkout is deployed, that either site is reachable today, or that an unknown companion runner exists. Fetch the live schemas and inspect responses. These examples do not deploy or restart either service.

The following sections describe local installation, development startup, CLI tools, and implementation tests. They require the source tree; the remote HTTP commands above do not.

## Run the system and tester on separate URLs

The system accepts media over HTTP. The tester accepts a system base URL during setup, then sends its tests to that URL over HTTP. The two services can run on different machines. Install the dependencies once from this directory in PowerShell.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Start the **system** in one terminal.

```powershell
.\.venv\Scripts\python.exe -m uvicorn system_service.api:app --host 0.0.0.0 --port 8000
```

Start the **tester** in a second terminal. Set `POD_SYSTEM_URLS` before startup to select the systems it may contact. It accepts a comma-separated list of exact HTTP or HTTPS base URLs, including deployment prefixes. Set `OWN_SYSTEM_URLS` to the addresses of your team's systems to identify self-tests.

```powershell
$env:POD_SYSTEM_URLS = 'http://127.0.0.1:8000'
$env:OWN_SYSTEM_URLS = 'http://127.0.0.1:8000'
.\.venv\Scripts\python.exe -m uvicorn tester_service.api:app --host 0.0.0.0 --port 8001
```

Open `http://localhost:8000/docs` for the system and `http://localhost:8001/docs` for the tester. From another machine, replace `localhost` with the hosting machine's reachable hostname or IP address. A tester on a separate machine also needs that reachable system URL in its configuration and in the setup request.

| Service and method | Path relative to the service base | HTTP behavior |
| --- | --- | --- |
| System GET | `/health` | Returns the service status. |
| System POST | `/watermark-jobs` | Accepts multipart `file` and optional text `payload` of up to 64 characters. Returns 202 and a job URL in `Location`. |
| System GET | `/watermark-jobs/{jobId}` | Poll for `completed` or `failed`. |
| System GET | `/watermark-jobs/{jobId}/result` | Downloads the marked file in its original format. Returns 409 while pending. |
| System POST | `/detect` | Accepts multipart `file`. Returns detection, confidence, media kind and any recovered payload. |
| System POST / GET | `/test/setup`, `/test/report?session_id=…` | Prepares a supplied session ID and returns that session's code coverage. |
| Tester POST | `/test/setup` | Accepts JSON `target_url` and returns 201 with a new session ID after the target confirms readiness. |
| Tester POST | `/test/run` | Accepts JSON `session_id`, runs one suite and stores the report. Each session supports one run. |
| Tester GET | `/test/report?session_id=…` | Returns the stored report, including available results after an abort. Returns 409 while pending. |

### Exercise a target through the tester

Run these commands in a third terminal. For another team's service, add its base URL to the tester's `POD_SYSTEM_URLS` before starting the tester and use that URL for `$systemUrl` below. Keep `$testerUrl` pointed at your tester.

```powershell
$systemUrl = 'http://127.0.0.1:8000'
$testerUrl = 'http://127.0.0.1:8001'
$setup = Invoke-RestMethod -Method Post -Uri "$testerUrl/test/setup" -ContentType 'application/json' -Body (@{target_url = $systemUrl} | ConvertTo-Json)
$runBody = @{session_id = $setup.session_id} | ConvertTo-Json
$report = Invoke-RestMethod -Method Post -Uri "$testerUrl/test/run" -ContentType 'application/json' -Body $runBody
$report.results | Format-Table test_id, outcome, message
Invoke-RestMethod -Uri "$testerUrl/test/report?session_id=$($setup.session_id)" | ConvertTo-Json -Depth 8
```

A completed suite returns HTTP 200 even when individual cases fail. A tester abort returns 500 and its report is available at the same report URL. Each report has one result for each planned case. Coverage reports identify available measurements. The supplied contract leaves code instrumentation, the component inventory, the acceptance-criterion mapping and the team's milestone design mapping unspecified. Unavailable counts are null, with a reason. Self-tests also include model coverage.

### System contract and storage

The system accepts PNG, JPEG, WAV, MP3 and MP4, with a maximum input file size of 100,000,000 bytes. The watermark carries optional text in the media container. Stripping the watermark metadata can remove it. For a direct upload, use `curl.exe -F "file=@photo.png" -F "payload=my label" http://localhost:8000/watermark-jobs`. Follow the returned job URL and, once completed, download its `resultUrl`. Send the downloaded bytes with `curl.exe -F "file=@marked.png" http://localhost:8000/detect`.

The tester sends `X-Test-Session-Id` with project requests so the target can associate jobs with the prepared session. Standalone clients can omit it. Set `SYSTEM_STATE_DB` and `TESTER_STATE_DB` to writable SQLite file paths for durable jobs and reports. Retain those files when restarting either process.

| Location | Responsibility |
| --- | --- |
| `system_service/` | FastAPI system, durable job processing and media encoding/detection. |
| `system_service/openapi.yaml` | OpenAPI for the checked-in metadata/text API implementation. Its contract differs from the survey fields in the pod project specification; confirm the agreed interface before claiming interoperability. |
| `tester_service/` | FastAPI tester, target HTTP client, ordered cases and stored reports. |
| `tester.openapi.yaml` | Tester setup, run and report contract. |
| `application.py` | Combined server for a single-host deployment, with the browser and the two API prefixes. |
| `testing/` | HTTP integration tests, media and browser checks, and bundled fixtures. |

From this directory, run `.\.venv\Scripts\python.exe -m unittest discover -v` to check the FastAPI lifecycle, the two-service HTTP flow, and the earlier survey protocol regressions. Run `.\.venv\Scripts\python.exe tester.py` for the full browser and media regression suite.

### Run both APIs with the existing website

As an alternative launch mode, run `.\.venv\Scripts\python.exe main.py` on port 8000. The browser opens at `/`. The system API lives under `/system` and the tester API under `/tester`. Each has its own `/docs` and `/openapi.json`. In the PowerShell example above, use `http://127.0.0.1:8000/system` for the system and `http://127.0.0.1:8000/tester` for the tester. Include the prefixed system URL in the tester configuration if overriding the defaults.

For an ASGI host, launch `uvicorn application:app`. The included Elastic Beanstalk `Procfile` launches it on the configured port. Existing WSGI hosts can load `application:application`. Package the service directories, YAML files, requirements, templates, assets and test fixtures with the entry point. Exclude the local virtual environment and runtime databases.

## Frequency-hopping audio watermark (FH-v1)

From this directory, use the dedicated CLI to embed the marker in a new file, verify it before saving, or search an excerpt for the marker.

```powershell
.\.venv\Scripts\python.exe -m audio_fh encode input.wav marked.flac --verify
.\.venv\Scripts\python.exe -m audio_fh detect marked.flac
```

In Python, import `watermark_audio` and `detect_audio_watermark` from `audio_fh`. Both accept filesystem paths and return the same dictionaries printed as JSON by the CLI. A CLI exit code of 0 means successful encoding or a detected marker. Code 1 means degraded embedding, an inconclusive search, insufficient audio, or no match. Code 2 indicates an error or rejected input. Use the report's `status` for the specific outcome.

The encoder and detector accept 16- and 24-bit PCM WAV and FLAC in mono or stereo at 44.1 or 48 kHz. FLAC inputs require a declared sample count, which is checked against a full decode with the project's bundled FFmpeg. Use a fresh destination path.

**Minimum duration.** Both encoding and detection require at least **30.000 seconds** of validated audio. The check uses sample frames per channel, with no rounding. Exactly 1,323,000 frames at 44.1 kHz or 1,440,000 frames at 48 kHz qualify. One frame less returns `SOURCE_TOO_SHORT` from the encoder and `INSUFFICIENT_AUDIO` from the detector before the search begins. This rule also applies to excerpts of a marked file.

**Continuous coverage.** The encoder mixes a tone directly into the existing samples of each 100 ms hop, including digital silence. It adds no prefix, suffix or padding. The sample rate, channel count, bit depth and frame count stay the same. The first 600 seconds determine the cycle length. That cycle repeats to the original end, with a fade on the final partial hop. A crop of at least 30 seconds can be checked from any starting offset. Recovery depends on the surviving signal.

**Watermark level.** The added tone's peak for every complete hop is **−55 to −45 dBFS inclusive**. Measure this by subtracting the aligned original PCM from the marked PCM and taking the largest absolute difference in the hop, relative to full scale. The encoder targets 4% of local RMS after removing DC from the energy measurement and clamps that target to the allowed range. The tone fades over 5 ms at each end of a full hop. The frequency bank spans 3,000 to 7,200 Hz.

Silence uses the −55 dBFS floor and may sound like a faint whistle. To stay inside the limits after quantization, the encoder rounds the lower bound up and the upper bound down to representable PCM values. The allowed peaks are 59–184 steps for 16-bit PCM and 14,918–47,172 steps for 24-bit PCM. The encoder reports the measured extremes in `min_hop_peak_dbfs` and `max_hop_peak_dbfs`. If clipping protection prevents a complete hop from reaching the floor, the encoder returns `degraded` with `INSUFFICIENT_HEADROOM` and withholds the output.

Detection works from the audio alone. The JSON report shows the best individual alignment, erasures, coverage, and any combined evidence under `repeated_core_evidence`. These thresholds are experimental. A positive result identifies the public FH-v1 pattern.

Use `--verify` to require a positive detection before the output appears. Failed verification returns a degraded result with `output_published: false`. The project HTTP service uses its metadata watermark and the legacy browser uses its own marker. FH-v1 is available through the CLI and Python interfaces above.

Run the audio tests with `.\.venv\Scripts\python.exe -m unittest -v test_audio_fh`. Set `$env:ECE30861_LONG_AUDIO_TESTS='1'` to include the full-length duration and tail checks.

The tests cover both sides of the 30-second boundary to a single frame, silence, measured watermark levels, exact timing through a partial hop, and 30-second crops from the beginning, middle and end. Long mode adds files around 600 seconds, 20 minutes and one hour, with checks on excerpts entirely after minute ten.

### Recovering the sequence

The `fh-v1-trial-2` detector combines five 20 ms measurements per hop and uses synchronization tones to estimate the phase shift after cropping. The 6.4-second core contains 16 sync and 48 marker symbols. Each core is followed by 64 extension symbols. The detector requires at least 12 sync and 39 marker matches, with corroboration from a recognized extension or another aligned core. Two repetitions can supply complementary observations.

For a positive result, `cleaned_sequence` gives the observed sync and marker digits and the offsets used to recover them. A question mark indicates missing or conflicting evidence. The detector preserves observed errors. `extension.symbols` belongs to the frame at `extension.core_offset_seconds` because the extension can change between frames. The detector reads the audio without rewriting it.

**Audibility evaluation.** Compare levels within the −55 to −45 dBFS range in randomized, level-matched blind listening trials. Include silence, speech, music and background noise. Measure software detection, false alarms and inconclusive results separately on held-out recordings, crops and codec round trips.

## Legacy browser and CLI

This Flask application adds a basic, machine-detectable watermark to images,
audio, and video. Detection mode checks for the same watermark and directs the
user to a page showing whether it was found.

Each upload request accepts one file. Detection identifies this
service's fixed marker; it does not determine whether arbitrary content was
generated by AI.

## Setup and startup

The code requires Python 3.10 or newer. The development checks were run with
Python 3.13. Run these commands in PowerShell:

```powershell
Set-Location "C:\Users\PNF40\.vscode\ece-30861\Version_0.5"
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000) in a browser. Stop the server
with `Ctrl+C`. Calling the virtual environment's Python directly avoids needing
to activate it first.

`main.py` starts the combined Uvicorn server on port 8000 and serves the Flask browser app alongside both FastAPI services.

| Requirement | Purpose |
| --- | --- |
| Flask >= 3.1 | Web routes, uploads, HTML templates, redirects, and downloads. |
| Pillow >= 10.0 | Reading, marking, and saving images. |
| NumPy >= 1.24 | Binary marker processing and audio signal calculations. |
| imageio-ffmpeg >= 0.6.0 | Locating FFmpeg for audio/video decoding and encoding. |
| soundfile >= 0.13, < 1 | Reading and writing audio data used by the FH-v1 workflow. |
| reedsolo >= 1.7.0, < 2 | Historical survey codec. Reed–Solomon parity and correction for survey payloads. |

The standard Windows wheel for `imageio-ffmpeg` includes FFmpeg. If a different
installation does not supply the executable, `IMAGEIO_FFMPEG_EXE` can point to
an installed FFmpeg executable. Audio/video processing also needs a writable
temporary directory.

## Elastic Beanstalk upload limit

Both browser upload modes accept files up to **500 MiB (524,288,000 bytes)**. This also
accepts a 500 MB file measured as 500,000,000 bytes. The request-body limit is
**501 MiB (525,336,576 bytes)** to allow 1 MiB for multipart form data, so a file
exactly at the 500 MiB cap can be uploaded.

- `main.py` sets `MAX_FILE_SIZE` to `500 * 1024 * 1024` and Flask's
  `MAX_CONTENT_LENGTH` to `MAX_FILE_SIZE + 1024 * 1024`. Both upload routes reject
  files exceeding `MAX_FILE_SIZE` with HTTP 413 before media processing.
- `.platform/nginx/conf.d/client_max_body_size.conf` sets nginx's
  `client_max_body_size` to `501M` for Elastic Beanstalk's default nginx proxy
  on Amazon Linux 2 and Amazon Linux 2023.

Deploy a new application version to apply the change. Put `.platform` at the
**root of the deployment ZIP**, alongside `application.py`, `main.py`, and
`requirements.txt`; do not put a containing `Version_0.5` directory above them
in the archive. Ensure the dot-prefixed `.platform` directory is included.

To change the limit later, update the file cap and both request limits, keeping
the multipart allowance, then redeploy. This configuration
uses nginx; an environment configured with Apache needs its proxy setting
updated separately. See the [AWS proxy configuration guide](https://docs.aws.amazon.com/elasticbeanstalk/latest/dg/platforms-linux-extend.proxy.html).

Oversized requests return HTTP 413. Flask provides a readable error when the
request reaches it; requests rejected earlier by nginx use nginx's error page.
On an instance, `sudo nginx -t` validates the active configuration and
`sudo nginx -T` displays it so you can confirm `client_max_body_size 501M;`.

## Supported files

Extension checks are case insensitive. The contents must also be valid media
that Pillow or FFmpeg can decode. A supported extension alone does not make
damaged or non-media contents valid.

| Media | Accepted extensions |
| --- | --- |
| PNG image | `.png` |
| JPEG image | `.jpeg`, `.jpg` |
| Audio | `.m4a`, `.mp3`, `.wav` |
| MP4, AVI, or MOV video | `.mp4`, `.avi`, `.mov` |
| MPEG-2 video | `.mpg`, `.mpeg`, `.mpeg2`, `.mpeg-2`, `.m2v` |

Images and video must be at least 8 by 8 pixels to receive the visual marker.
Animated PNG inputs are treated as still images. Audio needs a 1.28-second
passage with enough sound to cover the marker.

## Using the website

To watermark a file:

1. Open the watermark page at `/system`.
2. Choose one supported file and select **Add watermark**.
3. On the output page, select **Download** to save the processed copy.

The download keeps the uploaded filename. Processing does not replace the
original file on the user's computer. An unsupported extension displays the
unsupported-file page. An empty, damaged, or otherwise unreadable file produces
an error instead of a download.

To check a file:

1. Select **Detect watermark** on the watermark page.
2. On `/detection`, choose one supported file and select **Detect watermark**.
3. The service checks the file and redirects to **Watermark found** or
   **No watermark found**.

Both result pages provide **Check another file** and **Back to watermark mode**
links. Missing, multiple, unsupported, or unreadable uploads remain on the
detection form with an error. An error is never reported as a negative match.
Detection leaves the current watermarked download unchanged.

## Files and responsibilities

| File | Responsibility |
| --- | --- |
| `application.py` | Serves the browser and both APIs through ASGI or WSGI. |
| `main.py` | Creates the Flask app, handles uploads, selects result pages, and serves the current download and local assets. |
| `watermark.py` | Embeds the marker, implements its underlying detection checks, and provides a watermarking command line interface. |
| `detection.py` | Provides the dedicated detection API and command line interface, using `watermark.has_watermark()`. |
| `tester.py` | Runs the local suite and writes optional JSON reports. |
| `testing/` | Local test definitions and bundled stock image and video fixtures. |
| `tester_runner.py` | Runs website-triggered checks in an isolated background process and stores temporary progress/results. |
| `requirements.txt` | Lists the third-party Python dependencies. |
| `templates/base.html` | Shared page layout, header, navigation, and local stylesheet link. |
| `templates/system.html` | Watermark upload form and switch to detection mode. |
| `templates/postWatermark.html` | Successful watermark output page with the download button. |
| `templates/unsupportedFile.html` | Error page for unsupported watermark uploads. |
| `templates/detectionMode.html` | Detection form, validation errors, and shared layout for detection results. |
| `templates/watermarkFound.html` | Positive detection result; extends `detectionMode.html`. |
| `templates/watermarkNotFound.html` | Negative detection result; extends `detectionMode.html`. |
| `templates/testerMode.html` | Automatic tester controls, progress, summary, and report links. |
| `assets/style.css` | Shared typography, panels, buttons, responsive layout, and background styling. |
| `assets/` | Local assets served by Flask at `/assets/`, including the supplied background image. |

All pages use the shared layout and stylesheet. The full-page background is
`Black and Blue Background with Wavy Lines - Pawel Czerwinski.png`, served from
the local `assets` folder. Panels keep forms and results readable over the image.
Page styling does not require the external W3.CSS stylesheet.

## Web routes

Upload forms use `multipart/form-data` with the file field named `user-file`.

| Method | Route | Behavior |
| --- | --- | --- |
| GET, POST | `/` | Redirects to `/system`. |
| GET | `/system` | Displays the watermark form. |
| POST | `/insert_submit` | Marks one upload and displays `postWatermark.html`. |
| GET | `/download` | Downloads the shared fallback result; progress-enabled uploads use their per-upload download route. |
| GET | `/watermark-progress/<job_id>` | Returns progress for the identified upload. |
| GET | `/watermark-progress/<job_id>/download` | Downloads that upload's result. |
| GET | `/detection` | Displays the detection form. |
| POST | `/detection` | Calls `detect_watermark_bytes()` and redirects with HTTP 303 to the matching result URL. |
| GET | `/detection/found` | Displays `watermarkFound.html`. |
| GET | `/detection/not-found` | Displays `watermarkNotFound.html`. |
| GET | `/tester` | Displays automatic tester controls or the run selected by `?run=ID`. |
| POST | `/tester/run` | Starts full or quick checks and redirects to the run's status page. |
| POST | `/tester/run-all` | Runs the combined suite and returns its terminal JSON in the same response. |
| GET | `/tester/report/<run_id>` | Downloads the run's current JSON summary. |

Invalid uploads return HTTP 400. Requesting `/download` before a successful
watermark upload also returns HTTP 400. Unsupported watermark uploads render
`unsupportedFile.html`; unsupported detection uploads show an error within
`detectionMode.html`.

Requests above the configured upload-request limit return HTTP 413.

The two result URLs display fixed outcome pages. They do not run detection
again or store a detection history. The service chooses the appropriate URL
after processing the upload.

## Python interfaces

Import these functions while running from the project directory, or make the
project directory available on Python's module search path.

| Function | Return value | Behavior |
| --- | --- | --- |
| `watermark.watermark_bytes(data, filename)` | `bytes` | Returns a marked copy. The filename supplies the output format. |
| `watermark.watermark_file(input_path, output_path)` | `Path` | Saves a marked copy without replacing the input or an existing output. |
| `watermark.has_watermark(data, filename)` | `bool` | Performs the shared image, audio, or video marker check. |
| `detection.detect_watermark_bytes(data, filename)` | `bool` | Checks uploaded bytes without changing them. |
| `detection.detect_watermark_file(file_path)` | `bool` | Reads and checks a local file without changing it. |

For all detection functions, `True` means the service's marker was found and
`False` means no matching marker was found. Invalid or unsupported media raises
`WatermarkError`, a subclass of `ValueError`. File-based functions can also raise
`OSError`, including `FileNotFoundError` and `FileExistsError` where applicable.

For `watermark_file()`, input and output extensions must match, with `.jpg` and
`.jpeg` allowed interchangeably. Choose a new output filename for each run.

Example using local files:

```python
from detection import detect_watermark_file
from watermark import WatermarkError, watermark_file

# Supply an existing supported image as input.png.
try:
    output = watermark_file("input.png", "watermarked.png")
    found = detect_watermark_file(output)
    print("Watermark found" if found else "No watermark found")
except (WatermarkError, OSError) as error:
    print(f"Unable to process file: {error}")
```

Example using bytes:

```python
from pathlib import Path
from detection import detect_watermark_bytes
from watermark import watermark_bytes

original = Path("input.png").read_bytes()
marked = watermark_bytes(original, "input.png")
found = detect_watermark_bytes(marked, "input.png")  # True for this marked copy.
```

## Command line use

Run from the project directory, substituting your own input and output names:

```powershell
.\.venv\Scripts\python.exe watermark.py input.png watermarked.png
.\.venv\Scripts\python.exe detection.py watermarked.png
```

The same commands work with the other supported extensions. The watermarking
command prints the output path. Detection prints either `Watermark found` or
`No watermark found`.

| Command | Exit status |
| --- | --- |
| `watermark.py` | `0` on success; `1` for processing/file errors; `2` for invalid command arguments. |
| `detection.py` | `0` for both valid detection outcomes; `2` for processing/file errors or invalid command arguments. |

Use the Python detection functions when a program needs the Boolean result.
The detection command's exit status does not distinguish found from not found.

## How the marker works

The browser/CLI and HTTP API use separate marker formats. Their fixed
signatures are not unique per upload and are not authenticated provenance.

**Images.** Still-image marking uses a fixed 64-bit signature embedded by
quantizing Haar vertical-detail coefficients in selected 2-by-2 blocks of the
blue channel. It preserves dimensions and alpha and verifies the encoded
result. Detection uses a 95% bit-agreement threshold; the score is not a
calibrated probability. Lossless PNG is recommended because JPEG re-encoding
can damage the coefficients. This Version 0.5 path does not include Version
0.4's layered Fibonacci-plus-Haar image path; the intended design difference
or integration omission remains for team confirmation.

**Audio.** FFmpeg decodes the input to 48 kHz PCM. MP3 uses floating-point
PCM to preserve decoded peaks. The encoder chooses
the loudest 1.28-second window with at least 60 of its 64 blocks at or above
0.025 RMS (about −32 dBFS) and skips quieter blocks. It selects the carrier
pair requiring the least correction from 22.0/22.8, 21.1/21.95, and 21.7/22.2 kHz.
The target is 6% of each active 20 ms block's RMS for WAV and M4A and 12% for
MP3. Carrier boost and suppression together are capped at twice the target
and 2.5% of full scale. When a source is close to clipping, the encoder
scales the whole marker symbol to fit the available headroom.

Detection searches the recording on the 20 ms grid for at least 56 matching
symbols and still recognizes the earlier low-frequency marks. WAV uses
16-bit PCM. AAC/M4A and high-quality VBR MP3 use a 23.5 kHz encoder cutoff.
If the first MP3 encode fails verification, it retries at 21.3/21.9 kHz.
A final MP3 attempt uses 22.0/22.8 kHz with a 4.5% ultrasonic peak cap. The
encoder limits the marker to the source's available peak range in every
attempt and passes the original audio through at unity gain. The encoder
verifies the ultrasonic mark before saving the output and reports an error
if no passage qualifies or verification fails. Subsequent
lossy encoding, low-pass filtering, or downsampling can remove the mark.
For an archival copy or if the MP3 or M4A export fails verification, try a
48 kHz PCM WAV copy of the original.

**Video.** Each processed frame receives a Haar-detail mark; the first full-size
frame also receives a Fibonacci pixel-pair mark. Detection examines the first
frame. When present and long enough, the first audio track is marked with the
ultrasonic audio method; later audio tracks are not retained as separate
tracks. Video is re-encoded, odd dimensions are padded to even dimensions, and
small frames may be padded to marking capacity. Re-encoding can change quality,
size, timing, metadata, and audio/video stream details.

| Output | Video encoding | Audio encoding |
| --- | --- | --- |
| MP4, MOV | H.264 | AAC |
| AVI | MPEG-4 | PCM for marked audio, MP3 otherwise |
| MPEG-2 program stream | MPEG-2 at 25 fps | LPCM for marked audio, MP2 otherwise |
| `.m2v` | MPEG-2 at 25 fps | None; video-only output |

Re-encoding can change media quality, size, timing, and metadata. Keeping the
file extension does not preserve the original codec settings.

## Current limitations

- The marker can be removed or copied. A match identifies the pattern and is
  not cryptographic proof of authorship, ownership, or AI generation. A negative
  result does not establish that a file was created by a human.
- Cropping, resizing, trimming, compression, and other edits can prevent
  detection. The checks expect the marker at its original location or start time.
- Progress-enabled uploads have per-upload temporary result storage for up to
  one hour; cleanup happens on a subsequent upload and does not guarantee
  secure erasure. Identifier-based access is not user authentication.
- Standard form fallback downloads still use shared process-wide globals and
  have no per-user isolation. The API job store is separate from both browser
  workflows.
- The standalone FH-v1 audio implementation requires at least 30 seconds.
  Its full-length stress tests are skipped unless
  `ECE30861_LONG_AUDIO_TESTS=1` is set.
- The cross-team `/tester/run-all` route starts a combined suite with one
  active run per instance and a 600-second worker limit. No authentication
  guarantee or production resource-exhaustion assessment is established.

## Automatic tester

Select **Automatic tester** on either mode's page, choose **Full** or **Quick**,
then select **Run automatic tester**. The page refreshes every two seconds while
the checks run. It then displays pass/fail status, counts, elapsed time, and
expandable test output. A completed run's JSON summary can be downloaded.
Navigation back to watermark and detection modes remains available.

Website checks run in a separate subprocess, so their temporary Flask settings
and sample downloads do not change the live app's current download. Only one run
is active per server instance, with a 180-second deadline. Status and reports
use temporary files shared by workers on that instance; they are not durable
or shared across multiple Elastic Beanstalk instances. In a multi-instance
environment, another request may reach an instance that cannot find the run.
Include the `testing/` directory with its fixtures in the deployment ZIP so the
website tester can run the suite.

Run the local automatic tester from the project directory:

```powershell
.\.venv\Scripts\python.exe tester.py
```

The default run uses synthetic samples and the [bundled stock media](testing/fixtures/README.md).
It checks all 14 accepted extensions, watermark/detection round trips, short
audio, video frames and optional first-track audio, variable frame timing, and
delayed audio. Web tests cover per-upload progress, result storage/expiry,
legacy fallback behavior, invalid input, and tester status/report handling.
The suite also checks the 500 MiB file / 501 MiB request settings against nginx
and uses a smaller cap to exercise exact size boundaries.

For a faster image/web/configuration/command-line check, or a JSON report:

```powershell
.\.venv\Scripts\python.exe tester.py --quick
.\.venv\Scripts\python.exe tester.py --report test-report.json
.\.venv\Scripts\python.exe tester.py --all --report all-results.json
.\.venv\Scripts\python.exe -m testing.run_http_suite
.\.venv\Scripts\python.exe -m testing.run_http_suite --strict
```

`--all` runs the full regression, unit, integration and contract set. The HTTP
suite's default mode fails the command for required-case failures but may
report a failing `watermark-persistence` diagnostic with exit 0. `--strict`
requires diagnostics to pass too and therefore returns nonzero for that
diagnostic failure. The diagnostic remains visible in both reports and is not
counted as a required-case pass. The long FH-v1 test runs only when
`ECE30861_LONG_AUDIO_TESTS=1` is set in the test process environment.

The tester prints a pass/fail summary. Exit codes are `0` for success, `1` for
failed checks, and `2` for setup, command arguments, or report-writing errors.
`--report` replaces the named file if it exists; its parent directory must
already exist. The report contains mode, outcome, test counts, elapsed time,
and failure details. Counts refer to test groups; formats are also checked in
subcases within those groups.

No running web server or internet access is needed. The tester reads the stock
fixtures and uses temporary storage for generated media and the SQLite databases
used by the deployment smoke test. It restores Flask settings and download state
after the web checks. The full run requires FFmpeg. `--quick` runs the image,
web, progress, tester, configuration, and command-line checks.

## Troubleshooting and checking the workflow

| Symptom | Check |
| --- | --- |
| Missing Python module | Install `requirements.txt` with the same Python interpreter used to run the app. |
| FFmpeg unavailable | Check the `imageio-ffmpeg` installation or set `IMAGEIO_FFMPEG_EXE` to the correct executable. |
| Valid extension but processing fails | Confirm the file can actually be decoded, the image/video is large enough, and the temporary directory is writable. Detection processing details are logged by the Flask app. |
| No downloadable file | Finish a successful watermark upload. A failed subsequent watermark upload clears the previous result. |
| Background image missing | Include the original PNG in `assets/` when deploying. Confirm its filename is unchanged and its `/assets/` URL loads. |
| Styling missing | Include `templates/base.html` and `assets/style.css` in the deployment. Confirm `/assets/style.css` loads and refresh the browser cache. |

For a quick manual check, watermark a supported file, download the result, and
check it in detection mode. The copy should lead to **Watermark found**. Check an
original without the service's marker to confirm **No watermark found**. Try an
unsupported file and an unreadable file to confirm that each produces an error
instead of a detection result. Both result pages should allow returning to
either mode.
