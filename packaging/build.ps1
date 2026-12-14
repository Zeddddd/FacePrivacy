param([Parameter(Mandatory)][ValidatePattern('^v[0-9]+\.[0-9]+\.[0-9]+(-[A-Za-z0-9.]+)?$')][string]$Tag)
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
$env:PYTHONUTF8 = '1'
$temp = New-Item -Type Directory -Path (Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString()))
$pyzip = Join-Path $temp 'python.zip'
$deps = Join-Path $temp 'packages'
$app = Join-Path $temp 'FacePrivacy'
$env:FACEPRIVACY_MODELS = Join-Path $temp 'models'
$env:QT_QPA_PLATFORM = 'offscreen'
curl.exe --retry 4 -fsSL https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip -o $pyzip
if ($LASTEXITCODE) { throw 'Python runtime download failed' }
python -m pip install --disable-pip-version-check --only-binary=:all: --no-compile --target $deps -r requirements.txt
if ($LASTEXITCODE) { throw 'Dependency resolution failed' }
python packaging/build.py $deps $pyzip $app
if ($LASTEXITCODE) { throw 'Packaging failed' }
$python = Join-Path $app 'runtime/python.exe'
& $python -B -X utf8 -m unittest discover -s tests
if ($LASTEXITCODE) { throw 'Unit tests failed' }
& $python -B -X utf8 (Join-Path $app 'src/portable.py') --self-test
if ($LASTEXITCODE) { throw 'Portable smoke test failed' }
python -c "import subprocess,sys; subprocess.run([sys.argv[1], '--self-test'], check=True,timeout=180)" (Join-Path $app 'FacePrivacy.exe')
if ($LASTEXITCODE) { throw 'Launcher test failed' }
New-Item -ItemType Directory -Path dist -Force | Out-Null
$zip = "FacePrivacy-$Tag-windows-x64.zip"
Add-Type -AssemblyName System.IO.Compression.FileSystem
[IO.Compression.ZipFile]::CreateFromDirectory($app, "$PWD/dist/$zip", [IO.Compression.CompressionLevel]::Optimal, $true)
$sum = (Get-FileHash "dist/$zip" -Algorithm SHA256).Hash.ToLowerInvariant()
"$sum  $zip" | Set-Content "dist/$zip.sha256" -Encoding ascii
