"""
ADC 0-4095 ↔ 自定义电压范围 转换器
支持两种模式：
  1. 分压电阻模式：通过R1/R2计算分压比
  2. 手动设定模式：直接指定目标电压范围
"""

import sys
import os
import tkinter as tk
from tkinter import ttk

try:
    from PIL import Image, ImageTk
    HAS_PIL = True
except ImportError:
    HAS_PIL = False


def resource_path(relative_path):
    """获取资源文件的绝对路径，兼容 PyInstaller 打包"""
    if hasattr(sys, '_MEIPASS'):
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), relative_path)


class ADCConverter:
    MAX_ADC = 4095
    UNIT_MULTIPLIER = {"Ω": 1, "kΩ": 1000, "MΩ": 1_000_000}

    def __init__(self, root):
        root.title("A2V-ADC电压转换")
        root.resizable(False, False)
        root.configure(bg="#f0f0f0")

        # ===== 主容器：左右两列 =====
        container = ttk.Frame(root, padding=20)
        container.pack()

        left_frame = ttk.Frame(container)
        left_frame.pack(side="left", fill="both", expand=True)

        right_frame = ttk.Frame(container)
        right_frame.pack(side="right", fill="both", expand=True, padx=(15, 0))

        # ========== 模式选择 ==========
        self.mode_var = tk.StringVar(value="resistor")
        mode_frame = ttk.Frame(left_frame)
        mode_frame.grid(row=0, column=0, columnspan=3, sticky="ew", pady=(0, 8))

        ttk.Label(mode_frame, text="模式:", font=("Microsoft YaHei", 10, "bold")).pack(side="left")
        ttk.Radiobutton(mode_frame, text="分压电阻", variable=self.mode_var, value="resistor",
                        command=self._on_mode_change).pack(side="left", padx=(10, 5))
        ttk.Radiobutton(mode_frame, text="手动设定", variable=self.mode_var, value="manual",
                        command=self._on_mode_change).pack(side="left", padx=5)
        ttk.Label(mode_frame, text="V1.0.0", font=("Consolas", 9), foreground="#999").pack(side="right")

        # ========== ADC引脚电压范围（始终显示） ==========
        self.adc_range_frame = ttk.LabelFrame(left_frame, text="ADC引脚电压范围", padding=10)
        self.adc_range_frame.grid(row=1, column=0, columnspan=3, sticky="ew", pady=(0, 10))

        ttk.Label(self.adc_range_frame, text="最小值 (V):", font=("Microsoft YaHei", 10)).pack(side="left")
        self.adc_vmin_var = tk.StringVar(value="0.0")
        adc_vmin_entry = ttk.Entry(self.adc_range_frame, textvariable=self.adc_vmin_var, width=8, font=("Consolas", 12))
        adc_vmin_entry.pack(side="left", padx=(5, 15))
        adc_vmin_entry.bind("<KeyRelease>", lambda _: self._recalculate())
        adc_vmin_entry.bind("<FocusOut>", lambda _: self._recalculate())

        ttk.Label(self.adc_range_frame, text="最大值 (V):", font=("Microsoft YaHei", 10)).pack(side="left")
        self.adc_vmax_var = tk.StringVar(value="2.5")
        adc_vmax_entry = ttk.Entry(self.adc_range_frame, textvariable=self.adc_vmax_var, width=8, font=("Consolas", 12))
        adc_vmax_entry.pack(side="left", padx=(5, 0))
        adc_vmax_entry.bind("<KeyRelease>", lambda _: self._recalculate())
        adc_vmax_entry.bind("<FocusOut>", lambda _: self._recalculate())

        # ========== 分压电阻区域（仅分压模式显示） ==========
        self.divider_frame = ttk.LabelFrame(left_frame, text="分压电阻参数", padding=10)
        self.divider_frame.grid(row=2, column=0, columnspan=3, sticky="ew", pady=(0, 10))

        ttk.Label(self.divider_frame, text="R1:", font=("Microsoft YaHei", 10)).pack(side="left")
        self.r1_var = tk.StringVar(value="10")
        r1_entry = ttk.Entry(self.divider_frame, textvariable=self.r1_var, width=8, font=("Consolas", 12))
        r1_entry.pack(side="left", padx=(5, 2))
        r1_entry.bind("<KeyRelease>", lambda _: self._recalculate())
        r1_entry.bind("<FocusOut>", lambda _: self._recalculate())

        self.r1_unit_var = tk.StringVar(value="kΩ")
        r1_unit = ttk.Combobox(self.divider_frame, textvariable=self.r1_unit_var, width=4,
                               values=["Ω", "kΩ", "MΩ"], state="readonly", font=("Consolas", 11))
        r1_unit.pack(side="left", padx=(0, 15))
        r1_unit.bind("<<ComboboxSelected>>", lambda _: self._recalculate())

        ttk.Label(self.divider_frame, text="R2:", font=("Microsoft YaHei", 10)).pack(side="left")
        self.r2_var = tk.StringVar(value="10")
        r2_entry = ttk.Entry(self.divider_frame, textvariable=self.r2_var, width=8, font=("Consolas", 12))
        r2_entry.pack(side="left", padx=(5, 2))
        r2_entry.bind("<KeyRelease>", lambda _: self._recalculate())
        r2_entry.bind("<FocusOut>", lambda _: self._recalculate())

        self.r2_unit_var = tk.StringVar(value="kΩ")
        r2_unit = ttk.Combobox(self.divider_frame, textvariable=self.r2_unit_var, width=4,
                               values=["Ω", "kΩ", "MΩ"], state="readonly", font=("Consolas", 11))
        r2_unit.pack(side="left", padx=(0, 15))
        r2_unit.bind("<<ComboboxSelected>>", lambda _: self._recalculate())

        self.ratio_var = tk.StringVar(value="分压比: 0.5000")
        ttk.Label(self.divider_frame, textvariable=self.ratio_var, font=("Microsoft YaHei", 9), foreground="#666").pack(side="left")

        # ========== 手动设定目标电压范围（仅手动模式显示） ==========
        self.manual_frame = ttk.LabelFrame(left_frame, text="手动设定目标电压范围", padding=10)
        # 初始不显示，在 _on_mode_change 中控制

        ttk.Label(self.manual_frame, text="目标最小值 (V):", font=("Microsoft YaHei", 10)).pack(side="left")
        self.target_vmin_var = tk.StringVar(value="0.0")
        target_vmin_entry = ttk.Entry(self.manual_frame, textvariable=self.target_vmin_var, width=8, font=("Consolas", 12))
        target_vmin_entry.pack(side="left", padx=(5, 15))
        target_vmin_entry.bind("<KeyRelease>", lambda _: self._recalculate())
        target_vmin_entry.bind("<FocusOut>", lambda _: self._recalculate())

        ttk.Label(self.manual_frame, text="目标最大值 (V):", font=("Microsoft YaHei", 10)).pack(side="left")
        self.target_vmax_var = tk.StringVar(value="50.0")
        target_vmax_entry = ttk.Entry(self.manual_frame, textvariable=self.target_vmax_var, width=8, font=("Consolas", 12))
        target_vmax_entry.pack(side="left", padx=(5, 0))
        target_vmax_entry.bind("<KeyRelease>", lambda _: self._recalculate())
        target_vmax_entry.bind("<FocusOut>", lambda _: self._recalculate())

        # ========== 分压前电压 / 目标电压 ==========
        self.pre_frame = ttk.LabelFrame(left_frame, text="分压前电压", padding=10)
        self.pre_frame.grid(row=3, column=0, columnspan=3, sticky="ew", pady=(10, 5))

        self.pre_label_var = tk.StringVar(value="分压前电压 (V):")
        self.pre_input_label_var = tk.StringVar(value="输入分压前电压:")

        ttk.Label(self.pre_frame, textvariable=self.pre_label_var, font=("Microsoft YaHei", 11)).pack(side="left")
        self.pre_volt_var = tk.StringVar(value="0.000000")
        pre_entry = ttk.Entry(self.pre_frame, textvariable=self.pre_volt_var, width=12, font=("Consolas", 14), state="readonly")
        pre_entry.pack(side="left", padx=(10, 0))

        ttk.Label(self.pre_frame, text="←", font=("Consolas", 16)).pack(side="left", padx=5)

        ttk.Label(self.pre_frame, textvariable=self.pre_input_label_var, font=("Microsoft YaHei", 10)).pack(side="left", padx=(10, 2))
        self.pre_input_var = tk.StringVar()
        pre_input_entry = ttk.Entry(self.pre_frame, textvariable=self.pre_input_var, width=12, font=("Consolas", 14))
        pre_input_entry.pack(side="left", padx=(5, 0))
        pre_input_entry.bind("<KeyRelease>", self._on_pre_volt_change)

        # ========== ADC 输入 ==========
        ttk.Label(left_frame, text="ADC 值 (0~4095):", font=("Microsoft YaHei", 12)).grid(
            row=4, column=0, sticky="w", padx=(0, 10)
        )
        self.adc_var = tk.StringVar()
        self.adc_entry = ttk.Entry(left_frame, textvariable=self.adc_var, width=12, font=("Consolas", 14))
        self.adc_entry.grid(row=5, column=0, padx=(0, 10))
        self.adc_entry.bind("<KeyRelease>", self._on_adc_change)

        ttk.Label(left_frame, text="→", font=("Consolas", 18)).grid(row=4, column=1, rowspan=2, padx=5)

        # ========== 电压输出（分压模式=ADC引脚电压，手动模式=目标电压） ==========
        self.volt_label_var = tk.StringVar(value="电压值 (V):")
        ttk.Label(left_frame, textvariable=self.volt_label_var, font=("Microsoft YaHei", 12)).grid(
            row=4, column=2, sticky="w", padx=(10, 0)
        )
        self.volt_var = tk.StringVar()
        self.volt_entry = ttk.Entry(left_frame, textvariable=self.volt_var, width=12, font=("Consolas", 14))
        self.volt_entry.grid(row=5, column=2, padx=(10, 0))
        self.volt_entry.bind("<KeyRelease>", self._on_volt_change)

        # ========== 状态栏 ==========
        self.status_var = tk.StringVar(value="请输入 ADC 值或电压值进行转换")
        ttk.Label(left_frame, textvariable=self.status_var, foreground="gray", font=("Microsoft YaHei", 9)).grid(
            row=6, column=0, columnspan=3, pady=(10, 0), sticky="w"
        )

        # ========== 进度条 ==========
        ttk.Label(left_frame, text="ADC:", font=("Microsoft YaHei", 9)).grid(row=7, column=0, sticky="w", pady=(10, 0))
        self.adc_bar = ttk.Progressbar(left_frame, length=300, mode="determinate", maximum=self.MAX_ADC)
        self.adc_bar.grid(row=8, column=0, columnspan=3, sticky="ew", pady=(0, 5))

        ttk.Label(left_frame, text="V:", font=("Microsoft YaHei", 9)).grid(row=9, column=0, sticky="w")
        self.volt_bar = ttk.Progressbar(left_frame, length=300, mode="determinate", maximum=100)
        self.volt_bar.grid(row=10, column=0, columnspan=3, sticky="ew")

        # ========== 右侧：电路原理图 ==========
        self.img_label_frame = ttk.LabelFrame(right_frame, text="分压电路原理图", padding=5)
        self.img_label_frame.pack(anchor="n")

        img_path = resource_path("circuit_diagram.png")
        if os.path.exists(img_path):
            if HAS_PIL:
                pil_img = Image.open(img_path)
                max_width = 200
                if pil_img.width > max_width:
                    ratio = max_width / pil_img.width
                    pil_img = pil_img.resize((max_width, int(pil_img.height * ratio)), Image.LANCZOS)
                self._tk_img = ImageTk.PhotoImage(pil_img)
                ttk.Label(self.img_label_frame, image=self._tk_img).pack()
            else:
                self._tk_img = tk.PhotoImage(file=img_path)
                ttk.Label(self.img_label_frame, image=self._tk_img).pack()
        else:
            ttk.Label(self.img_label_frame, text="（未找到电路原理图：circuit_diagram.png）",
                      foreground="gray", font=("Microsoft YaHei", 9)).pack()

        # 初始显示状态
        self._on_mode_change()
        self.adc_entry.focus_set()

    # ==================== 模式切换 ====================
    def _on_mode_change(self):
        mode = self.mode_var.get()
        if mode == "resistor":
            self.divider_frame.grid(row=2, column=0, columnspan=3, sticky="ew", pady=(0, 10))
            self.manual_frame.grid_forget()
            self.img_label_frame.pack(anchor="n")
            self.pre_label_var.set("分压前电压 (V):")
            self.pre_input_label_var.set("输入分压前电压:")
            self.pre_frame.config(text="分压前电压")
        else:
            self.manual_frame.grid(row=2, column=0, columnspan=3, sticky="ew", pady=(0, 10))
            self.divider_frame.grid_forget()
            self.img_label_frame.pack_forget()
            self.pre_label_var.set("目标电压 (V):")
            self.pre_input_label_var.set("输入目标电压:")
            self.pre_frame.config(text="目标电压")
        self._recalculate()

    # ==================== 核心计算 ====================
    def _get_adc_voltage_range(self):
        """获取ADC引脚的电压范围"""
        try:
            vmin = float(self.adc_vmin_var.get())
            vmax = float(self.adc_vmax_var.get())
        except ValueError:
            return None, None
        return vmin, vmax

    def _get_target_range(self):
        """获取目标电压范围"""
        mode = self.mode_var.get()
        if mode == "resistor":
            vmin, vmax = self._get_adc_voltage_range()
            ratio = self._get_ratio()
            if vmin is None or ratio is None or ratio == 0:
                return None, None
            return vmin / ratio, vmax / ratio
        else:
            try:
                tmin = float(self.target_vmin_var.get())
                tmax = float(self.target_vmax_var.get())
            except ValueError:
                return None, None
            return tmin, tmax

    def _get_ratio(self):
        try:
            r1 = float(self.r1_var.get())
            r2 = float(self.r2_var.get())
        except ValueError:
            return None
        if r1 <= 0 or r2 <= 0:
            return None
        r1_ohm = r1 * self.UNIT_MULTIPLIER.get(self.r1_unit_var.get(), 1)
        r2_ohm = r2 * self.UNIT_MULTIPLIER.get(self.r2_unit_var.get(), 1)
        return r2_ohm / (r1_ohm + r2_ohm)

    def _update_ratio(self):
        mode = self.mode_var.get()
        if mode == "resistor":
            ratio = self._get_ratio()
            if ratio is not None:
                self.ratio_var.set(f"分压比: {ratio:.6f}")
            else:
                self.ratio_var.set("分压比: 无效")

    def _recalculate(self):
        self._update_ratio()
        if not hasattr(self, 'adc_var'):
            return
        raw = self.adc_var.get().strip()
        if raw:
            self._on_adc_change()

    # ==================== 转换逻辑 ====================
    def _on_adc_change(self, _event=None):
        raw = self.adc_var.get().strip()
        if not raw:
            return
        try:
            val = int(raw)
        except ValueError:
            self.status_var.set("⚠ ADC 值必须为整数")
            return
        if val < 0 or val > self.MAX_ADC:
            self.status_var.set(f"⚠ ADC 值超出范围 0~{self.MAX_ADC}")
            return

        mode = self.mode_var.get()
        amin, amax = self._get_adc_voltage_range()
        if amin is None:
            self.status_var.set("⚠ ADC引脚电压范围值必须为数字")
            return
        if amin >= amax:
            self.status_var.set("⚠ ADC引脚电压最小值必须小于最大值")
            return

        # 步骤1：ADC值 → ADC引脚电压
        adc_voltage = amin + val * (amax - amin) / self.MAX_ADC

        if mode == "resistor":
            ratio = self._get_ratio()
            if ratio is None:
                self.status_var.set("⚠ 分压电阻值必须为正数")
                return
            # 步骤2：ADC引脚电压 → 分压前电压
            pre_voltage = adc_voltage / ratio
            self.volt_var.set(f"{adc_voltage:.6f}")
            self.pre_volt_var.set(f"{pre_voltage:.6f}")
            self.status_var.set(
                f"ADC {val} → ADC引脚 {adc_voltage:.6f} V → 分压前 {pre_voltage:.6f} V  "
                f"(R1={self.r1_var.get()}{self.r1_unit_var.get()}, R2={self.r2_var.get()}{self.r2_unit_var.get()})"
            )
        else:
            tmin, tmax = self._get_target_range()
            if tmin is None:
                self.status_var.set("⚠ 目标电压范围值必须为数字")
                return
            if tmin >= tmax:
                self.status_var.set("⚠ 目标电压最小值必须小于最大值")
                return
            # 步骤2：ADC引脚电压 → 目标电压（基于ADC引脚范围线性映射）
            target_voltage = tmin + (adc_voltage - amin) * (tmax - tmin) / (amax - amin)
            self.volt_var.set(f"{adc_voltage:.6f}")
            self.pre_volt_var.set(f"{target_voltage:.6f}")
            self.status_var.set(
                f"ADC {val} → ADC引脚 {adc_voltage:.6f} V → 目标 {target_voltage:.6f} V  "
                f"(ADC范围: {amin}~{amax}V, 目标范围: {tmin}~{tmax}V)"
            )

        self.adc_bar["value"] = val
        self.volt_bar["value"] = (val / self.MAX_ADC) * 100

    def _on_volt_change(self, _event=None):
        """电压值输入：分压模式=ADC引脚电压，手动模式=目标电压"""
        raw = self.volt_var.get().strip()
        if not raw:
            return
        try:
            voltage = float(raw)
        except ValueError:
            self.status_var.set("⚠ 电压值必须为数字")
            return

        mode = self.mode_var.get()
        amin, amax = self._get_adc_voltage_range()
        if amin is None:
            self.status_var.set("⚠ ADC引脚电压范围值必须为数字")
            return
        if amin >= amax:
            self.status_var.set("⚠ ADC引脚电压最小值必须小于最大值")
            return

        if mode == "resistor":
            ratio = self._get_ratio()
            if ratio is None:
                self.status_var.set("⚠ 分压电阻值必须为正数")
                return
            # 输入的是分压前电压 → ADC引脚电压 → ADC值
            adc_voltage = voltage * ratio
            if adc_voltage < amin or adc_voltage > amax:
                self.status_var.set(f"⚠ ADC引脚电压超出范围 {amin}V~{amax}V")
                return
            adc_val = round((adc_voltage - amin) * self.MAX_ADC / (amax - amin))
            self.adc_var.set(str(adc_val))
            self.pre_volt_var.set(f"{voltage:.6f}")
            self.status_var.set(
                f"分压前 {voltage:.6f} V → ADC引脚 {adc_voltage:.6f} V → ADC={adc_val}  "
                f"(R1={self.r1_var.get()}{self.r1_unit_var.get()}, R2={self.r2_var.get()}{self.r2_unit_var.get()})"
            )
        else:
            # 输入的是ADC引脚电压 → 目标电压 + ADC值
            if voltage < amin or voltage > amax:
                self.status_var.set(f"⚠ ADC引脚电压超出范围 {amin}V~{amax}V")
                return
            tmin, tmax = self._get_target_range()
            if tmin is None:
                self.status_var.set("⚠ 目标电压范围值必须为数字")
                return
            if tmin >= tmax:
                self.status_var.set("⚠ 目标电压最小值必须小于最大值")
                return
            # 步骤1：ADC引脚电压 → 目标电压
            target_voltage = tmin + (voltage - amin) * (tmax - tmin) / (amax - amin)
            # 步骤2：ADC引脚电压 → ADC值
            adc_val = round((voltage - amin) * self.MAX_ADC / (amax - amin))
            self.adc_var.set(str(adc_val))
            self.pre_volt_var.set(f"{target_voltage:.6f}")
            self.status_var.set(
                f"ADC引脚 {voltage:.6f} V → 目标 {target_voltage:.6f} V → ADC={adc_val}  "
                f"(ADC范围: {amin}~{amax}V, 目标范围: {tmin}~{tmax}V)"
            )

        self.adc_bar["value"] = int(self.adc_var.get()) if self.adc_var.get().isdigit() else 0

    def _on_pre_volt_change(self, _event=None):
        """分压前电压/目标电压输入"""
        raw = self.pre_input_var.get().strip()
        if not raw:
            return
        try:
            input_voltage = float(raw)
        except ValueError:
            self.status_var.set("⚠ 电压值必须为数字")
            return

        mode = self.mode_var.get()
        amin, amax = self._get_adc_voltage_range()
        if amin is None:
            self.status_var.set("⚠ ADC引脚电压范围值必须为数字")
            return
        if amin >= amax:
            self.status_var.set("⚠ ADC引脚电压最小值必须小于最大值")
            return

        if mode == "resistor":
            ratio = self._get_ratio()
            if ratio is None:
                self.status_var.set("⚠ 分压电阻值必须为正数")
                return
            adc_voltage = input_voltage * ratio
            if adc_voltage < amin or adc_voltage > amax:
                self.status_var.set(f"⚠ ADC引脚电压超出范围 {amin}V~{amax}V")
                return
            adc_val = round((adc_voltage - amin) * self.MAX_ADC / (amax - amin))
            self.adc_var.set(str(adc_val))
            self.volt_var.set(f"{adc_voltage:.6f}")
            self.pre_volt_var.set(f"{input_voltage:.6f}")
            self.status_var.set(
                f"分压前 {input_voltage:.6f} V → ADC引脚 {adc_voltage:.6f} V → ADC={adc_val}  "
                f"(R1={self.r1_var.get()}{self.r1_unit_var.get()}, R2={self.r2_var.get()}{self.r2_unit_var.get()})"
            )
        else:
            # 输入的是目标电压 → ADC引脚电压 → ADC值
            tmin, tmax = self._get_target_range()
            if tmin is None:
                self.status_var.set("⚠ 目标电压范围值必须为数字")
                return
            if tmin >= tmax:
                self.status_var.set("⚠ 目标电压最小值必须小于最大值")
                return
            if input_voltage < tmin or input_voltage > tmax:
                self.status_var.set(f"⚠ 目标电压超出范围 {tmin}V~{tmax}V")
                return
            # 步骤1：目标电压 → ADC引脚电压
            adc_voltage = amin + (input_voltage - tmin) * (amax - amin) / (tmax - tmin)
            # 步骤2：ADC引脚电压 → ADC值
            adc_val = round((adc_voltage - amin) * self.MAX_ADC / (amax - amin))
            self.adc_var.set(str(adc_val))
            self.volt_var.set(f"{adc_voltage:.6f}")
            self.pre_volt_var.set(f"{input_voltage:.6f}")
            self.status_var.set(
                f"目标 {input_voltage:.6f} V → ADC引脚 {adc_voltage:.6f} V → ADC={adc_val}  "
                f"(ADC范围: {amin}~{amax}V, 目标范围: {tmin}~{tmax}V)"
            )

        self.adc_bar["value"] = int(self.adc_var.get()) if self.adc_var.get().isdigit() else 0


if __name__ == "__main__":
    root = tk.Tk()
    ADCConverter(root)
    root.mainloop()
