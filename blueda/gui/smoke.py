"""exe 자동 점검 (스모크 테스트): GitHub Actions 윈도우 서버에서 만든 exe가 실제로 도는지 확인합니다.

사용: BLUEDA.exe --smoke <결과 폴더>
1. 가상 CSV(실습 파일 아님)를 만들어 읽고 '분석 시작' → 요약 통계 실행
2. 창 위치·크기·제목 표시줄 버튼·맑은 고딕 글꼴 여부·결과 상태를 smoke.json에 기록
3. 화면 전체(윈도우가 그린 제목 표시줄 포함)와 창 내용을 PNG로 저장
끝나면 종료 코드 0(성공) / 1(실패). 사용자는 쓰지 않는 개발용 기능입니다.
"""
import json
import os
import sys
import tempfile
import traceback

import numpy as np
import pandas as pd
from PySide6.QtCore import QEventLoop, Qt, QTimer
from PySide6.QtGui import QFontDatabase, QGuiApplication

TIMEOUT_MS = 90000   # 각 단계를 기다리는 최대 시간


def _wait(app, cond, timeout=TIMEOUT_MS):
    """cond()가 참이 될 때까지 이벤트를 돌리며 기다림. 시간이 넘으면 False"""
    loop_timer = QTimer()
    loop_timer.setSingleShot(True)
    loop_timer.start(timeout)
    while not cond():
        if not loop_timer.isActive():
            return False
        app.processEvents(QEventLoop.AllEvents, 100)
    return True


def _sample_csv(folder):
    """실습 파일 모양을 흉내 낸 가상 데이터 (한글 열 이름, cp949, 글자 날짜, 결측)"""
    rng = np.random.default_rng(0)
    n = 3000
    d = pd.DataFrame({
        "시도": rng.choice(["서울", "부산", "대구", "경기"], n),
        "처리일수": rng.gamma(3, 3, n).round(1),
        "점수": np.where(rng.random(n) < 0.05, np.nan, rng.normal(70, 10, n).round(1)),
        "접수일": pd.date_range("2025-01-01", periods=n, freq="h").strftime("%Y/%m/%d"),
    })
    p = os.path.join(folder, "점검용.csv")
    d.to_csv(p, index=False, encoding="cp949")
    return p


def run_smoke(app, win, out_dir):
    """창을 띄운 상태에서 점검을 돌리고 결과를 out_dir에 남긴다. 반환: 종료 코드"""
    os.makedirs(out_dir, exist_ok=True)
    info = {"python": sys.version, "frozen": bool(getattr(sys, "frozen", False)), "steps": []}
    ok = False
    try:
        screen = QGuiApplication.primaryScreen()
        area = screen.availableGeometry()
        info["screen_available"] = [area.x(), area.y(), area.width(), area.height()]
        info["device_pixel_ratio"] = screen.devicePixelRatio()
        info["malgun_gothic"] = "Malgun Gothic" in QFontDatabase.families() or "맑은 고딕" in QFontDatabase.families()
        _wait(app, lambda: win.isVisible(), 10000)
        fg = win.frameGeometry()
        f = win.windowFlags()
        info["window_frame"] = [fg.x(), fg.y(), fg.width(), fg.height()]
        info["window_inside_screen"] = area.contains(fg)
        info["title_buttons"] = {"minimize": bool(f & Qt.WindowMinimizeButtonHint),
                                 "maximize": bool(f & Qt.WindowMaximizeButtonHint),
                                 "close": bool(f & Qt.WindowCloseButtonHint),
                                 "frameless": bool(f & Qt.FramelessWindowHint)}

        path = _sample_csv(tempfile.mkdtemp())
        win.open_file(path)
        info["steps"].append(("파일 읽기", _wait(app, lambda: win.df is not None and win.start.start_btn.isEnabled())))
        win.start_analysis()
        if getattr(win, "date_dialog", None) is not None:
            win.date_dialog.reject()
        info["steps"].append(("분석 화면", _wait(app, lambda: not any(x.isRunning() for x in getattr(win, "_bg_workers", [])))))
        win.choose_method("describe")
        app.processEvents()
        _wait(app, lambda: win.main.bar.run_btn.isEnabled(), 5000)
        before = len(win.bd.results)
        win.main.bar.run_btn.click()
        done = _wait(app, lambda: len(win.bd.results) > before and not win.worker.isRunning())
        r = win.bd.results[-1] if done else None
        info["steps"].append(("요약 통계", bool(r) and r.status == "SUCCESS"))
        info["result_message"] = r.message if r else None
        app.processEvents()
        screen.grabWindow(0).save(os.path.join(out_dir, "screen.png"))     # 바탕화면 전체 (제목 표시줄 포함)
        win.grab().save(os.path.join(out_dir, "window.png"))              # 창 안쪽
        ok = all(s[1] for s in info["steps"]) and info["window_inside_screen"]
    except Exception:
        info["error"] = traceback.format_exc()
    info["ok"] = ok
    with open(os.path.join(out_dir, "smoke.json"), "w", encoding="utf-8") as fp:
        json.dump(info, fp, ensure_ascii=False, indent=2)
    return 0 if ok else 1
