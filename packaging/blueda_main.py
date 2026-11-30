"""exe 시작점 (PyInstaller가 이 파일을 BLUEDA.exe로 묶습니다).

python -m blueda 와 같습니다. 자동 점검은 BLUEDA.exe --smoke <결과 폴더> (blueda/gui/smoke.py).
"""
import sys

from blueda.gui.app import main

if __name__ == "__main__":
    sys.exit(main())
