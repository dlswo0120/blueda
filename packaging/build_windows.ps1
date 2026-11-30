# [목적] 윈도우에서 BLUEDA.exe(폴더 방식)를 만듭니다. GitHub Actions와 개인 PC에서 같은 스크립트를 씁니다.
# 사용: 저장소 맨 위 폴더에서
#   python -m venv .venv ; .venv\Scripts\activate
#   pip install -e ".[gui]" pyinstaller
#   powershell -ExecutionPolicy Bypass -File packaging\build_windows.ps1
# 결과: dist\BLUEDA\BLUEDA.exe  (폴더 통째로 옮겨서 씀), dist\BLUEDA-windows.zip

$ErrorActionPreference = "Stop"

# --onedir   : 폴더 방식. 실행할 때 압축을 풀지 않아 onefile보다 빨리 켜짐
# --windowed : 검은 콘솔 창 없이 프로그램 창만 띄움
# --add-data : 화면에 쓰는 그림 파일(드롭다운 화살표 등). 윈도우에서는 '원본;대상' 형식
# --exclude-module : 테스트·노트북 도구는 exe에 넣지 않음 (용량 절약)
pyinstaller --noconfirm --clean --onedir --windowed `
    --name BLUEDA `
    --add-data "blueda/gui/assets;blueda/gui/assets" `
    --exclude-module tkinter --exclude-module pytest --exclude-module hypothesis `
    --exclude-module IPython --exclude-module ipykernel --exclude-module jupyter_client `
    packaging/blueda_main.py

if (Test-Path dist\BLUEDA-windows.zip) { Remove-Item dist\BLUEDA-windows.zip }
Compress-Archive -Path dist\BLUEDA -DestinationPath dist\BLUEDA-windows.zip
$size = [math]::Round((Get-Item dist\BLUEDA-windows.zip).Length / 1MB, 1)
Write-Host "완료: dist\BLUEDA\BLUEDA.exe  (zip $size MB)"
