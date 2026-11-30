#requires -Version 5.1
<#
  QSCV(B2910BL)HFCV(E7-12) — лаунчер рабочего места (Windows).

  ПРИ ПЕРВОМ ЗАПУСКЕ устанавливает всё самостоятельно:
    1) портативный Node.js LTS — в %LOCALAPPDATA%\QSCV-Workbench
       (права администратора не нужны; системный Node.js не трогает);
    2) npm-зависимости приложения;
    3) базу данных SQLite (Prisma);
    4) production-сборку (.next\standalone);
    5) запускает локальный сервер и открывает браузер.

  Запуск (START.bat в корне приложения):
    START.bat              — рабочий режим (production)
    START.bat dev         — режим разработки (next dev)
    START.bat -Rebuild    — принудительная пересборка
    START.bat -Port 3001  — указать порт

  Остановка: закрыть окно или Ctrl+C.
#>
param(
  [Parameter(Position = 0)]
  [string]$Mode = 'prod',
  [switch]$Rebuild,
  [int]$Port = 0
)

$ErrorActionPreference = 'Stop'

# ---------- консоль / TLS ----------
try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch { }
try {
  [Net.ServicePointManager]::SecurityProtocol = `
    [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
} catch { }

# ---------- режим ----------
$IsDev = @('dev', '-dev', 'd', 'development') -contains $Mode.ToLower()

# ---------- пути ----------
$LauncherDir = $PSScriptRoot                    # <корень>\launcher
$AppDir       = Split-Path -Parent $LauncherDir # корень приложения
$StateDir     = Join-Path $env:LOCALAPPDATA 'QSCV-Workbench'
$RuntimeDir   = Join-Path $StateDir 'node-runtime'
$LogDir       = Join-Path $StateDir 'logs'

if (-not (Test-Path -LiteralPath (Join-Path $AppDir 'package.json'))) {
  throw "package.json не найден в $AppDir — лаунчер должен лежать в папке приложения (launcher\launcher.ps1 рядом с START.bat)."
}
New-Item -ItemType Directory -Path $LogDir -Force | Out-Null

try {
  $Host.UI.RawUI.WindowTitle = 'QSCV(B2910BL)HFCV(E7-12) — рабочее место'
} catch { }

# ---------- журнал запуска ----------
try {
  Start-Transcript -Path (Join-Path $LogDir ('launcher-' + (Get-Date -Format 'yyyy-MM-dd_HH-mm-ss') + '.log')) | Out-Null
} catch { }

# ---------- вывод ----------
function Show-Step([string]$t) { Write-Host ''; Write-Host $t -ForegroundColor Cyan }
function Show-Ok([string]$t)   { Write-Host ("  [ok] " + $t) -ForegroundColor Green }
function Show-Msg([string]$t)  { Write-Host ("       " + $t) }
function Show-Info([string]$t) { Write-Host ("   [i]  " + $t) -ForegroundColor DarkGray }
function Show-Warn([string]$t) { Write-Host ("   [!]  " + $t) -ForegroundColor Yellow }

# ---------- вспомогательные ----------
function Get-NodeVersion([string]$exe) {
  try {
    $out = & $exe -v 2>$null | Select-Object -First 1
    if ($LASTEXITCODE -eq 0 -and "$out" -match '^v(\d+)\.(\d+)\.(\d+)') {
      return [version]($Matches[1] + '.' + $Matches[2] + '.' + $Matches[3])
    }
  } catch { }
  return $null
}

function Test-PortOpen([int]$p) {
  $client = New-Object System.Net.Sockets.TcpClient
  try {
    $iar = $client.BeginConnect('127.0.0.1', $p, $null, $null)
    $done = $iar.AsyncWaitHandle.WaitOne(400)
    if ($done -and $client.Connected) { return $true }
    return $false
  } catch { return $false } finally { $client.Close() }
}

function Test-HttpOk([int]$p) {
  try {
    $r = Invoke-WebRequest -Uri "http://127.0.0.1:$p/" -UseBasicParsing -TimeoutSec 3
    return ($r.StatusCode -eq 200)
  } catch { return $false }
}

function Install-NodeRuntime {
  # текущая LTS; при недоступности списка — известный fallback
  $ver = $null
  try {
    $idx = Invoke-RestMethod -Uri 'https://nodejs.org/dist/index.json' -UseBasicParsing -TimeoutSec 25
    $lts = @($idx | Where-Object { $_.lts }) | Select-Object -First 1
    if ($lts) { $ver = [string]$lts.version }
  } catch { }
  if (-not $ver) { $ver = 'v22.14.0'; Show-Warn "не удалось определить актуальную LTS — используется $ver" }

  $arch = 'win-x64'
  if ($env:PROCESSOR_ARCHITECTURE -eq 'x86') { $arch = 'win-x86' }

  $url = "https://nodejs.org/dist/$ver/node-$ver-$arch.zip"
  $zip = Join-Path $env:TEMP "qscv-node-$ver-$arch.zip"

  Show-Msg "скачиваем Node.js $ver ($arch), ~30 МБ..."
  $curl = Get-Command curl.exe -ErrorAction SilentlyContinue
  if ($curl) {
    & $curl.Source -L --fail --show-error --progress-bar --output $zip $url
    if ($LASTEXITCODE -ne 0) { throw "не удалось скачать $url (curl, код $LASTEXITCODE)" }
  } else {
    Invoke-WebRequest -Uri $url -OutFile $zip -UseBasicParsing
  }

  Show-Msg 'распаковываем...'
  $tmp = Join-Path $env:TEMP ('qscv-node-extract-' + [Guid]::NewGuid().ToString('N'))
  Expand-Archive -Path $zip -DestinationPath $tmp -Force
  $inner = Get-ChildItem -Path $tmp -Directory | Select-Object -First 1
  if (-not $inner) { throw 'скачанный архив пуст или повреждён' }

  if (Test-Path -LiteralPath $RuntimeDir) {
    Remove-Item -LiteralPath $RuntimeDir -Recurse -Force
  }
  New-Item -ItemType Directory -Path $RuntimeDir -Force | Out-Null
  Get-ChildItem -LiteralPath $inner.FullName | ForEach-Object {
    Move-Item -LiteralPath $_.FullName -Destination $RuntimeDir
  }
  Remove-Item -LiteralPath $tmp -Recurse -Force -ErrorAction SilentlyContinue
  Remove-Item -LiteralPath $zip -Force -ErrorAction SilentlyContinue

  $v = Get-NodeVersion (Join-Path $RuntimeDir 'node.exe')
  if (-not $v) { throw 'Node.js установлен, но не запускается — скачайте архив вручную с https://nodejs.org' }
}

$script:DidPush = $false
try {
  Push-Location $AppDir
  $script:DidPush = $true

  Write-Host ''
  Write-Host '==================================================' -ForegroundColor DarkCyan
  Write-Host '  QSCV(B2910BL)HFCV(Е7-12) — рабочее место' -ForegroundColor White
  Write-Host '  Квазистатические C-V + высокочастотные C-V (Е7-12)' -ForegroundColor DarkGray
  Write-Host '==================================================' -ForegroundColor DarkCyan
  if ($IsDev) { Show-Info 'режим: разработка (next dev)' } else { Show-Info 'режим: рабочий (production)' }

  # ==============================================================
  #  [1] Среда выполнения Node.js
  # ==============================================================
  Show-Step '[1/6] Среда выполнения Node.js'

  $MinNode = [version]'20.9.0'
  $nodeExe   = $null
  $nodeLabel = ''

  $sysNode = Get-Command node.exe -ErrorAction SilentlyContinue
  if ($sysNode) {
    $v = Get-NodeVersion $sysNode.Source
    if ($v -and $v -ge $MinNode) {
      $nodeExe = $sysNode.Source
      $nodeLabel = "системный Node.js v$($v)"
    } elseif ($v) {
      Show-Warn "найден системный Node.js v$($v) — слишком старый (нужен 20.9+), будет установлена портативная копия"
    }
  }

  $localNode = Join-Path $RuntimeDir 'node.exe'
  if (-not $nodeExe -and (Test-Path -LiteralPath $localNode)) {
    $v = Get-NodeVersion $localNode
    if ($v -and $v -ge $MinNode) {
      $nodeExe = $localNode
      $nodeLabel = "портативный Node.js v$($v)"
    } elseif ($v) {
      Show-Warn "локальный портативный Node.js v$($v) устарел — переустанавливаем"
    }
  }

  if (-not $nodeExe) {
    Show-Msg 'Node.js не найден — устанавливаем портативную копию (без прав администратора):'
    Install-NodeRuntime
    $nodeExe = $localNode
    $v = Get-NodeVersion $nodeExe
    $nodeLabel = "портативный Node.js v$($v) (только что установлен)"
  }

  # каталог Node.js (и npm/npx) — в PATH текущего процесса
  $nodeDir = Split-Path -Parent $nodeExe
  if ($env:PATH.Split(';') -notcontains $nodeDir) { $env:PATH = "$nodeDir;$env:PATH" }
  Show-Ok $nodeLabel

  # ==============================================================
  #  [2] Окружение и база данных (.env)
  # ==============================================================
  Show-Step '[2/6] Окружение и база данных'

  $dbFile = Join-Path $AppDir 'db\custom.db'
  New-Item -ItemType Directory -Path (Split-Path -Parent $dbFile) -Force | Out-Null
  $dbUrl = 'file:' + ($dbFile -replace '\\', '/')
  $env:DATABASE_URL = $dbUrl

  # .env: заменяем строку DATABASE_URL, остальное сохраняем
  $envPath = Join-Path $AppDir '.env'
  $keep = @()
  if (Test-Path -LiteralPath $envPath) {
    $keep = @(Get-Content -LiteralPath $envPath -Encoding UTF8 |
      Where-Object { $_ -notmatch '^\s*DATABASE_URL\s*=' -and $_.Trim() -ne '' })
  }
  [System.IO.File]::WriteAllLines($envPath, ($keep + "DATABASE_URL=$dbUrl"),
    (New-Object System.Text.UTF8Encoding($false)))

  Show-Ok ("база данных: " + $dbFile)
  if (-not (Test-Path -LiteralPath $dbFile)) { Show-Info 'файл БД будет создан на шаге схемы (Prisma)' }

  # ==============================================================
  #  [3] Зависимости (npm)
  # ==============================================================
  Show-Step '[3/6] Зависимости (npm)'

  $needInstall = -not (Test-Path 'node_modules\.bin\next.cmd')
  if (-not $needInstall) {
    $pkg = Get-Item 'package.json'
    $stamp = Get-Item 'node_modules\.package-lock.json' -ErrorAction SilentlyContinue
    if ($stamp -and $stamp.LastWriteTime -lt $pkg.LastWriteTime) { $needInstall = $true }
  }
  if ($needInstall) {
    Show-Msg 'устанавливаем зависимости (первый раз — 2–6 минут)...'
    & npm.cmd install --no-audit --no-fund
    if ($LASTEXITCODE -ne 0) {
      throw 'npm install не удался. Проверьте интернет/антивирус; при повторении ошибки удалите папку node_modules и запустите снова.'
    }
  } else {
    Show-Ok 'уже установлены'
  }

  # ==============================================================
  #  [4] Схема базы данных (Prisma)
  # ==============================================================
  Show-Step '[4/6] Схема базы данных (Prisma)'

  & npx.cmd prisma generate
  if ($LASTEXITCODE -ne 0) { throw 'prisma generate не удался (см. сообщения выше)' }

  & npx.cmd prisma db push --skip-generate
  if ($LASTEXITCODE -ne 0) {
    Show-Warn 'схему нельзя применить к существующей базе без её изменения.'
    $answer = Read-Host '       Сбросить базу (данные измерений будут потеряны)? [y/N]'
    if ($answer -match '^[yYДд]') {
      & npx.cmd prisma db push --skip-generate --accept-data-loss
      if ($LASTEXITCODE -ne 0) { throw 'не удалось применить схему базы данных' }
    } else {
      throw 'схема базы данных не применена'
    }
  }
  Show-Ok 'схема применена'

  # ==============================================================
  #  [5] Сборка приложения (production)
  # ==============================================================
  if ($IsDev) {
    Show-Step '[5/6] Сборка приложения — пропущена (режим разработки)'
  } else {
    Show-Step '[5/6] Сборка приложения'

    $buildId     = Join-Path $AppDir '.next\BUILD_ID'
    $marker      = Join-Path $AppDir '.next\.launcher-platform'
    $platformTag = "windows-$env:PROCESSOR_ARCHITECTURE"

    $needBuild = $false
    $reason = ''
    if ($Rebuild) {
      $needBuild = $true; $reason = 'флаг -Rebuild'
    } elseif (-not (Test-Path -LiteralPath $buildId)) {
      $needBuild = $true; $reason = 'сборка отсутствует'
    } else {
      $markerOk = $false
      if (Test-Path -LiteralPath $marker) {
        $markerOk = ((Get-Content -LiteralPath $marker -Raw).Trim() -eq $platformTag)
      }
      if (-not $markerOk) {
        $needBuild = $true; $reason = 'сборка выполнена на другой платформе'
      } elseif ((Get-Item -LiteralPath $buildId).LastWriteTime -lt (Get-Item -LiteralPath 'package.json').LastWriteTime) {
        $needBuild = $true; $reason = 'package.json изменился'
      }
    }

    if ($needBuild) {
      Show-Msg "собираем ($reason), 1–3 минуты..."
      $env:NEXT_TELEMETRY_DISABLED = '1'
      & npx.cmd next build
      if ($LASTEXITCODE -ne 0) { throw 'сборка приложения не удалась (см. сообщения выше)' }
      [System.IO.File]::WriteAllText($marker, $platformTag)
    } else {
      Show-Ok 'сборка актуальна (для пересборки: START.bat -Rebuild)'
    }

    # standalone: статика, public и download — внутрь .next\standalone
    $standalone = Join-Path $AppDir '.next\standalone'
    if (-not (Test-Path -LiteralPath (Join-Path $standalone 'server.js'))) {
      throw '.next\standalone\server.js не найден — запустите START.bat -Rebuild'
    }
    foreach ($rel in @('.next\static', 'public', 'download')) {
      $src = Join-Path $AppDir $rel
      if (-not (Test-Path -LiteralPath $src)) { continue }
      $dst = Join-Path $standalone $rel
      $dstParent = Split-Path -Parent $dst
      if (-not (Test-Path -LiteralPath $dstParent)) {
        New-Item -ItemType Directory -Path $dstParent -Force | Out-Null
      }
      if (Test-Path -LiteralPath $dst) { Remove-Item -LiteralPath $dst -Recurse -Force }
      Copy-Item -LiteralPath $src -Destination $dst -Recurse -Force
    }
    # скрипт для /api/download/script: берём из download\ либо из родительской
    # папки (раскладка репозитория — qscvHF_b2910bl712.py лежит рядом с webapp\)
    # и закладываем в standalone, чтобы маршрут нашёл его при cwd = .next\standalone
    $scriptDst = Join-Path $standalone 'download\qscvHF_b2910bl712.py'
    if (-not (Test-Path -LiteralPath $scriptDst)) {
      $candidates = @(
        (Join-Path $AppDir 'download\qscvHF_b2910bl712.py'),
        (Join-Path (Split-Path -Parent $AppDir) 'qscvHF_b2910bl712.py')
      )
      foreach ($c in $candidates) {
        if (Test-Path -LiteralPath $c) {
          New-Item -ItemType Directory -Path (Split-Path -Parent $scriptDst) -Force | Out-Null
          Copy-Item -LiteralPath $c -Destination $scriptDst -Force
          break
        }
      }
    }

    Show-Ok 'сборка готова'
  }

  # ==============================================================
  #  [6] Запуск
  # ==============================================================
  Show-Step '[6/6] Запуск'

  if ($Port -le 0) { $Port = 3000 }

  if (Test-PortOpen $Port) {
    if (Test-HttpOk $Port) {
      Show-Ok 'приложение уже запущено'
      Write-Host ''
      Write-Host ("  Рабочее место доступно: http://127.0.0.1:$Port/ — открываем браузер.") -ForegroundColor Green
      Start-Process "http://127.0.0.1:$Port/"
      Read-Host '  Нажмите Enter, чтобы закрыть это окно'
      exit 0
    }
    while ((Test-PortOpen $Port) -and $Port -lt 3210) { $Port++ }
    Show-Warn "порт 3000 занят — используем порт $Port"
  }

  $env:HOSTNAME = '127.0.0.1'
  $env:PORT     = "$Port"
  $env:NEXT_TELEMETRY_DISABLED = '1'

  # фоновый процесс: ждёт ответа сервера и открывает браузер
  $openScript = @"
`$url = 'http://127.0.0.1:$Port/'
for (`$i = 0; `$i -lt 240; `$i++) {
  try {
    `$r = Invoke-WebRequest -Uri `$url -UseBasicParsing -TimeoutSec 2
    if (`$r.StatusCode -eq 200) { Start-Process `$url; break }
  } catch { }
  Start-Sleep -Milliseconds 750
}
"@
  $enc = [Convert]::ToBase64String([System.Text.Encoding]::Unicode.GetBytes($openScript))
  Start-Process powershell.exe -WindowStyle Hidden -ArgumentList "-NoProfile -ExecutionPolicy Bypass -EncodedCommand $enc"

  Write-Host ''
  Write-Host ("  Рабочее место: http://127.0.0.1:$Port/") -ForegroundColor Green
  Write-Host '  Браузер откроется автоматически (первый запуск страницы может занять время).'
  Write-Host '  Остановка приложения: закрыть это окно или Ctrl+C.'
  Write-Host ''

  if ($IsDev) {
    & npx.cmd next dev -p $Port
  } else {
    & $nodeExe (Join-Path $AppDir '.next\standalone\server.js')
  }
  $code = $LASTEXITCODE
  if ($code -ne 0) { throw "сервер остановился с кодом $code" }

} catch {
  Write-Host ''
  Write-Host ('  ОШИБКА: ' + $_.Exception.Message) -ForegroundColor Red
  Write-Host ''
  Write-Host ('  Журнал: ' + $LogDir) -ForegroundColor DarkGray
  exit 1
} finally {
  if ($script:DidPush) { try { Pop-Location } catch { } }
  try { Stop-Transcript | Out-Null } catch { }
}
