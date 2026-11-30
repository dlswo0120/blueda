"""exe 시작점 (PyInstaller가 이 파일을 BLUEDA.exe로 묶습니다).

python -m blueda 와 같습니다. 자동 점검은 BLUEDA.exe --smoke <결과 폴더> (blueda/gui/smoke.py).

콘솔 창이 없는 exe는 시작하다 오류가 나면 PyInstaller 오류 대화상자를 띄우고 멈춥니다.
그래서 오류를 먼저 파일로 남깁니다.
- 자동 점검: <결과 폴더>/crash.log
- 평소 실행: %APPDATA%\\BLUEDA\\crash.log (설정 파일과 같은 폴더). 문의할 때 이 파일을 보내면 원인을 찾기 쉽습니다.
"""
import os
import sys
import traceback


def _crash_log_path():
    if "--smoke" in sys.argv[:-1]:
        return os.path.join(sys.argv[sys.argv.index("--smoke") + 1], "crash.log")
    base = os.environ.get("APPDATA") or os.path.expanduser("~")
    return os.path.join(base, "BLUEDA", "crash.log")


if __name__ == "__main__":
    try:
        from blueda.gui.app import main      # 라이브러리가 exe에 빠졌으면 여기서 오류가 남
        code = main()
    except Exception:
        path = _crash_log_path()
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fp:
            fp.write(traceback.format_exc())
        code = 3
    sys.exit(code)
