param([string]$Password=$env:ENCORE_DEMO_PASSWORD)
$ErrorActionPreference='Stop'
if(!$Password){throw '需设置ENCORE_DEMO_PASSWORD'}
$base='http://127.0.0.1:8081/api';$headers=@{}
function CallApi($path,$method='GET',$body=$null){
 $args=@{Uri="$base$path";Method=$method;Headers=$script:headers}
 if($null-ne$body){$args.ContentType='application/json';$args.Body=($body|ConvertTo-Json -Depth 8)}
 return (Invoke-RestMethod @args).data
}
$login=CallApi '/auth/login' 'POST' @{username='courseadmin';password=$Password}
$script:headers=@{Authorization="Bearer $($login.accessToken)"}
$films=Get-Content (Join-Path $PSScriptRoot '真实影片资料.json') -Raw|ConvertFrom-Json
$all=@((CallApi '/admin/movies?pageSize=100').items)
foreach($f in $films){
 $m=$all|Where-Object title -eq $f.title|Select-Object -First 1
 if(!$m){$m=CallApi '/admin/movies' 'POST' @{title=$f.title;description=$f.description;durationMinutes=$f.durationMinutes;releaseDate=$f.releaseDate;publishAt=[DateTimeOffset]::UtcNow.AddDays(2).ToString('o')}}
 $d=CallApi "/admin/movies/$($m.id)"
 if($d.status-ne'ONLINE'){CallApi "/admin/movies/$($m.id)/publish" 'POST' @{version=$d.version}|Out-Null}
}
$halls=@((CallApi '/admin/halls?pageSize=100').items)
foreach($n in 1..2){
 if(!($halls|Where-Object hallNo -eq "REAL$n")){
  $seats=@();foreach($r in 1..4){foreach($s in 1..8){$seats+=@{rowNumber=$r;seatNumber=$s}}}
  CallApi '/admin/halls' 'POST' @{hallNo="REAL$n";hallName="精品影厅$n";seats=$seats}|Out-Null
 }
}
$halls=@((CallApi '/admin/halls?pageSize=100').items|Where-Object hallNo -like 'REAL*'|Sort-Object hallNo)
$existing=@((CallApi '/admin/screenings?pageSize=100').items)
$day=[DateTimeOffset]::UtcNow.ToOffset([TimeSpan]::FromHours(8)).Date.AddDays(1)
$all=@((CallApi '/admin/movies?pageSize=100').items);$manifest=@()
for($i=0;$i-lt$films.Count;$i++){
 $m=$all|Where-Object title -eq $films[$i].title|Select-Object -First 1;$h=$halls[$i%2]
 $slot=[DateTimeOffset]::new($day.AddHours(10+[math]::Floor($i/2)*4),[TimeSpan]::FromHours(8))
 $s=$existing|Where-Object {$_.movieId-eq$m.id-and([DateTimeOffset]$_.startTime)-eq$slot}|Select-Object -First 1
 if(!$s){$s=CallApi '/admin/screenings' 'POST' @{movieId=[string]$m.id;hallId=[string]$h.hallId;startTime=$slot.ToString('o');price='39.90';saleMode='IMMEDIATE'}}
 $manifest+=[pscustomobject]@{title=$m.title;movieId=$m.id;screeningId=$s.id;startTime=$slot.ToString('o');hall=$h.hallName}
}
foreach($m in $all){if($m.title-notin$films.title-and$m.status-eq'ONLINE'){$d=CallApi "/admin/movies/$($m.id)";CallApi "/admin/movies/$($m.id)/offline" 'POST' @{version=$d.version}|Out-Null}}
$manifest|ConvertTo-Json -Depth 5|Set-Content (Join-Path $PSScriptRoot '真实影片与场次.json') -Encoding utf8
Write-Output '已发布8部真实影片并准备场次；旧影片下架，历史交易保留。'
