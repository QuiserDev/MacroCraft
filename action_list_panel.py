"""
MacroCraft - 中间动作事件列表面板
"""
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QListWidget,
    QListWidgetItem, QPushButton, QLabel, QFrame,
    QMessageBox, QMenu,
)
from PySide6.QtCore import Qt, Signal, QSize
from PySide6.QtGui import QFont, QAction

from models import ActionItem, ACTION_TYPES, ACTION_TYPE_ICONS


class ActionItemWidget(QFrame):
    """中间面板中每个动作项的自定义 Widget"""

    def __init__(self, action: ActionItem, index: int, parent=None):
        super().__init__(parent)
        self.action = action
        self.index = index
        self._setup_ui()

    def _setup_ui(self):
        self.setFixedHeight(48)
        self.setStyleSheet("""
            ActionItemWidget {
                background: transparent;
                border: none;
                border-radius: 4px;
            }
            ActionItemWidget:hover {
                background-color: #f0f4f8;
            }
        """)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 4, 10, 4)
        layout.setSpacing(8)

        # 拖拽手柄
        drag_lbl = QLabel("⠿")
        drag_lbl.setFixedWidth(18)
        drag_lbl.setAlignment(Qt.AlignCenter)
        drag_lbl.setStyleSheet("color: #9aa0a6; font-size: 16px; font-weight: bold;")
        layout.addWidget(drag_lbl)

        # 动作类型图标
        icon_text = ACTION_TYPE_ICONS.get(self.action.action_type, "?")
        icon_lbl = QLabel(icon_text)
        icon_lbl.setFixedWidth(32)
        icon_lbl.setAlignment(Qt.AlignCenter)
        icon_lbl.setStyleSheet("font-size: 13px; color: #4a8fe7; font-weight: bold;")
        layout.addWidget(icon_lbl)

        # 中间文字区域（垂直）
        text_vbox = QVBoxLayout()
        text_vbox.setSpacing(1)

        desc_text = f'{self.action.action_type}: "{self.action.key}"' if self.action.key else self.action.action_type
        self.desc_lbl = QLabel(desc_text)
        self.desc_lbl.setStyleSheet("font-weight: bold; font-size: 10pt;")
        text_vbox.addWidget(self.desc_lbl)

        if self.action.note:
            self.note_lbl = QLabel(self.action.note)
            self.note_lbl.setStyleSheet("color: #9aa0a6; font-size: 9pt;")
            text_vbox.addWidget(self.note_lbl)

        layout.addLayout(text_vbox, 1)

        # 右侧延迟标签
        self.delay_lbl = QLabel(self.action.delay_display)
        self.delay_lbl.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.delay_lbl.setStyleSheet("color: #5f6368; font-size: 10pt; padding-right: 4px;")
        layout.addWidget(self.delay_lbl)

    def update_action(self, action: ActionItem, index: int):
        self.action = action
        self.index = index

        desc_text = f'{action.action_type}: "{action.key}"' if action.key else action.action_type
        self.desc_lbl.setText(desc_text)
        self.delay_lbl.setText(action.delay_display)

        # 更新图标
        icon_text = ACTION_TYPE_ICONS.get(action.action_type, "?")
        # 因为图标是独立的 QLabel，放在 layout 第 2 个位置
        icon_lbl = self.layout().itemAt(1).widget()
        if isinstance(icon_lbl, QLabel):
            icon_lbl.setText(icon_text)

        # 更新备注
        if action.note:
            if not hasattr(self, 'note_lbl') or self.note_lbl is None:
                self.note_lbl = QLabel(action.note)
                self.note_lbl.setStyleSheet("color: #9aa0a6; font-size: 9pt;")
                self.layout().itemAt(2).layout().addWidget(self.note_lbl)
            else:
                self.note_lbl.setText(action.note)
                self.note_lbl.show()
        else:
            if hasattr(self, 'note_lbl'):
                self.note_lbl.hide()


class ActionListPanel(QWidget):
    """动作事件列表面板（中间）"""

    action_selected = Signal(int)  # index in the current macro
    actions_changed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._actions: list[ActionItem] = []
        self._current_macro_name: str = ""
        self._selected_index: int | None = None

        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 0, 4, 0)
        layout.setSpacing(6)

        # 标题栏
        self.title_lbl = QLabel("请选择一个宏")
        self.title_lbl.setStyleSheet("font-size: 11pt; font-weight: bold; padding: 2px 0;")
        layout.addWidget(self.title_lbl)

        # 工具栏
        toolbar = QHBoxLayout()
        self.add_btn = QPushButton("＋ 添加动作")
        self.clear_btn = QPushButton("清空列表")
        self.add_btn.setObjectName("primary")
        self.clear_btn.setEnabled(False)
        toolbar.addWidget(self.add_btn)
        toolbar.addStretch()
        toolbar.addWidget(self.clear_btn)
        layout.addLayout(toolbar)

        # 列表 + 空状态占位（用QStackedWidget来切换）
        from PySide6.QtWidgets import QStackedWidget

        self.stack = QStackedWidget()
        self.stack.setContentsMargins(0, 0, 0, 0)

        # Page 0: 空状态
        self.empty_widget = QWidget()
        empty_layout = QVBoxLayout(self.empty_widget)
        empty_layout.setAlignment(Qt.AlignCenter)
        empty_label = QLabel("暂无动作\n点击【添加动作】开始")
        empty_label.setAlignment(Qt.AlignCenter)
        empty_label.setStyleSheet("color: #9aa0a6; font-size: 11pt;")
        empty_layout.addWidget(empty_label)
        self.stack.addWidget(self.empty_widget)

        # Page 1: 动作列表
        self.list_widget = QListWidget()
        self.list_widget.setAlternatingRowColors(True)
        self.list_widget.setDragDropMode(QListWidget.InternalMove)
        self.list_widget.setDefaultDropAction(Qt.MoveAction)
        self.list_widget.setSelectionMode(QListWidget.SingleSelection)
        self.list_widget.itemClicked.connect(self._on_item_clicked)
        # 拖拽结束重新排序
        self.list_widget.model().rowsMoved.connect(self._on_rows_moved)
        self.list_widget.setContextMenuPolicy(Qt.CustomContextMenu)
        self.list_widget.customContextMenuRequested.connect(self._on_context_menu)
        self.list_widget.installEventFilter(self)  # for Delete key
        self.stack.addWidget(self.list_widget)

        self.stack.setCurrentIndex(0)  # start with empty state
        layout.addWidget(self.stack)

        # 计数标签
        self.count_lbl = QLabel("动作数: 0")
        self.count_lbl.setStyleSheet("color: #9aa0a6; font-size: 9pt; padding: 2px 0;")
        layout.addWidget(self.count_lbl)

        # 信号连接
        self.add_btn.clicked.connect(self._on_add_action)
        self.clear_btn.clicked.connect(self._on_clear)

    # ── 事件过滤器（Delete 键删除） ──────────────────────

    def eventFilter(self, obj, event):
        from PySide6.QtCore import QEvent
        if obj is self.list_widget and event.type() == QEvent.KeyPress:
            from PySide6.QtGui import QKeyEvent
            ke: QKeyEvent = event
            if ke.key() == Qt.Key_Delete:
                self._on_delete_selected()
                return True
        return super().eventFilter(obj, event)

    # ── 信号处理 ─────────────────────────────────────────

    def _on_item_clicked(self, item: QListWidgetItem):
        row = self.list_widget.row(item)
        self._selected_index = row
        self.action_selected.emit(row)

    def _on_rows_moved(self):
        """拖拽排序后重新整理数据"""
        new_actions = []
        for i in range(self.list_widget.count()):
            item = self.list_widget.item(i)
            w = self.list_widget.itemWidget(item)
            if isinstance(w, ActionItemWidget):
                new_actions.append(w.action)
        if len(new_actions) == len(self._actions):
            self._actions[:] = new_actions
            self._refresh_widgets()
            self.actions_changed.emit()

    def _on_add_action(self):
        """直接添加默认动作，用户在右侧修改"""
        action = ActionItem(
            action_type=ACTION_TYPES[0],
            key="",
            delay_min=50,
            delay_max=100,
            note="",
        )
        self._actions.append(action)
        self._refresh_list()
        last_row = self.list_widget.count() - 1
        self.list_widget.setCurrentRow(last_row)
        self._selected_index = last_row
        self.action_selected.emit(last_row)
        self.actions_changed.emit()

    def _on_clear(self):
        if not self._actions:
            return
        ans = QMessageBox.question(
            self, "确认清空",
            "确定清空当前宏的所有动作？\n此操作不可撤销。",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        )
        if ans != QMessageBox.Yes:
            return
        self._actions.clear()
        self._selected_index = None
        self._refresh_list()
        self.actions_changed.emit()

    def _on_delete_selected(self):
        if self._selected_index is None or self._selected_index >= len(self._actions):
            return
        del self._actions[self._selected_index]
        self._selected_index = None
        self._refresh_list()
        self.actions_changed.emit()

    def _on_context_menu(self, pos):
        item = self.list_widget.itemAt(pos)
        if item is None:
            return
        menu = QMenu(self)
        del_action = QAction("删除动作", self)
        menu.addAction(del_action)
        action = menu.exec(self.list_widget.mapToGlobal(pos))
        if action == del_action:
            self._on_delete_selected()

    # ── 列表刷新 ─────────────────────────────────────────

    def _refresh_list(self):
        """重建列表项"""
        self.list_widget.clear()
        if self._actions:
            self.stack.setCurrentIndex(1)
            for i, act in enumerate(self._actions):
                self._add_item_widget(act, i)
        else:
            self.stack.setCurrentIndex(0)
        self.count_lbl.setText(f"动作数: {len(self._actions)}")

    def _refresh_widgets(self):
        """刷新已有项的数据（不重建）"""
        for i in range(self.list_widget.count()):
            item = self.list_widget.item(i)
            w = self.list_widget.itemWidget(item)
            if isinstance(w, ActionItemWidget):
                w.update_action(self._actions[i], i)

    def _add_item_widget(self, action: ActionItem, index: int):
        item = QListWidgetItem(self.list_widget)
        item.setSizeHint(QSize(0, 50))
        widget = ActionItemWidget(action, index)
        self.list_widget.setItemWidget(item, widget)

    # ── 公开方法 ─────────────────────────────────────────

    def load_macro(self, name: str, actions: list[ActionItem]):
        """切换当前宏"""
        self._current_macro_name = name
        self.title_lbl.setText(f"{name} - 动作列表")
        self._actions = actions
        self._selected_index = None
        self._refresh_list()
        self.clear_btn.setEnabled(len(actions) > 0)

    def clear(self):
        """无宏选中时调用"""
        self._current_macro_name = ""
        self.title_lbl.setText("请选择一个宏")
        self._actions.clear()
        self._selected_index = None
        self._refresh_list()
        self.clear_btn.setEnabled(False)

    def update_action_at(self, index: int, action: ActionItem):
        """更新指定位置的 action 数据（来自右侧面板应用修改）"""
        if 0 <= index < len(self._actions):
            # 直接替换引用
            self._actions[index].action_type = action.action_type
            self._actions[index].key = action.key
            self._actions[index].delay_min = action.delay_min
            self._actions[index].delay_max = action.delay_max
            self._actions[index].note = action.note
            self._refresh_widgets()
            self.actions_changed.emit()

    def get_action(self, index: int) -> ActionItem | None:
        if 0 <= index < len(self._actions):
            return self._actions[index]
        return None

    @property
    def selected_index(self) -> int | None:
        return self._selected_index

    @property
    def actions(self) -> list[ActionItem]:
        return self._actions
