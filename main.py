"""
MacroCraft - 鼠标宏管理器
入口文件，组装三栏 UI 并连接各面板信号
"""
import sys
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QSplitter, QWidget,
    QVBoxLayout, QMenuBar, QStatusBar, QLabel, QMessageBox,
)
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QAction

from models import ActionItem, MacroData
from macro_list_panel import MacroListPanel
from action_list_panel import ActionListPanel
from action_prop_panel import ActionPropPanel


class MainWindow(QMainWindow):
    """主窗口：三栏布局，串联面板信号"""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("MacroCraft - 鼠标宏管理器")
        self.setMinimumSize(960, 640)
        self.resize(960, 640)

        # ── 数据 ──
        self._current_macro_id: str | None = None

        # ── 构建 UI ──
        self._setup_menu()
        self._setup_central()
        self._setup_statusbar()
        self._connect_signals()

        # ── 默认创建一个宏 ──
        QTimer.singleShot(0, self._init_default_macro)

    # ────────────────────────────────────────────────
    # 菜单栏
    # ────────────────────────────────────────────────

    def _setup_menu(self):
        menubar = self.menuBar()

        file_menu = menubar.addMenu("文件(&F)")
        about_action = QAction("关于(&A)", self)
        about_action.triggered.connect(self._show_about)
        file_menu.addAction(about_action)

        file_menu.addSeparator()

        exit_action = QAction("退出(&Q)", self)
        exit_action.setShortcut("Ctrl+Q")
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        help_menu = menubar.addMenu("帮助(&H)")
        help_action = QAction("使用说明(&U)", self)
        help_action.triggered.connect(self._show_help)
        help_menu.addAction(help_action)

    # ────────────────────────────────────────────────
    # 中央三栏布局
    # ────────────────────────────────────────────────

    def _setup_central(self):
        central = QWidget()
        self.setCentralWidget(central)
        lo = QVBoxLayout(central)
        lo.setContentsMargins(8, 8, 8, 8)
        lo.setSpacing(0)

        splitter = QSplitter(Qt.Horizontal)
        splitter.setHandleWidth(2)
        splitter.setChildrenCollapsible(False)

        self.macro_panel = MacroListPanel()
        self.action_panel = ActionListPanel()
        self.prop_panel = ActionPropPanel()

        splitter.addWidget(self.macro_panel)
        splitter.addWidget(self.action_panel)
        splitter.addWidget(self.prop_panel)

        splitter.setSizes([180, 380, 340])

        lo.addWidget(splitter)

    # ────────────────────────────────────────────────
    # 状态栏
    # ────────────────────────────────────────────────

    def _setup_statusbar(self):
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_label = QLabel("就绪")
        self.status_bar.addWidget(self.status_label, 1)

    # ────────────────────────────────────────────────
    # 信号连接
    # ────────────────────────────────────────────────

    def _connect_signals(self):
        # 左侧 → 中间 & 右侧
        self.macro_panel.macro_selected.connect(self._on_macro_selected)

        # 中间 → 右侧
        self.action_panel.action_selected.connect(self._on_action_selected)

        # 右侧 → 中间（应用修改）
        self.prop_panel.action_modified.connect(self._on_action_modified)

        # 中间动作变化 → 更新状态栏
        self.action_panel.actions_changed.connect(self._update_status)

    # ────────────────────────────────────────────────
    # 槽函数
    # ────────────────────────────────────────────────

    def _init_default_macro(self):
        """首次启动时创建默认宏"""
        if not self.macro_panel.has_macros:
            self.macro_panel._on_add()
        else:
            mid = self.macro_panel.macro_order[0]
            self.macro_panel._select_by_id(mid)
            self._on_macro_selected(mid)

    def _on_macro_selected(self, macro_id: str | None):
        """切换当前宏"""
        self._current_macro_id = macro_id

        if macro_id is None:
            self.action_panel.clear()
            self.prop_panel.clear()
            self._update_status()
            return

        macro = self.macro_panel.get_macro(macro_id)
        if macro is None:
            return

        self.action_panel.load_macro(macro.name, macro.actions)
        self.prop_panel.clear()
        self._update_status()

    def _on_action_selected(self, index: int):
        """选中动作 → 加载到右侧面板"""
        action = self.action_panel.get_action(index)
        if action:
            self.prop_panel.load_action(action, index)

    def _on_action_modified(self, index: int, action: ActionItem):
        """右侧应用修改 → 更新中间列表"""
        self.action_panel.update_action_at(index, action)
        self._update_status()

    def _update_status(self):
        """更新状态栏"""
        if self._current_macro_id is None:
            self.status_label.setText("就绪")
            return

        macro = self.macro_panel.get_macro(self._current_macro_id)
        if macro is None:
            self.status_label.setText("就绪")
            return

        n = len(macro.actions)
        self.status_label.setText(
            f"当前宏: {macro.name}  |  动作数: {n}  |  修改已自动保存"
        )

    # ────────────────────────────────────────────────
    # 对话框
    # ────────────────────────────────────────────────

    def _show_about(self):
        QMessageBox.about(
            self,
            "关于 MacroCraft",
            "MacroCraft v0.1\n\n一个轻量级的鼠标宏管理器。\n基于 PySide6 构建。",
        )

    def _show_help(self):
        QMessageBox.information(
            self,
            "使用说明",
            "1. 左侧「新建宏」创建宏\n"
            "2. 中间「添加动作」添加按键/鼠标操作\n"
            "3. 右侧编辑动作属性后点击「应用修改」\n"
            "4. 动作列表支持拖拽排序\n"
            "5. 双击左侧宏名称可重命名",
        )


def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(open("theme.qss", encoding="utf-8").read())

    window = MainWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
