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

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    import customtkinter as ctk
    from PIL import Image, ImageTk
except ImportError as e:
    print(f"GUI依赖缺失: {e}")
    print("请运行: pip install -r requirements_gui.txt")
    sys.exit(1)

from src.main.converter import AIToDNGConverter

# 设置外观模式和默认颜色主题
ctk.set_appearance_mode("System")  # Modes: "System" (standard), "Dark", "Light"
ctk.set_default_color_theme("dark-blue")

class WizardDialog(ctk.CTkToplevel):
    """交互模式向导对话框"""
    def __init__(self, parent, image_path, converter):
        super().__init__(parent)
        self.title("交互模式向导")
        self.geometry("500x600")
        self.resizable(False, False)
        self.attributes("-topmost", True)
        
        self.parent = parent
        self.image_path = image_path
        self.converter = converter
        self.result = None
        
        # 分析图像
        self.analysis = self.converter.analyze_image(image_path)
        
        # 界面布局
        self.create_widgets()
        
    def create_widgets(self):
        # 标题
        self.header = ctk.CTkFrame(self, height=60, corner_radius=0, fg_color="transparent")
        self.header.pack(fill="x", padx=20, pady=20)
        
        ctk.CTkLabel(
            self.header, 
            text="✨ 智能参数配置向导", 
            font=ctk.CTkFont(size=20, weight="bold")
        ).pack(anchor="w")
        
        ctk.CTkLabel(
            self.header, 
            text=f"正在为 {os.path.basename(self.image_path)} 生成参数", 
            font=ctk.CTkFont(size=12),
            text_color="gray"
        ).pack(anchor="w")

        # 内容区域
        self.content = ctk.CTkScrollableFrame(self, corner_radius=15)
        self.content.pack(fill="both", expand=True, padx=20, pady=(0, 20))
        
        # 1. 场景识别
        self.add_section_title("1. 场景识别")
        detected_scenes = self.analysis.get('detected_scenes', ['general'])
        self.scene_var = ctk.StringVar(value=detected_scenes[0] if detected_scenes else "general")
        
        scenes_frame = ctk.CTkFrame(self.content, fg_color="transparent")
        scenes_frame.pack(fill="x", pady=5)
        
        scenes = ["Portrait (人像)", "Landscape (风景)", "City (城市)", "Night (夜景)", "Macro (微距)"]
        scene_values = ["portrait", "landscape", "city", "night", "macro"]
        
        self.scene_combo = ctk.CTkComboBox(
            scenes_frame, 
            values=scenes,
            variable=self.scene_var,
            width=300,
            corner_radius=10
        )
        self.scene_combo.pack(anchor="w")
        self.scene_combo.set(self.map_scene_to_display(self.scene_var.get()))

        # 2. 光照条件
        self.add_section_title("2. 光照条件")
        light_frame = ctk.CTkFrame(self.content, fg_color="transparent")
        light_frame.pack(fill="x", pady=5)
        
        self.light_var = ctk.StringVar(value="auto")
        lights = ["自动推断", "明亮日光", "黄金时刻", "室内/阴天", "夜间/暗光"]
        light_values = ["auto", "bright", "sunset", "cloudy", "night"]
        
        self.light_combo = ctk.CTkComboBox(
            light_frame,
            values=lights,
            width=300,
            corner_radius=10
        )
        self.light_combo.pack(anchor="w")
        self.light_combo.set("自动推断")

        # 3. 相机偏好
        self.add_section_title("3. 相机偏好")
        camera_frame = ctk.CTkFrame(self.content, fg_color="transparent")
        camera_frame.pack(fill="x", pady=5)
        
        self.camera_combo = ctk.CTkComboBox(
            camera_frame,
            values=["智能匹配", "Sony A7M4", "Canon R5", "Nikon Z7 II", "Fujifilm X-T4"],
            width=300,
            corner_radius=10
        )
        self.camera_combo.pack(anchor="w")
        self.camera_combo.set("智能匹配")

        # 4. 创作风格 (AI)
        self.add_section_title("4. 创作意图")
        style_frame = ctk.CTkFrame(self.content, fg_color="transparent")
        style_frame.pack(fill="x", pady=5)
        
        self.prompt_entry = ctk.CTkEntry(
            style_frame, 
            placeholder_text="输入简单的画面描述 (可选)",
            width=300,
            corner_radius=10
        )
        self.prompt_entry.pack(anchor="w")

        # 底部按钮
        self.footer = ctk.CTkFrame(self, height=80, fg_color="transparent")
        self.footer.pack(fill="x", padx=20, pady=20)
        
        self.btn_confirm = ctk.CTkButton(
            self.footer,
            text="开始转换",
            font=ctk.CTkFont(size=16, weight="bold"),
            height=45,
            corner_radius=22,
            command=self.on_confirm
        )
        self.btn_confirm.pack(fill="x")

    def add_section_title(self, text):
        ctk.CTkLabel(
            self.content, 
            text=text, 
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=("gray20", "gray80")
        ).pack(anchor="w", pady=(15, 5))

    def map_scene_to_display(self, scene):
        mapping = {
            "portrait": "Portrait (人像)",
            "landscape": "Landscape (风景)",
            "city": "City (城市)",
            "night": "Night (夜景)",
            "macro": "Macro (微距)"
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
        self.status_var = ctk.StringVar(value="Ready")
        self.progress_var = ctk.DoubleVar(value=0.0)
        
        # 专业模式变量
        self.camera_var = ctk.StringVar(value="Auto")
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

        # 左侧导航栏
        self.sidebar = ctk.CTkFrame(self.window, width=220, corner_radius=0)
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_rowconfigure(4, weight=1)

        # Logo/标题区
        self.logo_label = ctk.CTkLabel(
            self.sidebar, 
            text="fakephoto spanner", 
            font=ctk.CTkFont(size=24, weight="bold")
        )
        self.logo_label.grid(row=0, column=0, padx=20, pady=(20, 10))
        
        ctk.CTkLabel(
            self.sidebar,
            text="v1.0.0",
            font=ctk.CTkFont(size=12),
            text_color="gray"
        ).grid(row=1, column=0, padx=20, pady=(0, 20))

        # 模式选择按钮
        self.mode_btn_auto = self.create_sidebar_btn("✨ 自动模式", "auto", 2)
        self.mode_btn_pro = self.create_sidebar_btn("🛠️ 专业模式", "manual", 3)

        # 重新布局sidebar按钮
        self.mode_btn_auto.grid(row=2, column=0, padx=20, pady=10, sticky="ew")
        self.mode_btn_pro.grid(row=3, column=0, padx=20, pady=10, sticky="ew")

        # 底部外观模式
        self.appearance_mode_menu = ctk.CTkOptionMenu(
            self.sidebar, 
            values=["System", "Light", "Dark"],
            command=self.change_appearance_mode_event,
            corner_radius=10
        )
        self.appearance_mode_menu.grid(row=6, column=0, padx=20, pady=20, sticky="s")

        # 右侧主内容区
        self.main_area = ctk.CTkFrame(self.window, corner_radius=24, fg_color=("gray94", "gray13"))
        self.main_area.grid(row=0, column=1, sticky="nsew", padx=20, pady=20)
        self.main_area.grid_columnconfigure(0, weight=1)
        self.main_area.grid_rowconfigure(1, weight=1)

        # 顶部文件选择区
        self.create_file_section()

        # 中部设置区 (动态变化)
        self.settings_frame = ctk.CTkFrame(self.main_area, fg_color="transparent")
        self.settings_frame.grid(row=1, column=0, sticky="nsew", padx=20, pady=10)
        
        # 初始显示自动模式
        self.show_auto_mode()

        # 底部操作区
        self.create_action_section()

    def create_sidebar_btn(self, text, mode, row):
        btn = ctk.CTkButton(
            self.sidebar,
            text=text,
            fg_color="transparent",
            text_color=("gray10", "gray90"),
            hover_color=("gray75", "gray25"),
            anchor="w",
            height=40,
            corner_radius=10,
            command=lambda m=mode: self.select_mode(m)
        )
        return btn

    def create_file_section(self):
        frame = ctk.CTkFrame(self.main_area, corner_radius=18, fg_color=("white", "gray15"))
        frame.grid(row=0, column=0, sticky="ew", padx=20, pady=20)
        frame.grid_columnconfigure(1, weight=1)

        # 输入
        ctk.CTkLabel(frame, text="输入:", font=ctk.CTkFont(weight="bold")).grid(row=0, column=0, padx=15, pady=15)
        self.entry_input = ctk.CTkEntry(frame, textvariable=self.input_path_var, placeholder_text="选择图片文件或文件夹", corner_radius=12, height=38)
        self.entry_input.grid(row=0, column=1, sticky="ew", padx=5)
        ctk.CTkButton(frame, text="浏览", width=92, corner_radius=12, height=38, command=self.browse_input).grid(row=0, column=2, padx=15)

        # 输出
        ctk.CTkLabel(frame, text="输出:", font=ctk.CTkFont(weight="bold")).grid(row=1, column=0, padx=15, pady=(0, 15))
        self.entry_output = ctk.CTkEntry(frame, textvariable=self.output_path_var, placeholder_text="默认输出到 ./output", corner_radius=12, height=38)
        self.entry_output.grid(row=1, column=1, sticky="ew", padx=5, pady=(0, 15))
        ctk.CTkButton(frame, text="浏览", width=92, corner_radius=12, height=38, command=self.browse_output).grid(row=1, column=2, padx=15, pady=(0, 15))
        
        # 批量开关
        self.batch_switch = ctk.CTkSwitch(frame, text="批量处理文件夹")
        self.batch_switch.grid(row=2, column=1, sticky="w", padx=5, pady=(0, 15))
        hint = "摄影图像比例一般为3:2或2:3，且像素一般不低于4000 x 6000，请注意上传的图像大小"
        ctk.CTkLabel(frame, text=hint, text_color="gray").grid(row=3, column=0, columnspan=3, padx=15, pady=(0, 10), sticky="w")

    def create_action_section(self):
        frame = ctk.CTkFrame(self.main_area, height=80, corner_radius=18, fg_color="transparent")
        frame.grid(row=2, column=0, sticky="ew", padx=20, pady=20)
        
        # 进度条
        self.progressbar = ctk.CTkProgressBar(frame, height=16, corner_radius=10)
        self.progressbar.pack(fill="x", pady=(0, 10))
        self.progressbar.set(0)
        
        fmt_row = ctk.CTkFrame(frame, fg_color="transparent")
        fmt_row.pack(fill="x", pady=(0, 10))
        ctk.CTkLabel(fmt_row, text="输出格式:", width=80, anchor="w").pack(side="left")
        ctk.CTkComboBox(fmt_row, variable=self.output_format_var, values=["JPG（仅元数据）", "DNG（线性）"], width=200, corner_radius=10).pack(side="left")
        
        # 状态文本
        self.lbl_status = ctk.CTkLabel(frame, textvariable=self.status_var, text_color="gray")
        self.lbl_status.pack(side="left", padx=5)
        self.btn_open_dir = ctk.CTkButton(frame, text="打开目录", width=100, corner_radius=12, command=self.open_output_dir)
        self.btn_open_dir.pack(side="left", padx=10)
        
        # 转换按钮
        self.btn_convert = ctk.CTkButton(
            frame, 
            text="开始注入", 
            font=ctk.CTkFont(size=16, weight="bold"),
            height=46,
            width=200,
            corner_radius=24,
            command=self.start_conversion
        )
        self.btn_convert.pack(side="right")

    def select_mode(self, mode):
        self.current_mode = mode
        
        # 更新按钮样式
        for btn, m in [(self.mode_btn_auto, "auto"), (self.mode_btn_pro, "manual")]:
            if m == mode:
                btn.configure(fg_color=("gray85", "gray25"))
            else:
                btn.configure(fg_color="transparent")
        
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
        frame = ctk.CTkScrollableFrame(self.settings_frame, corner_radius=15, fg_color=("white", "gray15"))
        frame.pack(fill="both", expand=True)
        ctk.CTkLabel(frame, text="✨ 普通模式选项", font=ctk.CTkFont(size=18, weight="bold")).pack(pady=20, anchor="w", padx=20)
        dev = ctk.CTkFrame(frame, fg_color="transparent")
        dev.pack(fill="x", padx=20, pady=5)
        ctk.CTkLabel(dev, text="摄影设备:", width=80, anchor="w").pack(side="left")
        ctk.CTkComboBox(dev, variable=self.auto_camera_var, values=[
            "智能匹配",
            "Sony A7 IV",
            "Sony A7 III",
            "Sony A7R V",
            "Canon EOS R5",
            "Canon EOS R6",
            "Canon EOS R7",
            "Nikon Z 7II",
            "Nikon Z 6II",
            "Nikon Z 8",
            "Fujifilm X-T4",
            "Fujifilm X-H2",
            "Panasonic S1R",
            "Panasonic S5 II"
        ], width=240, corner_radius=10).pack(side="left", fill="x", expand=True)
        dof = ctk.CTkFrame(frame, fg_color="transparent")
        dof.pack(fill="x", padx=20, pady=5)
        ctk.CTkLabel(dof, text="景深逻辑:", width=80, anchor="w").pack(side="left")
        ctk.CTkComboBox(dof, variable=self.auto_dof_var, values=[
            "远景大景深",
            "近景浅景深",
            "背景强虚化",
            "人像柔焦",
            "风景全清晰",
            "微距浅景深"
        ], width=240, corner_radius=10).pack(side="left", fill="x", expand=True)
        mot = ctk.CTkFrame(frame, fg_color="transparent")
        mot.pack(fill="x", padx=20, pady=5)
        ctk.CTkLabel(mot, text="动态模糊:", width=80, anchor="w").pack(side="left")
        ctk.CTkComboBox(mot, variable=self.auto_motion_var, values=[
            "静止",
            "轻微运动",
            "快速运动",
            "流水丝绸",
            "夜景手持",
            "体育高速"
        ], width=240, corner_radius=10).pack(side="left", fill="x", expand=True)
        bri = ctk.CTkFrame(frame, fg_color="transparent")
        bri.pack(fill="x", padx=20, pady=5)
        ctk.CTkLabel(bri, text="亮度逻辑:", width=80, anchor="w").pack(side="left")
        ctk.CTkComboBox(bri, variable=self.auto_brightness_var, values=[
            "日光标准",
            "室内柔光",
            "黄金时刻",
            "阴天户外",
            "夜景街灯",
            "逆光补偿"
        ], width=240, corner_radius=10).pack(side="left", fill="x", expand=True)
        mk = ctk.CTkFrame(frame, fg_color="transparent")
        mk.pack(fill="x", padx=20, pady=5)
        ctk.CTkLabel(mk, text="厂商私有数据:", width=100, anchor="w").pack(side="left")
        ctk.CTkComboBox(mk, variable=self.auto_maker_var, values=[
            "自动",
            "SONY",
            "Canon",
            "NIKON",
            "FUJIFILM",
            "Panasonic"
        ], width=240, corner_radius=10).pack(side="left", fill="x", expand=True)

    def show_pro_mode(self):
        frame = ctk.CTkScrollableFrame(self.settings_frame, corner_radius=15, fg_color=("white", "gray15"))
        frame.pack(fill="both", expand=True)
        
        ctk.CTkLabel(frame, text="🛠️ 专业参数设置", font=ctk.CTkFont(size=18, weight="bold")).pack(pady=20, anchor="w", padx=20)
        
        cam_row = ctk.CTkFrame(frame, fg_color="透明" if False else "transparent")
        cam_row.pack(fill="x", padx=20, pady=5)
        ctk.CTkLabel(cam_row, text="相机型号:", width=80, anchor="w").pack(side="left")
        ctk.CTkEntry(cam_row, textvariable=self.camera_var, placeholder_text="Sony ILCE-7M3 (A7M3)", corner_radius=10).pack(side="left", fill="x", expand=True)
        
        lens_row = ctk.CTkFrame(frame, fg_color="transparent")
        lens_row.pack(fill="x", padx=20, pady=5)
        ctk.CTkLabel(lens_row, text="镜头型号:", width=80, anchor="w").pack(side="left")
        ctk.CTkEntry(lens_row, textvariable=self.lens_var, placeholder_text="Sony FE 24-70mm f/2.8 GM", corner_radius=10).pack(side="left", fill="x", expand=True)
        
        # 镜头参数
        grid = ctk.CTkFrame(frame, fg_color="transparent")
        grid.pack(fill="x", padx=20, pady=10)
        
        self.add_grid_input(grid, 0, 0, "焦距 (mm):", self.focal_var, "50")
        self.add_grid_input(grid, 0, 1, "光圈 (f/):", self.aperture_var, "1.8")
        self.add_grid_input(grid, 1, 0, "快门 (s):", self.shutter_var, "1/125")
        self.add_grid_input(grid, 1, 1, "ISO:", self.iso_var, "100")
        
        datetime_row = ctk.CTkFrame(frame, fg_color="transparent")
        datetime_row.pack(fill="x", padx=20, pady=10)
        ctk.CTkLabel(datetime_row, text="拍摄时间:", width=80, anchor="w").pack(side="left")
        ctk.CTkEntry(datetime_row, textvariable=self.shoot_date_var, placeholder_text="2024-05-20", corner_radius=10, width=160).pack(side="left", padx=(0, 10))
        ctk.CTkEntry(datetime_row, textvariable=self.shoot_time_var, placeholder_text="16:30", corner_radius=10, width=120).pack(side="left")
        
        self.add_setting_row(frame, "曝光模式:", self.exposure_mode_var, ["M - Manual", "A - Aperture Priority", "S - Shutter Priority", "P - Program"])
        
        mk_frame = ctk.CTkFrame(frame, fg_color="transparent")
        mk_frame.pack(fill="x", padx=20, pady=10)
        ctk.CTkLabel(mk_frame, text="粘贴MakerNotes（十六进制）:", anchor="w").pack(anchor="w")
        self.mknotes_text = ctk.CTkTextbox(mk_frame, height=120)
        self.mknotes_text.pack(fill="x")
        
        pass

    def show_interactive_mode(self):
        frame = ctk.CTkFrame(self.settings_frame, corner_radius=15, fg_color=("white", "gray15"))
        frame.pack(fill="both", expand=True)
        
        ctk.CTkLabel(
            frame, 
            text="🧙 交互向导模式", 
            font=ctk.CTkFont(size=20, weight="bold")
        ).pack(pady=(40, 20))
        
        info_text = (
            "点击「开始转换」后，将弹出设置向导。\n\n"
            "您可以在向导中：\n"
            "1. 确认或修改AI识别的场景\n"
            "2. 选择光照风格\n"
            "3. 指定偏好的相机品牌\n"
            "4. 注入创作意图\n\n"
            "适合希望对结果有一定控制，但不想调节具体参数的用户。"
        )
        ctk.CTkLabel(
            frame, 
            text=info_text, 
            font=ctk.CTkFont(size=14),
            justify="left",
            text_color="gray"
        ).pack(padx=40)

    def add_setting_row(self, parent, label, variable, values):
        f = ctk.CTkFrame(parent, fg_color="transparent")
        f.pack(fill="x", padx=20, pady=5)
        ctk.CTkLabel(f, text=label, width=80, anchor="w").pack(side="left")
        ctk.CTkComboBox(f, variable=variable, values=values, width=200, corner_radius=10).pack(side="left", fill="x", expand=True)

    def add_grid_input(self, parent, row, col, label, variable, placeholder):
        f = ctk.CTkFrame(parent, fg_color="transparent")
        f.grid(row=row, column=col, sticky="ew", padx=5, pady=5)
        parent.grid_columnconfigure(col, weight=1)
        ctk.CTkLabel(f, text=label).pack(anchor="w")
        ctk.CTkEntry(f, textvariable=variable, placeholder_text=placeholder, corner_radius=10).pack(fill="x")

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

    def start_conversion(self):
        input_path = self.input_path_var.get()
        if not input_path:
            self.status_var.set("❌ 请先选择输入文件")
            return
            
        output_path = self.output_path_var.get()
        
        user_params = {}
        if self.current_mode == "manual":
            user_params = self.collect_pro_params()
        else:
            user_params = self.collect_auto_params()
        fmt = self.output_format_var.get()
        if fmt.startswith("JPG"):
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
