# 안드로이드 명령줄 도구만으로 에뮬레이터를 D 드라이브에 깐다. (Android Studio 안 씀)
# 처음 한 번: 약관 동의가 필요하다 ->  sdkmanager.bat --sdk_root=D:\Android\Sdk --licenses
param(
  [string]$Image = 'system-images;android-35;default;x86_64',
  [string]$Avd   = 'fishmap390'
)
$ErrorActionPreference = 'Stop'
$env:JAVA_HOME        = 'D:\Android\jdk\jdk-17.0.21.1+2'
$env:ANDROID_HOME     = 'D:\Android\Sdk'
$env:ANDROID_SDK_ROOT = 'D:\Android\Sdk'
$env:ANDROID_AVD_HOME = 'D:\Android\avd'
$env:ANDROID_USER_HOME = 'D:\Android\emu-home'
$env:ANDROID_EMULATOR_HOME = 'D:\Android\emu-home'

$sdkmanager = 'D:\Android\Sdk\cmdline-tools\latest\bin\sdkmanager.bat'
$avdmanager = 'D:\Android\Sdk\cmdline-tools\latest\bin\avdmanager.bat'

& $sdkmanager --sdk_root=D:\Android\Sdk 'platform-tools' 'emulator' $Image
if ($LASTEXITCODE -ne 0) { throw "SDK 내려받기 실패 (약관 동의부터 하세요)" }

# 390dp 폭 기기: 1170x2532 화소 @ 480dpi  ->  1170*160/480 = 390dp
'no' | & $avdmanager create avd -n $Avd -k $Image --force
$cfg = "D:\Android\avd\$Avd.avd\config.ini"
$keep = Get-Content $cfg | Where-Object { $_ -notmatch '^(hw\.lcd\.(width|height|density)|hw\.keyboard|disk\.dataPartition\.size|hw\.ramSize)=' }
$keep + @(
  'hw.lcd.width=1170',
  'hw.lcd.height=2532',
  'hw.lcd.density=480',
  'hw.keyboard=yes',
  'hw.ramSize=2048',
  'disk.dataPartition.size=3G'
) | Set-Content $cfg -Encoding ASCII

Write-Output "AVD $Avd 준비 완료 (390dp x 844dp)"
& 'D:\Android\Sdk\emulator\emulator.exe' -accel-check
