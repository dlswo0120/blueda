"""[!] 파일 이슈: 뒤에서 전처리 점검을 돌려 상단 버튼·팝업 목록을 갱신

MainWindow가 이 클래스를 함께 상속합니다 (app.py 참고). self는 MainWindow입니다.
"""


from PySide6.QtCore import Qt
from shiboken6 import isValid as shiboken_valid
from PySide6.QtWidgets import (
    QHBoxLayout,
)

from ...limits import ISSUE_POPUP_MAX
from ...issues import NEED, collect_issues, summary
from ..widgets import Popup, Worker, button, label, repolish


class IssuesMixin:
    # ------------------------------------------------------------------ [!] 파일 이슈
    """[!] 이슈 버튼: 파일을 열거나 데이터·설정이 바뀌면 뒤에서 전처리 점검을 돌려 상단에 표시합니다.

    _issue_gen(세대 번호)으로 늦게 도착한 이전 점검 결과를 버립니다 (다른 파일의 이슈가 표시되지 않게).
    """
    def refresh_issues(self):
        """전처리 점검을 뒤에서 돌려 이슈 버튼을 갱신합니다 (화면이 멈추지 않게 별도 스레드)."""
        if self.df is None:
            return
        self.issues = []
        self._issue_gen = getattr(self, "_issue_gen", 0) + 1
        gen = self._issue_gen
        w = Worker(collect_issues, self.df, self.cfg.outlier_iqr_k, self.cfg.missing_warn_ratio)
        w.done.connect(lambda issues, g=gen: self._issues_ready(issues, g))
        w.failed.connect(lambda msg: self.log("FAIL", f"이슈 점검 실패: {msg}"))
        # 이전 점검이 아직 돌고 있을 수 있으므로, 끝날 때까지 모든 스레드의 참조를 잡아 둡니다.
        # (참조를 놓치면 실행 중인 스레드가 지워지면서 프로그램이 강제 종료됨)
        self._bg_workers = [x for x in getattr(self, "_bg_workers", []) if x.isRunning()] + [w]
        self.issue_worker = w
        w.start()

    def _issue_running(self):
        """지금 이슈 점검 스레드가 돌고 있는지."""
        w = getattr(self, "issue_worker", None)
        return w is not None and w.isRunning()

    def _invalidate_issues(self):
        """새 파일을 열면 이슈 버튼을 지우고, 아직 도는 이전 파일 점검의 결과는 도착해도 버리게 합니다."""
        self._issue_gen = getattr(self, "_issue_gen", 0) + 1
        self.issues = []
        self.issue_btn.hide()

    def _issues_ready(self, issues, gen=None):
        """점검 결과를 받아 버튼 글자·색을 바꿉니다. 세대 번호가 다르거나 창이 지워졌으면 버립니다."""
        if gen is None or gen != self._issue_gen:
            return                                 # 더 새 점검이 시작됐으면 이전 결과는 버림
        if not shiboken_valid(self.issue_btn):
            return                                 # 창이 이미 지워진 뒤 도착한 결과
        self.issues = issues
        text, level = summary(issues)
        self.issue_btn.setVisible(bool(text))
        self.issue_btn.setText(text)
        self.issue_btn.setProperty("level", "need" if level == NEED else "review")
        repolish(self.issue_btn)

    def show_issues(self):
        """버튼을 누르면 이슈 목록 팝업(최대 ISSUE_POPUP_MAX줄)과 바로 가기 버튼을 보여줍니다."""
        issues = getattr(self, "issues", [])
        pop = Popup(460, self)
        n_need = sum(i.level == NEED for i in issues)
        head = f"이 파일의 이슈 {len(issues)}개"
        if n_need:
            head += f" (확인 필요 {n_need}개)"
        pop.box.addWidget(label(head, None))
        for i in issues[:ISSUE_POPUP_MAX]:
            row = QHBoxLayout()
            row.setSpacing(8)
            tag = label(i.level, "issue_need" if i.level == NEED else "issue_review")
            tag.setFixedWidth(64)
            row.addWidget(tag, 0, Qt.AlignTop)
            text = label(i.text, None, True)
            text.setFixedWidth(290)              # 너비를 정해야 줄바꿈 높이가 맞게 계산되어 잘리지 않음
            row.addWidget(text, 1)
            act = button("날짜로 바꾸기" if i.action == "dates" else "점검 보기", "link")
            act.setFixedWidth(84)
            act.clicked.connect(lambda _=False, a=i.action: (pop.close(), self._issue_action(a)))
            row.addWidget(act, 0, Qt.AlignTop)
            pop.box.addLayout(row)
        if len(issues) > ISSUE_POPUP_MAX:
            pop.box.addWidget(label(f"외 {len(issues) - ISSUE_POPUP_MAX}개는 전처리 점검 결과에서 볼 수 있습니다.", "sub"))
        foot = label("이슈가 있어도 분석은 할 수 있습니다. 결과를 해석할 때 참고하세요.", "sub", True)
        foot.setFixedWidth(440)
        pop.box.addWidget(foot)
        self.issue_popup = pop
        pop.show_below(self.issue_btn)

    def _issue_action(self, action):
        """바로 가기: 'dates'면 날짜 변환 창, 아니면 전처리 점검을 실행해 결과를 보여줍니다.

        시작 화면에서 누르면 먼저 분석 화면을 엽니다 (분석 시작이 날짜 변환 제안까지 띄우므로 'dates'는 거기서 끝).
        """
        if self.stack.currentWidget() is not self.main:
            self.start_analysis()
            if action == "dates":
                return
        if action == "dates":
            self.offer_date_conversion(announce_none=True)
        else:
            self.choose_method("check")
            self.run_analysis("check", {})

