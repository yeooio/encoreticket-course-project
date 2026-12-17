param(
    [string]$Password=$env:ENCORE_DEMO_PASSWORD,
    [string]$Username='courseadmin',
    [string]$ApiBase='http://127.0.0.1:8081/api'
)
$ErrorActionPreference='Stop'
if (!$Password) { throw '请通过ENCORE_DEMO_PASSWORD提供本机演示管理员密码。' }
$headers=@{}
function RequestApi($path,$method='GET',$body=$null) {
    $args=@{Uri="$ApiBase$path";Method=$method;Headers=$script:headers}
    if ($null -ne $body) {$args.ContentType='application/json';$args.Body=$body|ConvertTo-Json -Depth 8}
    (Invoke-RestMethod @args).data
}
$auth=RequestApi '/auth/login' 'POST' @{username=$Username;password=$Password}
$script:headers=@{Authorization="Bearer $($auth.accessToken)"}
try {
    $films=@(Get-Content (Join-Path $PSScriptRoot '真实影片资料.json') -Raw | ConvertFrom-Json)
    $movies=@((RequestApi '/admin/movies?pageSize=100').items)
    $halls=@((RequestApi '/admin/halls?pageSize=100').items)
    $existingPage=RequestApi '/admin/screenings?pageSize=100'
    $existing=@($existingPage.items)
    if ($existingPage.total -gt $existing.Count) {throw '场次数超过当前读取范围，请先扩展分页读取，避免重复创建。'}
    $manifest=@()
    # 25日晚间4场；26日为全部8部影片保留演示场次，均为北京时间。
    $plan=@()
    foreach($i in 0..3){$plan+=@{index=$i;day='2026-12-25';hour=18+[math]::Floor($i/2)*4}}
    foreach($i in 0..7){$plan+=@{index=$i;day='2026-12-26';hour=10+[math]::Floor($i/2)*4}}
    foreach($slot in $plan){
        $film=$films[$slot.index]
        $m=$movies|Where-Object title -eq $film.title|Select-Object -First 1
        $h=$halls|Where-Object hallNo -eq ('REAL'+(1+$slot.index%2))|Select-Object -First 1
        if (!$m -or !$h -or $m.status -ne 'ONLINE') {throw "缺少已上架影片或指定精品影厅：$($film.title)"}
        $start=[DateTimeOffset]::Parse(('{0}T{1:00}:00:00+08:00' -f $slot.day,[int]$slot.hour))
        if ($start -le [DateTimeOffset]::UtcNow.AddMinutes(15)) {throw '计划场次已到售票截止，不能继续使用本次答辩计划。'}
        $s=$existing|Where-Object {$_.movieId -eq $m.id -and $_.hallId -eq $h.hallId -and ([DateTimeOffset]$_.startTime) -eq $start}|Select-Object -First 1
        if (!$s){$s=RequestApi '/admin/screenings' 'POST' @{movieId=[string]$m.id;hallId=[string]$h.hallId;startTime=$start.ToString('o');price='39.90';saleMode='IMMEDIATE'}}
        $detail=RequestApi "/admin/screenings/$($s.id)"
        $seatMap=RequestApi "/screenings/$($s.id)/seats"
        if ($detail.status -ne 'ON_SALE' -or !$seatMap.canPurchase) {throw "场次不可购买：$($s.id)"}
        $available=@($seatMap.seats|Where-Object status -eq 'AVAILABLE').Count
        $manifest+=[pscustomobject]@{title=$m.title;movieId=$m.id;screeningId=$s.id;hall=$h.hallName;startTime=$detail.startTime;price=$detail.price;status=$detail.status;canPurchase=$seatMap.canPurchase;availableSeats=$available}
    }
    $manifest|ConvertTo-Json -Depth 5|Set-Content (Join-Path $PSScriptRoot '答辩场次清单.json') -Encoding utf8
    Write-Output "答辩场次已核验：$($manifest.Count)场。旧场次与交易保留。"
} finally {
    RequestApi '/auth/logout' 'POST' | Out-Null
}
