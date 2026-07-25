"""
MacroCraft - 右侧动作属性编辑面板 & 添加动作对话框
"""
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QFormLayout,
    QComboBox, QLineEdit, QSpinBox, QRadioButton,
    QPushButton, QLabel, QDialog, QDialogButtonBox,
    QStackedWidget, QSizePolicy,
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QKeySequence, QKeyEvent

from models import ActionItem, ACTION_TYPES


# ──────────────────────────────────────────────────────────
# 按键捕获控件
# ──────────────────────────────────────────────────────────

class KeyCaptureEdit(QLineEdit):
    """点击后捕获按键的输入框"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setReadOnly(True)
        self.setPlaceholderText("点击此处捕获按键...")
        self._capturing = False

    def mousePressEvent(self, event):
        self._capturing = True
        self.setPlaceholderText("请按下按键...")
        self.clear()
        super().mousePressEvent(event)

    def focusOutEvent(self, event):
        if self._capturing:
            self._capturing = False
            if not self.text():
                self.setPlaceholderText("点击此处捕获按键...")
        super().focusOutEvent(event)

    def keyPressEvent(self, event: QKeyEvent):
        if not self._capturing:
            return
        key = event.key()

        # 忽略修饰键单独按下
        if key in (Qt.Key_Shift, Qt.Key_Control, Qt.Key_Alt, Qt.Key_Meta,
                   Qt.Key_AltGr, Qt.Key_CapsLock, Qt.Key_NumLock, Qt.Key_ScrollLock):
            return

        mods = event.modifiers()

        # 构建按键显示字符串
        parts = []
        if mods & Qt.ControlModifier:
            parts.append("Ctrl+")
        if mods & Qt.AltModifier:
            parts.append("Alt+")
        if mods & Qt.ShiftModifier and not (Qt.Key_A <= key <= Qt.Key_Z):
            parts.append("Shift+")
        if mods & Qt.MetaModifier:
            parts.append("Win+")

        key_map = {
            Qt.Key_Space: "Space",
            Qt.Key_Return: "Enter",
            Qt.Key_Enter: "Enter",
            Qt.Key_Tab: "Tab",
            Qt.Key_Escape: "Esc",
            Qt.Key_Backspace: "Backspace",
            Qt.Key_Delete: "Delete",
            Qt.Key_Insert: "Insert",
            Qt.Key_Home: "Home",
            Qt.Key_End: "End",
            Qt.Key_PageUp: "PageUp",
            Qt.Key_PageDown: "PageDown",
            Qt.Key_Left: "←",
            Qt.Key_Right: "→",
            Qt.Key_Up: "↑",
            Qt.Key_Down: "↓",
            Qt.Key_Print: "PrintScreen",
            Qt.Key_Pause: "Pause",
        }

        if key in key_map:
            parts.append(key_map[key])
        elif Qt.Key_F1 <= key <= Qt.Key_F35:
            parts.append(f"F{key - Qt.Key_F1 + 1}")
        else:
            text = event.text()
            if text:
                parts.append(text.upper())
            else:
                ks = QKeySequence(key)
                name = ks.toString()
                if name:
                    parts.append(name)
                else:
                    return

        self.setText("".join(parts))
        self._capturing = False
        self.setPlaceholderText("点击此处捕获按键...")


# ──────────────────────────────────────────────────────────
# 动作属性编辑面板
# ──────────────────────────────────────────────────────────

class ActionPropPanel(QWidget):
    """右侧动作属性编辑面板"""

    action_modified = Signal(int, ActionItem)  # index, updated action

    def __init__(self, parent=None):
        super().__init__(parent)
        self._current_index: int | None = None
        self._current_action: ActionItem | None = None
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 0, 0, 0)
        layout.setSpacing(8)

        # 标题（始终显示）
        title = QLabel("动作属性")
        title.setStyleSheet("font-size: 11pt; font-weight: bold; padding: 2px 0;")
        layout.addWidget(title)

        # ── 用 QStackedWidget 切换空状态 / 表单 ──
        self.main_stack = QStackedWidget()

        # Page 0: 空状态
        empty_page = QWidget()
        empty_lo = QVBoxLayout(empty_page)
        empty_lo.setAlignment(Qt.AlignCenter)
        empty_lbl = QLabel("请选择一个动作")
        empty_lbl.setAlignment(Qt.AlignCenter)
        empty_lbl.setStyleSheet("color: #9aa0a6; font-size: 11pt;")
        empty_lo.addWidget(empty_lbl)
        self.main_stack.addWidget(empty_page)  # index 0

        # Page 1: 编辑表单
        self.form_widget = QWidget()
        form_layout = QFormLayout(self.form_widget)
        form_layout.setSpacing(10)
        form_layout.setContentsMargins(0, 4, 0, 4)

        # 动作类型
        self.type_combo = QComboBox()
        self.type_combo.addItems(ACTION_TYPES)
        form_layout.addRow("动作类型:", self.type_combo)

        # 按键捕获
        self.key_edit = KeyCaptureEdit()
        self.key_edit.setMinimumHeight(28)
        form_layout.addRow("按键/按钮:", self.key_edit)

        # 延迟模式：单选按钮组
        delay_mode_row = QHBoxLayout()
        self.fixed_radio = QRadioButton("固定延迟")
        self.random_radio = QRadioButton("随机延迟")
        self.fixed_radio.setChecked(True)
        delay_mode_row.addWidget(self.fixed_radio)
        delay_mode_row.addWidget(self.random_radio)
        delay_mode_row.addStretch()
        form_layout.addRow("延迟模式:", delay_mode_row)

        # 延迟值 - QStackedWidget 切换固定/随机，高度不变
        self.delay_stack = QStackedWidget()
        self.delay_stack.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

        # Page 0: 固定延迟
        self.fixed_delay_widget = QWidget()
        fixed_lo = QHBoxLayout(self.fixed_delay_widget)
        fixed_lo.setContentsMargins(0, 0, 0, 0)
        self.fixed_spin = QSpinBox()
        self.fixed_spin.setRange(0, 60000)
        self.fixed_spin.setValue(50)
        self.fixed_spin.setSuffix(" ms")
        fixed_lo.addWidget(self.fixed_spin)
        fixed_lo.addStretch()
        self.delay_stack.addWidget(self.fixed_delay_widget)

        # Page 1: 随机延迟
        self.random_delay_widget = QWidget()
        random_lo = QHBoxLayout(self.random_delay_widget)
        random_lo.setContentsMargins(0, 0, 0, 0)
        self.min_spin = QSpinBox()
        self.min_spin.setRange(0, 60000)
        self.min_spin.setValue(50)
        self.min_spin.setSuffix(" ms")
        self.max_spin = QSpinBox()
        self.max_spin.setRange(0, 60000)
        self.max_spin.setValue(100)
        self.max_spin.setSuffix(" ms")
        random_lo.addWidget(QLabel("最小:"))
        random_lo.addWidget(self.min_spin)
        random_lo.addWidget(QLabel("最大:"))
        random_lo.addWidget(self.max_spin)
        random_lo.addStretch()
        self.delay_stack.addWidget(self.random_delay_widget)

        form_layout.addRow("延迟:", self.delay_stack)

        # 备注
        self.note_edit = QLineEdit()
        self.note_edit.setPlaceholderText("可选备注")
        form_layout.addRow("备注:", self.note_edit)

        self.main_stack.addWidget(self.form_widget)  # index 1

        layout.addWidget(self.main_stack, 1)

        # ── 应用按钮（始终可见） ──
        self.apply_btn = QPushButton("✓ 应用修改")
        self.apply_btn.setObjectName("primary")
        layout.addWidget(self.apply_btn)

        # ── 初始状态 ──
        self.main_stack.setCurrentIndex(0)
        self.apply_btn.setEnabled(False)

        # ── 信号连接 ──
        self.apply_btn.clicked.connect(self._on_apply)
        self.fixed_radio.toggled.connect(self._on_delay_mode_changed)

        # 初始显示固定延迟
        self._on_delay_mode_changed()

    def _on_delay_mode_changed(self):
        """固定/随机延迟模式切换"""
        self.delay_stack.setCurrentIndex(0 if self.fixed_radio.isChecked() else 1)

    def _on_apply(self):
        """应用修改，更新数据并发出信号"""
        if self._current_index is None or self._current_action is None:
            return

        action_type = self.type_combo.currentText()
        key = self.key_edit.text()
        note = self.note_edit.text().strip()

        if self.fixed_radio.isChecked():
            delay_min = delay_max = self.fixed_spin.value()
        else:
            delay_min = self.min_spin.value()
            delay_max = self.max_spin.value()
            if delay_min > delay_max:
                delay_min, delay_max = delay_max, delay_min
                self.min_spin.setValue(delay_min)
                self.max_spin.setValue(delay_max)

        # 更新当前 action
        self._current_action.action_type = action_type
        self._current_action.key = key
        self._current_action.delay_min = delay_min
        self._current_action.delay_max = delay_max
        self._current_action.note = note

        self.action_modified.emit(self._current_index, self._current_action)

    # ── 公开接口 ─────────────────────────────────────────

    def load_action(self, action: ActionItem, index: int):
        """加载指定动作到编辑面板"""
        self._current_index = index
        self._current_action = action

        self.type_combo.setCurrentText(action.action_type)
        self.key_edit.setText(action.key)
        self.note_edit.setText(action.note)

        if action.is_fixed_delay:
            self.fixed_radio.setChecked(True)
            self.fixed_spin.setValue(action.delay_min)
        else:
            self.random_radio.setChecked(True)
            self.min_spin.setValue(action.delay_min)
            self.max_spin.setValue(action.delay_max)

        self.main_stack.setCurrentIndex(1)
        self.apply_btn.setEnabled(True)

    def clear(self):
        """回到空状态"""
        self._current_index = None
        self._current_action = None
        self.main_stack.setCurrentIndex(0)
        self.apply_btn.setEnabled(False)


# ──────────────────────────────────────────────────────────
# 添加动作对话框
# ──────────────────────────────────────────────────────────

class AddActionDialog(QDialog):
    """添加新动作的简易对话框"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("添加动作")
        self.setMinimumWidth(380)
        self.setModal(True)
        self._result: ActionItem | None = None
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        form = QFormLayout()
        form.setSpacing(10)

        self.type_combo = QComboBox()
        self.type_combo.addItems(ACTION_TYPES)
        form.addRow("动作类型:", self.type_combo)

        self.key_edit = KeyCaptureEdit()
        self.key_edit.setMinimumHeight(28)
        form.addRow("按键/按钮:", self.key_edit)

        # 延迟范围
        delay_row = QHBoxLayout()
        self.delay_min_spin = QSpinBox()
        self.delay_min_spin.setRange(0, 60000)
        self.delay_min_spin.setValue(50)
        self.delay_min_spin.setSuffix(" ms")
        self.delay_max_spin = QSpinBox()
        self.delay_max_spin.setRange(0, 60000)
        self.delay_max_spin.setValue(100)
        self.delay_max_spin.setSuffix(" ms")
        delay_row.addWidget(QLabel("最小:"))
        delay_row.addWidget(self.delay_min_spin)
        delay_row.addWidget(QLabel("最大:"))
        delay_row.addWidget(self.delay_max_spin)
        form.addRow("延迟范围:", delay_row)

        self.note_edit = QLineEdit()
        self.note_edit.setPlaceholderText("可选备注")
        form.addRow("备注:", self.note_edit)

        layout.addLayout(form)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Ok).setText("添加")
        buttons.button(QDialogButtonBox.Cancel).setText("取消")
        buttons.accepted.connect(self._on_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _on_accept(self):
        dmin = self.delay_min_spin.value()
        dmax = self.delay_max_spin.value()
        if dmin > dmax:
            dmin, dmax = dmax, dmin
        self._result = ActionItem(
            action_type=self.type_combo.currentText(),
            key=self.key_edit.text(),
            delay_min=dmin,
            delay_max=dmax,
            note=self.note_edit.text().strip(),
        )
        self.accept()

    def get_action(self) -> ActionItem | None:
        return self._result
