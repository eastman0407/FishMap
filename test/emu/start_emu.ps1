# 에뮬레이터를 띄운다. 끝내려면 Ctrl-C 또는 창 닫기.
param([string]$Avd = 'fishmap390', [switch]$NoWindow)
$env:ANDROID_HOME     = 'D:\Android\Sdk'
$env:ANDROID_SDK_ROOT = 'D:\Android\Sdk'
$env:ANDROID_AVD_HOME = 'D:\Android\avd'
$env:ANDROID_USER_HOME = 'D:\Android\emu-home'
$env:ANDROID_EMULATOR_HOME = 'D:\Android\emu-home'
# 🔴 중요: 에뮬레이터는 자료 칸(userdata)을 **윈도우 임시 폴더**에 만든다. 그대로 두면
#    C 드라이브가 한 번에 약 4GB 깎인다. 임시 폴더째 D 로 돌린다.
New-Item -ItemType Directory -Force 'D:\Android\tmp' | Out-Null
$env:TEMP = 'D:\Android\tmp'
$env:TMP  = 'D:\Android\tmp'
$a = @('-avd', $Avd, '-no-snapshot', '-no-boot-anim', '-gpu', 'swiftshader_indirect')
if ($NoWindow) { $a += '-no-window' }
& 'D:\Android\Sdk\emulator\emulator.exe' @a
