"""
MacroCraft - 左侧宏列表面板
"""
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QListWidget,
    QListWidgetItem, QPushButton, QLabel, QMessageBox,
)
from PySide6.QtCore import Qt, Signal
from models import MacroData

_ROLE_NAME = Qt.UserRole + 1


class MacroListPanel(QWidget):
    """宏列表面板（左侧）"""

    macro_selected = Signal(object)  # macro_id: str | None

    def __init__(self, parent=None):
        super().__init__(parent)
        self._macros: dict[str, MacroData] = {}
        self._macro_order: list[str] = []
        self._current_id: str | None = None
        self._next_id: int = 0
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 4, 0)
        layout.setSpacing(6)

        # 标题
        title_lbl = QLabel("宏列表")
        title_lbl.setStyleSheet("font-size: 11pt; font-weight: bold; padding: 2px 0;")
        layout.addWidget(title_lbl)

        # 列表（边框来自全局 QSS，只有一层）
        self.list_widget = QListWidget()
        self.list_widget.setAlternatingRowColors(True)
        self.list_widget.itemClicked.connect(self._on_item_clicked)
        self.list_widget.itemDoubleClicked.connect(self._on_item_rename)
        self.list_widget.itemChanged.connect(self._on_item_changed)
        layout.addWidget(self.list_widget, 1)

        # 按钮行
        btn_row = QHBoxLayout()
        btn_row.setSpacing(6)
        self.add_btn = QPushButton("新建宏")
        self.del_btn = QPushButton("删除宏")
        self.del_btn.setEnabled(False)
        btn_row.addWidget(self.add_btn)
        btn_row.addWidget(self.del_btn)
        layout.addLayout(btn_row)

        self.add_btn.clicked.connect(self._on_add)
        self.del_btn.clicked.connect(self._on_delete)

    def _on_item_clicked(self, item: QListWidgetItem):
        self._current_id = item.data(Qt.UserRole)
        self.del_btn.setEnabled(True)
        self.macro_selected.emit(self._current_id)

    def _on_item_rename(self, item: QListWidgetItem):
        item.setFlags(item.flags() | Qt.ItemIsEditable)
        self.list_widget.editItem(item)

    def _on_item_changed(self, item: QListWidgetItem):
        mid = item.data(Qt.UserRole)
        if mid not in self._macros:
            return
        name = item.text().strip()
        if name:
            self._macros[mid].name = name
            item.setData(_ROLE_NAME, name)
        else:
            old = item.data(_ROLE_NAME) or self._macros[mid].name
            item.setText(old)

    def _on_add(self):
        mid = f"m{self._next_id}"
        self._next_id += 1
        name = f"新宏 {mid}"
        self._macros[mid] = MacroData(name=name)
        self._macro_order.append(mid)

        item = QListWidgetItem(name)
        item.setData(Qt.UserRole, mid)
        item.setData(_ROLE_NAME, name)
        item.setFlags(item.flags() | Qt.ItemIsEditable)
        self.list_widget.addItem(item)

        self.list_widget.setCurrentItem(item)
        self._current_id = mid
        self.del_btn.setEnabled(True)
        self.macro_selected.emit(mid)

    def _on_delete(self):
        if self._current_id is None:
            return
        name = self._macros[self._current_id].name
        ans = QMessageBox.question(
            self, "确认删除",
            f'确定要删除宏"{name}"吗？\n此操作不可撤销。',
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        )
        if ans != QMessageBox.Yes:
            return

        del self._macros[self._current_id]
        self._macro_order.remove(self._current_id)

        for i in range(self.list_widget.count()):
            if self.list_widget.item(i).data(Qt.UserRole) == self._current_id:
                self.list_widget.takeItem(i)
                break

        if self._macro_order:
            self._select_by_id(self._macro_order[-1])
        else:
            self._current_id = None
            self.del_btn.setEnabled(False)
            self.macro_selected.emit(None)

    def _select_by_id(self, mid: str):
        for i in range(self.list_widget.count()):
            if self.list_widget.item(i).data(Qt.UserRole) == mid:
                self.list_widget.setCurrentItem(self.list_widget.item(i))
                self._current_id = mid
                self.del_btn.setEnabled(True)
                break

    def get_macro(self, mid: str) -> MacroData | None:
        return self._macros.get(mid)

    def get_all_macros(self) -> dict[str, MacroData]:
        return self._macros

    def get_macro_order(self) -> list[str]:
        return self._macro_order

    def add_macro_item(self, mid: str, macro: MacroData):
        self._macros[mid] = macro
        self._macro_order.append(mid)
        item = QListWidgetItem(macro.name)
        item.setData(Qt.UserRole, mid)
        item.setData(_ROLE_NAME, macro.name)
        item.setFlags(item.flags() | Qt.ItemIsEditable)
        self.list_widget.addItem(item)

    @property
    def current_id(self) -> str | None:
        return self._current_id

    @property
    def has_macros(self) -> bool:
        return len(self._macros) > 0
