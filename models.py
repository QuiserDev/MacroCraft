"""
MacroCraft - 数据模型
"""
from __future__ import annotations
from dataclasses import dataclass, field

# 动作类型常量
ACTION_TYPE_KEY_PRESS = "按键按下"
ACTION_TYPE_KEY_RELEASE = "按键释放"
ACTION_TYPE_MOUSE_L_PRESS = "鼠标左键按下"
ACTION_TYPE_MOUSE_L_RELEASE = "鼠标左键释放"
ACTION_TYPE_MOUSE_R_PRESS = "鼠标右键按下"
ACTION_TYPE_MOUSE_R_RELEASE = "鼠标右键释放"

ACTION_TYPES = [
    ACTION_TYPE_KEY_PRESS,
    ACTION_TYPE_KEY_RELEASE,
    ACTION_TYPE_MOUSE_L_PRESS,
    ACTION_TYPE_MOUSE_L_RELEASE,
    ACTION_TYPE_MOUSE_R_PRESS,
    ACTION_TYPE_MOUSE_R_RELEASE,
]

# 动作类型 → 图标文字（设计稿中的图标区域）
ACTION_TYPE_ICONS = {
    ACTION_TYPE_KEY_PRESS: "⌨↓",
    ACTION_TYPE_KEY_RELEASE: "⌨↑",
    ACTION_TYPE_MOUSE_L_PRESS: "🖱L",
    ACTION_TYPE_MOUSE_L_RELEASE: "🖱L",
    ACTION_TYPE_MOUSE_R_PRESS: "🖱R",
    ACTION_TYPE_MOUSE_R_RELEASE: "🖱R",
}


@dataclass
class ActionItem:
    """单个动作数据"""
    action_type: str = ACTION_TYPE_KEY_PRESS
    key: str = ""
    delay_min: int = 50
    delay_max: int = 100
    note: str = ""

    @property
    def is_fixed_delay(self) -> bool:
        return self.delay_min == self.delay_max

    @property
    def delay_display(self) -> str:
        if self.is_fixed_delay:
            return f"固定 {self.delay_min}ms"
        return f"随机 {self.delay_min}~{self.delay_max}ms"

    def copy(self) -> ActionItem:
        return ActionItem(
            action_type=self.action_type,
            key=self.key,
            delay_min=self.delay_min,
            delay_max=self.delay_max,
            note=self.note,
        )


@dataclass
class MacroData:
    """宏数据"""
    name: str = "新宏"
    actions: list[ActionItem] = field(default_factory=list)

    def copy(self) -> MacroData:
        return MacroData(name=self.name, actions=[a.copy() for a in self.actions])
