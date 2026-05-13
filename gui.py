#!/usr/bin/env python3
"""
AI图像转DNG工具 - 图形用户界面
圆润简约风格设计 (Rounded & Minimalist Design)
"""

import os
import sys
import threading
import json
import time
from datetime import datetime
from typing import Dict, List, Optional, Any

# 添加 src 目录到路径以支持直接运行 GUI
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'src'))

try:
    import customtkinter as ctk
    from PIL import Image, ImageTk
except ImportError as e:
    print(f"[警告] 依赖缺失: {e}")
    print()
    print(f"当前 Python: {sys.executable}")
    print(f"Python 版本: {sys.version.split()[0]}")
    print()
    print("请检查是否用正确的 Python 安装了依赖:")
    print()
    print("  1) 查看当前 Python 路径:")
    print(f"     where python")
    print()
    print("  2) 用正确的 Python 安装依赖后重试:")
    print("     pip install -r requirements.txt")
    print("     pip install -r requirements_gui.txt")
    print()
    print("  3) 或直接使用命令行界面:")
    print("     python -m src.cli.main normal input.jpg -o output.dng")
    print("     python -m src.cli.main list-cameras")
    print()
    print("  (注意: 使用 'python' 而非 'py', 确保版本一致)")
    sys.exit(0)

from main.converter import AIToDNGConverter

# ── Japanese SaaS Monochrome Theme ──
# 纯黑白灰自定义主题，不依赖内置 color theme
ctk.set_appearance_mode("Light")  # 默认白色为主，Dark 为夜间色
ctk.set_default_color_theme("green")  # 占位，实际颜色全部手动控制

# 调色板常量 — 浅色模式值 (Light Default)
# 所有 widget 调用中使用 (light, dark) 元组适配深色模式
BG_LIGHT = "#F5F5F5"
BG_DARK = "#1A1A1A"
CARD = "#FFFFFF"
CARD_DARK = "#2A2A2A"
MID = "#F0F0F0"
MID_DARK = "#222222"
TEXT = "#1A1A1A"
TEXT_DARK = "#FFFFFF"
TEXT_SEC = "#666666"
TEXT_SEC_DARK = "#999999"
TEXT_DIM = "#AAAAAA"
TEXT_DIM_DARK = "#555555"
BORDER = "#E8E8E8"
BORDER_DARK = "#333333"
BORDER_S = "#CCCCCC"
BORDER_S_DARK = "#444444"
ACCENT = "#000000"
ACCENT_DARK = "#FFFFFF"
ACCENT_INV = "#FFFFFF"
ACCENT_INV_DARK = "#000000"
# 简写别名（兼容脚本替换后的引用）
BG = BG_LIGHT
BG_D = BG_DARK
ACCENT_INVERT = ACCENT_INV
CARD_LIGHT = CARD
BORDER_S_LIGHT = BORDER
# Dark mode values (用于 (light, dark) 元组的第二个元素)
BG_D = "#1A1A1A"
CARD_D = "#2A2A2A"
MID_D = "#222222"
TEXT_D = "#FFFFFF"
TEXT_SEC_D = "#999999"
TEXT_DIM_D = "#555555"
BORDER_D = "#333333"
BORDER_S_D = "#444444"
ACCENT_D = "#FFFFFF"
ACCENT_INV_D = "#000000"

def make_btn(parent, text, command, primary=False, width=None):
    """创建统一风格的黑白按钮 (Light/Dark 自适应)"""
    kwargs = {
        "master": parent,
        "text": text,
        "command": command,
        "corner_radius": 2,
        "border_width": 1,
        "font": ctk.CTkFont(size=13, weight="normal"),
        "hover": True,
    }
    if width:
        kwargs["width"] = width
    if primary:
        # 主按钮：浅色=黑底白字，深色=白底黑字
        kwargs["fg_color"] = ("#000000", "#FFFFFF")
        kwargs["text_color"] = ("#FFFFFF", "#000000")
        kwargs["border_color"] = ("#000000", "#FFFFFF")
        kwargs["hover_color"] = ("#333333", "#CCCCCC")
    else:
        # 次按钮：透明底 + 边框
        kwargs["fg_color"] = "transparent"
        kwargs["text_color"] = ("#1A1A1A", "#FFFFFF")
        kwargs["border_color"] = ("#CCCCCC", "#444444")
        kwargs["hover_color"] = ("#E8E8E8", "#333333")
    return ctk.CTkButton(**kwargs)

def separator(parent, orientation="horizontal"):
    """创建细分割线 (Light/Dark 自适应)"""
    color = ("#E8E8E8", "#333333")
    if orientation == "horizontal":
        s = ctk.CTkFrame(parent, height=1, fg_color=color)
    else:
        s = ctk.CTkFrame(parent, width=1, fg_color=color)
    return s

class WizardDialog(ctk.CTkToplevel):
    """交互模式向导对话框 - Japanese SaaS style"""
    def __init__(self, parent, image_path, converter):
        super().__init__(parent)
        self.title("Wizard - Parameter Setup")
        self.geometry("520x620")
        self.resizable(False, False)
        self.attributes("-topmost", True)
        
        self.parent = parent
        self.image_path = image_path
        self.converter = converter
        self.result = None
        self._current_step = 0
        self._steps = ["场景", "光照", "相机", "意图"]
        
        # 分析图像
        self.analysis = self.converter.analyze_image(image_path)
        
        # 界面布局
        self.configure(fg_color=(BG, BG_D))
        self.create_widgets()
        
    def create_widgets(self):
        # Step indicator
        self.step_frame = ctk.CTkFrame(self, fg_color="transparent", height=40)
        self.step_frame.pack(fill="x", padx=30, pady=(30, 10))
        
        self.step_labels = []
        for i, step_name in enumerate(self._steps):
            if i > 0:
                sep = ctk.CTkLabel(self.step_frame, text="─", font=ctk.CTkFont(size=12),
                                   text_color=(TEXT_SEC, TEXT_SEC_D))
                sep.pack(side="left", padx=6)
            lbl = ctk.CTkLabel(self.step_frame, text=step_name,
                               font=ctk.CTkFont(size=11, weight="normal"),
                               text_color=(TEXT_SEC, TEXT_SEC_D))
            lbl.pack(side="left")
            self.step_labels.append(lbl)
        self._update_step(0)
        
        # Header
        self.header = ctk.CTkFrame(self, fg_color="transparent")
        self.header.pack(fill="x", padx=30, pady=(5, 5))
        
        ctk.CTkLabel(
            self.header, 
            text="参数设置向导", 
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color=(ACCENT, ACCENT_INVERT)
        ).pack(anchor="w")
        
        ctk.CTkLabel(
            self.header, 
            text=os.path.basename(self.image_path), 
            font=ctk.CTkFont(size=11),
            text_color=(TEXT_SEC, TEXT_SEC_D)
        ).pack(anchor="w")

        separator(self.header).pack(fill="x", pady=(12, 0))

        # 内容区域
        self.content = ctk.CTkScrollableFrame(
            self, corner_radius=0,
            fg_color="transparent",
            scrollbar_button_hover_color=(BORDER_S, BORDER_S_D)
        )
        self.content.pack(fill="both", expand=True, padx=30, pady=(10, 20))
        
        # 1. 场景识别
        self.add_section_title("场景类型")
        detected_scenes = self.analysis.get('detected_scenes', ['general'])
        self.scene_var = ctk.StringVar(value=detected_scenes[0] if detected_scenes else "general")
        
        scenes_frame = ctk.CTkFrame(self.content, fg_color="transparent")
        scenes_frame.pack(fill="x", pady=5)
        
        scenes = ["人像", "风景", "城市", "夜景", "微距"]
        scene_values = ["portrait", "landscape", "city", "night", "macro"]
        
        self.scene_combo = ctk.CTkComboBox(
            scenes_frame, 
            values=scenes,
            variable=self.scene_var,
            width=300,
            corner_radius=2,
            border_width=1,
            fg_color=(CARD_LIGHT, CARD_DARK),
            border_color=(BORDER, BORDER_D),
            button_color=(CARD_LIGHT, MID),
            button_hover_color=(BORDER, BORDER_D),
            dropdown_fg_color=(CARD_LIGHT, CARD_DARK),
            dropdown_hover_color=(BORDER, BORDER_D),
            dropdown_text_color=(ACCENT, ACCENT_INVERT),
        )
        self.scene_combo.pack(anchor="w")
        self.scene_combo.set(self.map_scene_to_display(self.scene_var.get()))

        separator(self.content).pack(fill="x", pady=12)

        # 2. 光照条件
        self.add_section_title("光照条件")
        light_frame = ctk.CTkFrame(self.content, fg_color="transparent")
        light_frame.pack(fill="x", pady=5)
        
        self.light_var = ctk.StringVar(value="auto")
        lights = ["自动", "明亮日光", "黄金时刻", "室内/阴天", "夜景"]
        light_values = ["auto", "bright", "sunset", "cloudy", "night"]
        
        self.light_combo = ctk.CTkComboBox(
            light_frame,
            values=lights,
            width=300,
            corner_radius=2,
            border_width=1,
            border_color=(BORDER, BORDER_D),
            button_color=(CARD_LIGHT, MID),
            button_hover_color=(BORDER, BORDER_D),
            dropdown_fg_color=(CARD_LIGHT, CARD_DARK),
            dropdown_hover_color=(BORDER, BORDER_D),
            dropdown_text_color=(ACCENT, ACCENT_INVERT),
        )
        self.light_combo.pack(anchor="w")
        self.light_combo.set("自动")

        separator(self.content).pack(fill="x", pady=12)

        # 3. 相机偏好
        self.add_section_title("相机偏好")
        camera_frame = ctk.CTkFrame(self.content, fg_color="transparent")
        camera_frame.pack(fill="x", pady=5)
        
        self.camera_combo = ctk.CTkComboBox(
            camera_frame,
            values=["智能匹配", "Sony A7M4", "Canon R5", "Nikon Z7 II", "Fujifilm X-T4"],
            width=300,
            corner_radius=2,
            border_width=1,
            border_color=(BORDER, BORDER_D),
            button_color=(CARD_LIGHT, MID),
            button_hover_color=(BORDER, BORDER_D),
            dropdown_fg_color=(CARD_LIGHT, CARD_DARK),
            dropdown_hover_color=(BORDER, BORDER_D),
            dropdown_text_color=(ACCENT, ACCENT_INVERT),
        )
        self.camera_combo.pack(anchor="w")
        self.camera_combo.set("智能匹配")

        separator(self.content).pack(fill="x", pady=12)

        # 4. 创作风格 (AI)
        self.add_section_title("创作描述")
        style_frame = ctk.CTkFrame(self.content, fg_color="transparent")
        style_frame.pack(fill="x", pady=5)
        
        self.prompt_entry = ctk.CTkEntry(
            style_frame, 
            placeholder_text="输入画面描述（可选）",
            width=300,
            corner_radius=2,
            border_width=1,
            border_color=(BORDER, BORDER_D),
        )
        self.prompt_entry.pack(anchor="w")

        # 底部按钮
        self.footer = ctk.CTkFrame(self, fg_color="transparent", height=50)
        self.footer.pack(fill="x", padx=30, pady=(0, 25))
        
        btn_frame = ctk.CTkFrame(self.footer, fg_color="transparent")
        btn_frame.pack(side="left")
        
        self.btn_cancel = make_btn(btn_frame, "取消", self.destroy, primary=False, width=100)
        self.btn_cancel.pack(side="left", padx=(0, 10))
        
        self.btn_confirm = make_btn(btn_frame, "转换", self.on_confirm, primary=True, width=140)
        self.btn_confirm.pack(side="left")

    def _update_step(self, step):
        """高亮当前步骤"""
        for i, lbl in enumerate(self.step_labels):
            if i == step:
                lbl.configure(text_color=(ACCENT, ACCENT_INVERT),
                             font=ctk.CTkFont(size=11, weight="bold"))
            else:
                lbl.configure(text_color=(TEXT_SEC, TEXT_SEC_D),
                             font=ctk.CTkFont(size=11, weight="normal"))

    def add_section_title(self, text):
        ctk.CTkLabel(
            self.content, 
            text=text, 
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=(ACCENT, ACCENT_INVERT)
        ).pack(anchor="w", pady=(2, 6))

    def map_scene_to_display(self, scene):
        mapping = {
            "portrait": "人像",
            "landscape": "风景",
            "city": "城市",
            "night": "夜景",
            "macro": "微距"
        }
        return mapping.get(scene, scene)

    def on_confirm(self):
        # 收集数据
        camera_map = {
            "智能匹配": None,
            "Sony A7M4": "sony_a7iv",
            "Canon R5": "canon_eos_r5",
            "Nikon Z7 II": "nikon_z7ii",
            "Fujifilm X-T4": "fujifilm_xt4"
        }
        
        light_map = {
            "自动推断": None,
            "明亮日光": "bright",
            "黄金时刻": "sunset",
            "室内/阴天": "cloudy",
            "夜间/暗光": "night"
        }

        self.result = {
            "scene_preset": self.scene_combo.get().split(" ")[0].lower(),
            "camera": camera_map.get(self.camera_combo.get()),
            "light_condition": light_map.get(self.light_combo.get()),
            "prompt": self.prompt_entry.get()
        }
        self.destroy()


class AIToDNGGUI:
    """AI图像转DNG图形用户界面"""

    def __init__(self):
        # 创建主窗口
        self.window = ctk.CTk()
        self.window.title("fakephoto spanner")
        self.window.geometry("1100x750")
        self.window.minsize(900, 650)
        
        # 变量初始化
        self.converter = None
        self.current_mode = "auto"
        self.input_path_var = ctk.StringVar()
        self.output_path_var = ctk.StringVar()
        self.status_var = ctk.StringVar(value="就绪")
        self.progress_var = ctk.DoubleVar(value=0.0)
        
        # 专业模式变量
        self.camera_var = ctk.StringVar(value="自动")
        self.focal_var = ctk.StringVar()
        self.aperture_var = ctk.StringVar()
        self.shutter_var = ctk.StringVar()
        self.iso_var = ctk.StringVar()
        self.ai_model_var = ctk.StringVar(value="")
        self.auto_camera_var = ctk.StringVar(value="智能匹配")
        self.auto_dof_var = ctk.StringVar(value="")
        self.auto_motion_var = ctk.StringVar(value="")
        self.auto_brightness_var = ctk.StringVar(value="")
        self.auto_maker_var = ctk.StringVar(value="自动")
        self.output_format_var = ctk.StringVar(value="JPG（仅元数据）")
        self.lens_var = ctk.StringVar()
        self.shoot_date_var = ctk.StringVar()
        self.shoot_time_var = ctk.StringVar()
        self.exposure_mode_var = ctk.StringVar(value="M - Manual")
        
        # 布局
        self.create_ui()
        self.load_config()

    def create_ui(self):
        # 主容器 - 使用Grid布局
        self.window.grid_columnconfigure(1, weight=1)
        self.window.grid_rowconfigure(0, weight=1)

        # 左侧导航栏 - 纯色深底
        self.sidebar = ctk.CTkFrame(self.window, width=200, corner_radius=0,
                                    fg_color=(BG, BG_D))
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_rowconfigure(5, weight=1)

        # Logo/标题区 — 上下排列，不重叠
        logo_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        logo_frame.grid(row=0, column=0, padx=24, pady=(28, 0), sticky="w")
        ctk.CTkLabel(
            logo_frame,
            text="fakephoto",
            font=ctk.CTkFont(size=22, weight="bold"),
            text_color=(ACCENT, ACCENT_INVERT)
        ).pack(anchor="w")
        ctk.CTkLabel(
            logo_frame,
            text="spanner",
            font=ctk.CTkFont(size=22, weight="normal"),
            text_color=(TEXT_SEC, TEXT_SEC_D)
        ).pack(anchor="w")

        ctk.CTkLabel(
            self.sidebar,
            text="v1.0.0",
            font=ctk.CTkFont(size=10),
            text_color=(TEXT_SEC, TEXT_SEC_D)
        ).grid(row=1, column=0, padx=24, pady=(0, 20), sticky="w")

        # 分隔线（用 grid 而非 pack，因为 sidebar 使用 grid 布局）
        sep = ctk.CTkFrame(self.sidebar, height=1, fg_color=(BORDER, BORDER_D))
        sep.grid(row=2, column=0, sticky="ew", padx=14, pady=(0, 8))

        # 模式选择按钮（row 从 3 开始）
        self.mode_btn_auto = self.create_sidebar_btn("自动模式", "auto")
        self.mode_btn_pro = self.create_sidebar_btn("专业模式", "manual")

        self.mode_btn_auto.grid(row=3, column=0, padx=12, pady=3, sticky="ew")
        self.mode_btn_pro.grid(row=4, column=0, padx=12, pady=3, sticky="ew")

        # Spacer
        ctk.CTkLabel(self.sidebar, text="").grid(row=5, column=0)

        # 底部 - 外观切换 + Made with care
        bottom_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        bottom_frame.grid(row=6, column=0, sticky="sew", padx=14, pady=(0, 20))
        
        self.appearance_mode_menu = ctk.CTkOptionMenu(
            bottom_frame,
            values=["Dark", "Light"],
            command=self.change_appearance_mode_event,
            corner_radius=2,
            fg_color=(CARD_LIGHT, CARD_DARK),
            button_color=(BORDER_S, BORDER_S_D),
            button_hover_color=(TEXT_DIM, TEXT_SEC),
            dropdown_fg_color=(CARD_LIGHT, CARD_DARK),
            dropdown_hover_color=(BORDER, BORDER_D),
            text_color=(ACCENT, ACCENT_INVERT),
            width=140,
        )
        self.appearance_mode_menu.pack(fill="x")
        self.appearance_mode_menu.set("Light")
        
        ctk.CTkLabel(
            bottom_frame,
            text="用心制作",
            font=ctk.CTkFont(size=9),
            text_color=(TEXT_DIM, TEXT_DIM)
        ).pack(anchor="center", pady=(10, 0))

        # 右侧主内容区
        self.main_area = ctk.CTkFrame(self.window, corner_radius=0,
                                      fg_color=(BG, MID))
        self.main_area.grid(row=0, column=1, sticky="nsew")
        self.main_area.grid_columnconfigure(0, weight=1)
        self.main_area.grid_rowconfigure(1, weight=1)

        # 顶部文件选择区
        self.create_file_section()

        # 中部设置区 (动态变化)
        self.settings_frame = ctk.CTkFrame(self.main_area, fg_color="transparent")
        self.settings_frame.grid(row=1, column=0, sticky="nsew", padx=24, pady=12)
        
        # 初始显示自动模式
        self.show_auto_mode()

        # 底部操作区
        self.create_action_section()

    def create_sidebar_btn(self, text, mode):
        is_active = (mode == self.current_mode)
        btn = ctk.CTkButton(
            self.sidebar,
            text=text,
            fg_color=(ACCENT_INVERT, MID) if is_active else "transparent",
            text_color=(ACCENT, ACCENT_INVERT) if is_active else (TEXT, TEXT_SEC),
            hover_color=(BORDER, BORDER_D),
            anchor="w",
            height=36,
            corner_radius=2,
            border_width=0,
            font=ctk.CTkFont(size=13, weight="bold" if is_active else "normal"),
            command=lambda m=mode: self.select_mode(m)
        )
        return btn

    def create_file_section(self):
        frame = ctk.CTkFrame(self.main_area, corner_radius=0,
                             fg_color=(CARD_LIGHT, CARD_DARK),
                             border_width=1,
                             border_color=(BORDER, BORDER_D))
        frame.grid(row=0, column=0, sticky="ew", padx=24, pady=(24, 0))
        frame.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(frame, text="输入文件", font=ctk.CTkFont(size=11, weight="bold"),
                     text_color=(TEXT_SEC, TEXT_SEC_D)).grid(row=0, column=0, padx=16, pady=(12, 0), sticky="w")
        
        input_row = ctk.CTkFrame(frame, fg_color="transparent")
        input_row.grid(row=1, column=0, columnspan=3, sticky="ew", padx=16, pady=(4, 12))
        input_row.grid_columnconfigure(0, weight=1)
        
        self.entry_input = ctk.CTkEntry(input_row, textvariable=self.input_path_var,
                                        placeholder_text="选择图片文件或文件夹",
                                        corner_radius=2, height=36, border_width=1,
                                        border_color=(BORDER, BORDER_D),
                                        fg_color="transparent")
        self.entry_input.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        make_btn(input_row, "浏览", self.browse_input, primary=False, width=90).grid(row=0, column=1)

        # 输出
        out_label_row = ctk.CTkFrame(frame, fg_color="transparent")
        out_label_row.grid(row=2, column=0, columnspan=3, sticky="ew", padx=16, pady=(0, 4))
        ctk.CTkLabel(out_label_row, text="输出目录", font=ctk.CTkFont(size=11, weight="bold"),
                     text_color=(TEXT_SEC, TEXT_SEC_D)).pack(anchor="w")
        
        output_row = ctk.CTkFrame(frame, fg_color="transparent")
        output_row.grid(row=3, column=0, columnspan=3, sticky="ew", padx=16, pady=(0, 12))
        output_row.grid_columnconfigure(0, weight=1)
        
        self.entry_output = ctk.CTkEntry(output_row, textvariable=self.output_path_var,
                                         placeholder_text="默认输出到 ./output",
                                         corner_radius=2, height=36, border_width=1,
                                         border_color=(BORDER, BORDER_D),
                                         fg_color="transparent")
        self.entry_output.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        make_btn(output_row, "浏览", self.browse_output, primary=False, width=90).grid(row=0, column=1)
        
        # 批量开关
        switch_row = ctk.CTkFrame(frame, fg_color="transparent")
        switch_row.grid(row=4, column=0, columnspan=3, sticky="ew", padx=16, pady=(0, 14))
        self.batch_switch = ctk.CTkSwitch(switch_row, text="批量处理",
                                          border_width=1,
                                          border_color=(BORDER, BORDER_D),
                                          progress_color=(ACCENT, ACCENT_INVERT),
                                          button_color=(BORDER_S, BORDER_S_D),
                                          button_hover_color=(TEXT_DIM, TEXT_SEC),
                                          font=ctk.CTkFont(size=12))
        self.batch_switch.pack(side="left")

    def create_action_section(self):
        frame = ctk.CTkFrame(self.main_area, fg_color="transparent")
        frame.grid(row=2, column=0, sticky="ew", padx=24, pady=(0, 24))
        
        # 进度条
        self.progressbar = ctk.CTkProgressBar(frame, height=2, corner_radius=0,
                                               fg_color=(BORDER, BORDER_D),
                                               progress_color=(ACCENT, ACCENT_INVERT),
                                               border_width=0)
        self.progressbar.pack(fill="x", pady=(0, 14))
        self.progressbar.set(0)
        
        # 上排：格式选择 + 状态
        controls = ctk.CTkFrame(frame, fg_color="transparent")
        controls.pack(fill="x")
        
        fmt_row = ctk.CTkFrame(controls, fg_color="transparent")
        fmt_row.pack(side="left")
        ctk.CTkLabel(fmt_row, text="输出格式", font=ctk.CTkFont(size=11, weight="bold"),
                     text_color=(TEXT_SEC, TEXT_SEC_D)).pack(side="left", padx=(0, 8))
        self.fmt_combo = ctk.CTkComboBox(fmt_row, variable=self.output_format_var,
                                          values=["元数据 JPG", "线性 DNG"],
                                          width=160, corner_radius=2, border_width=1,
                                          fg_color=(CARD_LIGHT, CARD_DARK),
                                          border_color=(BORDER, BORDER_D),
                                          button_color=(CARD_LIGHT, MID),
                                          button_hover_color=(BORDER, BORDER_D),
                                          dropdown_fg_color=(CARD_LIGHT, CARD_DARK),
                                          dropdown_hover_color=(BORDER, BORDER_D),
                                          dropdown_text_color=(ACCENT, ACCENT_INVERT),
                                          command=self._on_format_change)
        self.fmt_combo.pack(side="left")
        
        # 状态文本（左对齐）
        self.lbl_status = ctk.CTkLabel(controls, textvariable=self.status_var,
                                        font=ctk.CTkFont(size=12),
                                        text_color=(TEXT_SEC, TEXT_SEC_D))
        self.lbl_status.pack(side="left", padx=(20, 0))
        
        self.btn_open_dir = make_btn(controls, "打开目录", self.open_output_dir, primary=False)
        self.btn_open_dir.pack(side="right", padx=(10, 0))
        
        # 下排：醒目的导出按钮，独占一行
        btn_row = ctk.CTkFrame(frame, fg_color="transparent")
        btn_row.pack(fill="x", pady=(14, 0))
        
        # 初始化按钮文字跟随格式
        fmt_init = self.output_format_var.get()
        btn_text = "导出 JPG" if "JPG" in fmt_init else "导出 DNG"
        self.btn_convert = ctk.CTkButton(
            btn_row,
            text=btn_text,
            command=self.start_conversion,
            corner_radius=2,
            border_width=0,
            height=44,
            font=ctk.CTkFont(size=15, weight="bold"),
            fg_color=(ACCENT, ACCENT_D),
            text_color=(ACCENT_INV, ACCENT),
            hover_color=("#333333", "#CCCCCC"),
        )
        self.btn_convert.pack(fill="x")

    def select_mode(self, mode):
        self.current_mode = mode
        
        # 更新按钮样式 - 选中反色
        for btn, m in [(self.mode_btn_auto, "auto"), (self.mode_btn_pro, "manual")]:
            if m == mode:
                btn.configure(
                    fg_color=(ACCENT, ACCENT_INVERT),
                    text_color=(ACCENT_INVERT, ACCENT),
                    font=ctk.CTkFont(size=13, weight="bold"),
                )
            else:
                btn.configure(
                    fg_color="transparent",
                    text_color=(TEXT, TEXT_SEC),
                    font=ctk.CTkFont(size=13, weight="normal"),
                )
        
        # 清空设置区域
        for widget in self.settings_frame.winfo_children():
            widget.destroy()
            
        # 加载对应界面
        if mode == "auto":
            self.show_auto_mode()
        elif mode == "manual":
            self.show_pro_mode()
        else:
            self.show_auto_mode()

    def show_auto_mode(self):
        frame = ctk.CTkScrollableFrame(self.settings_frame, corner_radius=0,
                                       fg_color="transparent",
                                       scrollbar_button_hover_color=(BORDER_S, BORDER_S_D))
        frame.pack(fill="both", expand=True)
        
        # Card: Camera & Scene Settings
        card = ctk.CTkFrame(frame, corner_radius=0, border_width=1,
                            border_color=(BORDER, BORDER_D),
                            fg_color=(CARD_LIGHT, CARD_DARK))
        card.pack(fill="x", pady=(0, 12))
        
        ctk.CTkLabel(card, text="自动模式 — 智能参数",
                     font=ctk.CTkFont(size=14, weight="bold"),
                     text_color=(ACCENT, ACCENT_INVERT)).pack(anchor="w", padx=20, pady=(16, 12))
        
        def add_combo_row(parent, label, variable, options):
            row = ctk.CTkFrame(parent, fg_color="transparent")
            row.pack(fill="x", padx=20, pady=4)
            ctk.CTkLabel(row, text=label, width=100, anchor="w",
                        font=ctk.CTkFont(size=12),
                        text_color=(TEXT_SEC, TEXT_SEC_D)).pack(side="left")
            ctk.CTkComboBox(row, variable=variable, values=options,
                           width=240, corner_radius=2, border_width=1,
                           fg_color=(CARD_LIGHT, CARD_DARK),
                           border_color=(BORDER, BORDER_D),
                           button_color=(CARD_LIGHT, MID),
                           button_hover_color=(BORDER, BORDER_D),
                           dropdown_fg_color=(CARD_LIGHT, CARD_DARK),
                           dropdown_hover_color=(BORDER, BORDER_D),
                           dropdown_text_color=(ACCENT, ACCENT_INVERT),
                           font=ctk.CTkFont(size=12)).pack(side="left", fill="x", expand=True)
        
        add_combo_row(card, "相机", self.auto_camera_var, [
            "智能匹配", "Sony A7 IV", "Sony A7 III", "Sony A7R V",
            "Canon EOS R5", "Canon EOS R6", "Canon EOS R7",
            "Nikon Z 7II", "Nikon Z 6II", "Nikon Z 8",
            "Fujifilm X-T4", "Fujifilm X-H2",
            "Panasonic S1R", "Panasonic S5 II"
        ])
        add_combo_row(card, "景深逻辑", self.auto_dof_var, [
            "远景大景深", "近景浅景深", "背景强虚化",
            "人像柔焦", "全画面清晰", "微距浅景深"
        ])
        add_combo_row(card, "动态模糊", self.auto_motion_var, [
            "静止", "轻微运动", "快速运动",
            "流水丝绸", "夜景手持", "体育高速"
        ])
        add_combo_row(card, "亮度逻辑", self.auto_brightness_var, [
            "日光标准", "室内柔光", "黄金时刻",
            "阴天户外", "夜景街灯", "逆光补偿"
        ])
        add_combo_row(card, "厂商数据", self.auto_maker_var, [
            "自动", "SONY", "Canon", "NIKON", "FUJIFILM", "Panasonic"
        ])
        
        # Bottom padding
        ctk.CTkLabel(card, text="", height=8).pack()

    def show_pro_mode(self):
        frame = ctk.CTkScrollableFrame(self.settings_frame, corner_radius=0,
                                       fg_color="transparent",
                                       scrollbar_button_hover_color=(BORDER_S, BORDER_S_D))
        
        card = ctk.CTkFrame(frame, corner_radius=0, border_width=1,
                            border_color=(BORDER, BORDER_D),
                            fg_color=(CARD_LIGHT, CARD_DARK))
        card.pack(fill="x")
        
        ctk.CTkLabel(card, text="专业模式 — 手动参数",
                     font=ctk.CTkFont(size=14, weight="bold"),
                     text_color=(ACCENT, ACCENT_INVERT)).pack(anchor="w", padx=20, pady=(16, 12))
        
        frame.pack(fill="both", expand=True)
        
        ctk.CTkLabel(frame, text="专业参数设置", font=ctk.CTkFont(size=14, weight="bold"),
                     text_color=(ACCENT, ACCENT_INVERT)).pack(anchor="w", padx=20, pady=(16, 12))
        
        cam_row = ctk.CTkFrame(frame, fg_color="transparent")
        cam_row.pack(fill="x", padx=20, pady=4)
        ctk.CTkLabel(cam_row, text="相机型号", width=80, anchor="w",
                     font=ctk.CTkFont(size=12),
                     text_color=(TEXT_SEC, TEXT_SEC_D)).pack(side="left")
        ctk.CTkEntry(cam_row, textvariable=self.camera_var, placeholder_text="sony_a7iv", corner_radius=2, border_width=1, border_color=(BORDER, BORDER_D), fg_color="transparent").pack(side="left", fill="x", expand=True)
        
        lens_row = ctk.CTkFrame(frame, fg_color="transparent")
        lens_row.pack(fill="x", padx=20, pady=4)
        ctk.CTkLabel(lens_row, text="镜头型号", width=80, anchor="w",
                     font=ctk.CTkFont(size=12),
                     text_color=(TEXT_SEC, TEXT_SEC_D)).pack(side="left")
        ctk.CTkEntry(lens_row, textvariable=self.lens_var, placeholder_text="FE 24-70mm F2.8 GM", corner_radius=2, border_width=1, border_color=(BORDER, BORDER_D), fg_color="transparent").pack(side="left", fill="x", expand=True)
        
        # 镜头参数
        grid = ctk.CTkFrame(frame, fg_color="transparent")
        grid.pack(fill="x", padx=20, pady=8)
        
        self.add_grid_input(grid, 0, 0, "焦距 (mm)", self.focal_var, "50")
        self.add_grid_input(grid, 0, 1, "光圈 (f/)", self.aperture_var, "1.8")
        self.add_grid_input(grid, 1, 0, "快门 (秒)", self.shutter_var, "1/125")
        self.add_grid_input(grid, 1, 1, "ISO", self.iso_var, "100")
        
        datetime_row = ctk.CTkFrame(frame, fg_color="transparent")
        datetime_row.pack(fill="x", padx=20, pady=6)
        ctk.CTkLabel(datetime_row, text="拍摄时间", width=80, anchor="w",
                     font=ctk.CTkFont(size=12),
                     text_color=(TEXT_SEC, TEXT_SEC_D)).pack(side="left")
        ctk.CTkEntry(datetime_row, textvariable=self.shoot_date_var, placeholder_text="2024-05-20", corner_radius=2, border_width=1, border_color=(BORDER, BORDER_D), fg_color="transparent", width=160).pack(side="left", padx=(0, 10))
        ctk.CTkEntry(datetime_row, textvariable=self.shoot_time_var, placeholder_text="16:30", corner_radius=2, border_width=1, border_color=(BORDER, BORDER_D), fg_color="transparent", width=120).pack(side="left")
        
        self.add_setting_row(frame, "曝光模式", self.exposure_mode_var, ["M - 手动", "A - 光圈优先", "S - 快门优先", "P - 程序自动"])
        
        mk_frame = ctk.CTkFrame(frame, fg_color="transparent")
        mk_frame.pack(fill="x", padx=20, pady=10)
        ctk.CTkLabel(mk_frame, text="MakerNotes（十六进制）", anchor="w",
                     font=ctk.CTkFont(size=12),
                     text_color=(TEXT_SEC, TEXT_SEC_D)).pack(anchor="w")
        self.mknotes_text = ctk.CTkTextbox(mk_frame, height=120)
        self.mknotes_text.pack(fill="x")
        
        pass

    def show_interactive_mode(self):
        frame = ctk.CTkFrame(self.settings_frame, corner_radius=0,
                            fg_color=(CARD_LIGHT, CARD_DARK),
                            border_width=1,
                            border_color=(BORDER, BORDER_D))
        frame.pack(fill="both", expand=True)
        
        ctk.CTkLabel(
            frame, 
            text="交互向导模式", 
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=(ACCENT, ACCENT_INVERT)
        ).pack(pady=(40, 16))
        
        info_text = (
            "点击「开始转换」后，将弹出设置向导。\n\n"
            "在向导中可以：\n"
            "1. 确认或调整识别的场景\n"
            "2. 选择光照风格\n"
            "3. 指定偏好的相机品牌\n"
            "4. 描述创作意图\n\n"
            "适合希望有一定控制，\n"
            "但不想调节具体参数的用户。"
        )
        ctk.CTkLabel(
            frame, 
            text=info_text, 
            font=ctk.CTkFont(size=13),
            justify="left",
            text_color=(TEXT_SEC, TEXT_SEC_D)
        ).pack(padx=40)

    def add_setting_row(self, parent, label, variable, values):
        f = ctk.CTkFrame(parent, fg_color="transparent")
        f.pack(fill="x", padx=20, pady=4)
        ctk.CTkLabel(f, text=label, width=90, anchor="w",
                    font=ctk.CTkFont(size=12),
                    text_color=(TEXT_SEC, TEXT_SEC_D)).pack(side="left")
        ctk.CTkComboBox(f, variable=variable, values=values, width=200,
                       corner_radius=2, border_width=1,
                       fg_color=(CARD_LIGHT, CARD_DARK),
                       border_color=(BORDER, BORDER_D),
                       button_color=(CARD_LIGHT, MID),
                       button_hover_color=(BORDER, BORDER_D),
                       dropdown_fg_color=(CARD_LIGHT, CARD_DARK),
                       dropdown_hover_color=(BORDER, BORDER_D),
                       dropdown_text_color=(ACCENT, ACCENT_INVERT),
                       font=ctk.CTkFont(size=12)).pack(side="left", fill="x", expand=True)

    def add_grid_input(self, parent, row, col, label, variable, placeholder):
        f = ctk.CTkFrame(parent, fg_color="transparent")
        f.grid(row=row, column=col, sticky="ew", padx=4, pady=4)
        parent.grid_columnconfigure(col, weight=1)
        ctk.CTkLabel(f, text=label, font=ctk.CTkFont(size=11),
                    text_color=(TEXT_SEC, TEXT_SEC_D)).pack(anchor="w")
        ctk.CTkEntry(f, textvariable=variable, placeholder_text=placeholder,
                    corner_radius=2, border_width=1,
                    border_color=(BORDER, BORDER_D),
                    fg_color="transparent").pack(fill="x")

    def browse_input(self):
        from tkinter import filedialog
        path = filedialog.askopenfilename(filetypes=[("Images", "*.jpg *.png *.webp *.tiff")])
        if path:
            self.input_path_var.set(path)
            self.batch_switch.deselect()

    def browse_output(self):
        from tkinter import filedialog
        path = filedialog.askdirectory()
        if path:
            self.output_path_var.set(path)

    def change_appearance_mode_event(self, new_appearance_mode: str):
        ctk.set_appearance_mode(new_appearance_mode)

    def load_config(self):
        # 简单加载配置，实际可扩展
        pass

    def _on_format_change(self, choice):
        """格式切换时更新按钮文字"""
        if "JPG" in choice:
            self.btn_convert.configure(text="导出 JPG")
        else:
            self.btn_convert.configure(text="导出 DNG")

    def start_conversion(self):
        input_path = self.input_path_var.get()
        if not input_path:
            self.status_var.set("[错误] 请先选择输入文件")
            return
            
        output_path = self.output_path_var.get()
        
        user_params = {}
        if self.current_mode == "manual":
            user_params = self.collect_pro_params()
        else:
            user_params = self.collect_auto_params()
        fmt = self.output_format_var.get()
        if "JPG" in fmt or "jpg" in fmt:
            mode_to_pass = "metadata_only"
        else:
            mode_to_pass = "auto"

        # 锁定UI
        self.btn_convert.configure(state="disabled", text="转换中...")
        self.progressbar.set(0)
        self.status_var.set("正在转换...")
        
        # 后台运行
        threading.Thread(target=self.run_process, args=(input_path, output_path, mode_to_pass, user_params)).start()

    def collect_pro_params(self):
        p = {}
        cam_text = self.camera_var.get().strip()
        if cam_text:
            make = None
            for brand in ["SONY", "Canon", "NIKON", "FUJIFILM", "Panasonic", "Leica"]:
                if cam_text.lower().startswith(brand.lower()):
                    make = brand
                    break
            p["camera"] = {
                "make": make or "",
                "model": cam_text,
                "metadata_template": {"software": cam_text}
            }
        if self.focal_var.get(): p["focal_length"] = float(self.focal_var.get())
        if self.aperture_var.get(): p["aperture"] = float(self.aperture_var.get())
        if self.shutter_var.get(): 
            try:
                s = self.shutter_var.get()
                p["shutter_speed"] = float(s.split("/")[0])/float(s.split("/")[1]) if "/" in s else float(s)
            except: pass
        if self.iso_var.get(): p["iso"] = int(self.iso_var.get())
        if self.lens_var.get(): p["lens_model"] = self.lens_var.get()
        if self.shoot_date_var.get(): p["shoot_date"] = self.shoot_date_var.get()
        if self.shoot_time_var.get(): p["shoot_time"] = self.shoot_time_var.get()
        if self.exposure_mode_var.get(): p["exposure_mode"] = self.exposure_mode_var.get()
        try:
            txt = self.mknotes_text.get("1.0", "end").strip()
            if txt:
                p["maker_notes_paste"] = txt
        except: pass
        return p

    def collect_auto_params(self):
        p = {}
        cam_map = {
            "Sony A7 IV": "sony_a7iv",
            "Sony A7 III": "sony_a7iii",
            "Sony A7R V": "sony_a7rv",
            "Canon EOS R5": "canon_eos_r5",
            "Canon EOS R6": "canon_eos_r6",
            "Canon EOS R7": "canon_eos_r7",
            "Nikon Z 7II": "nikon_z7ii",
            "Nikon Z 6II": "nikon_z6ii",
            "Nikon Z 8": "nikon_z8",
            "Fujifilm X-T4": "fujifilm_x_t4",
            "Fujifilm X-H2": "fujifilm_x_h2",
            "Panasonic S1R": "panasonic_s1r",
            "Panasonic S5 II": "panasonic_s5ii"
        }
        val = self.auto_camera_var.get()
        if val in cam_map: p["camera"] = cam_map[val]
        dof_map = {
            "远景大景深": {"focal_length": 24, "aperture": 8.0},
            "近景浅景深": {"focal_length": 85, "aperture": 1.8},
            "背景强虚化": {"focal_length": 135, "aperture": 2.0},
            "人像柔焦": {"focal_length": 85, "aperture": 2.2},
            "风景全清晰": {"focal_length": 35, "aperture": 11.0},
            "微距浅景深": {"focal_length": 100, "aperture": 2.8}
        }
        val = self.auto_dof_var.get()
        if val in dof_map: p.update(dof_map[val])
        bri_map = {
            "日光标准": {"aperture": 8.0, "shutter_speed": 1/250, "iso": 100, "white_balance": 5200},
            "室内柔光": {"aperture": 2.8, "shutter_speed": 1/125, "iso": 800, "white_balance": 3200},
            "黄金时刻": {"aperture": 4.0, "shutter_speed": 1/250, "iso": 200, "white_balance": 4500},
            "阴天户外": {"aperture": 5.6, "shutter_speed": 1/250, "iso": 400, "white_balance": 6000},
            "夜景街灯": {"aperture": 1.8, "shutter_speed": 1/60, "iso": 1600, "white_balance": 2800},
            "逆光补偿": {"aperture": 4.0, "shutter_speed": 1/500, "iso": 200, "white_balance": 5200}
        }
        val = self.auto_brightness_var.get()
        if val in bri_map: p.update(bri_map[val])
        mot_map = {
            "静止": 1/125,
            "轻微运动": 1/250,
            "快速运动": 1/1000,
            "流水丝绸": 1/4,
            "夜景手持": 1/60,
            "体育高速": 1/2000
        }
        val = self.auto_motion_var.get()
        if val in mot_map: p["shutter_speed"] = mot_map[val]
        brand_default_cam = {
            "SONY": "sony_a7iv",
            "Canon": "canon_eos_r5",
            "NIKON": "nikon_z7ii",
            "FUJIFILM": "fujifilm_x_t4",
            "Panasonic": "panasonic_s1r"
        }
        val = self.auto_maker_var.get()
        if val in brand_default_cam and "camera" not in p:
            p["camera"] = brand_default_cam[val]
        return p

    def run_process(self, input_path, output_path, mode, params):
        try:
            converter = AIToDNGConverter()
            self.progressbar.set(0.2)
            fmt = self.output_format_var.get()
            if fmt.startswith("JPG"):
                converter.config['output_format'] = 'metadata_only'
            else:
                converter.config['output_format'] = 'linear_dng'
            
            # 使用 convert_image 方法的正确参数名 user_params 而不是 params
            # 检查 converter.py 的 convert_image 定义:
            # def convert_image(self, input_path, output_path=None, mode="auto", user_params=None, save_metadata=True)

            if self.batch_switch.get() and os.path.isdir(input_path):
                files = [os.path.join(input_path, f) for f in os.listdir(input_path) if f.lower().endswith(('.jpg', '.jpeg', '.png', '.tif', '.tiff', '.webp'))]
                total = len(files)
                for i, f in enumerate(files):
                    out_file = None
                    if output_path and os.path.isdir(output_path):
                        base_name = os.path.splitext(os.path.basename(f))[0]
                        if fmt.startswith("JPG"):
                            out_file = os.path.join(output_path, f"{base_name}_meta.jpg")
                        else:
                            out_file = os.path.join(output_path, f"{base_name}.dng")
                    res = converter.convert_image(input_path=f, output_path=out_file, mode=mode, user_params=params, save_metadata=False)
                    self.progressbar.set(0.2 + 0.8 * (i+1)/max(total, 1))
                    self.status_var.set(f"处理中: {i+1}/{total}")
                self.status_var.set(f"✅ 完成! 输出目录: {output_path or converter.config.get('output_directory','output')}")
            else:
                # 单个
                final_output_path = None
                if output_path:
                    if os.path.isdir(output_path):
                        base_name = os.path.splitext(os.path.basename(input_path))[0]
                        if self.output_format_var.get().startswith("JPG"):
                            final_output_path = os.path.join(output_path, f"{base_name}_meta.jpg")
                        else:
                            final_output_path = os.path.join(output_path, f"{base_name}.dng")
                    else:
                        final_output_path = output_path

                res = converter.convert_image(input_path=input_path, output_path=final_output_path, mode=mode, user_params=params, save_metadata=False)
                self.progressbar.set(1.0)
                if res['success']:
                    self.status_var.set(f"✅ 成功! 保存至: {res['output_path']}")
                else:
                    self.status_var.set(f"❌ 失败: {res.get('error')}")
                    
        except Exception as e:
            import traceback
            traceback.print_exc()
            self.status_var.set(f"❌ 错误: {str(e)}")
            print(e)
        finally:
            self.btn_convert.configure(state="normal", text="开始转换")

    def run(self):
        self.window.mainloop()

    def open_output_dir(self):
        try:
            path = self.output_path_var.get()
            if path and os.path.isdir(path):
                os.startfile(path)
                return
            if path and os.path.isfile(path):
                os.startfile(os.path.dirname(path))
                return
            default_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
            os.makedirs(default_dir, exist_ok=True)
            os.startfile(default_dir)
        except Exception:
            pass

if __name__ == "__main__":
    app = AIToDNGGUI()
    app.run()
