# A2V-ADC电压转换器 - 项目文档

## 概述
基于 Python tkinter 开发的 ADC 值与电压值双向转换工具，支持分压电阻计算和手动电压范围映射。

## 版本
- **当前版本：** V1.0.0
- **开发环境：** Python 3.14.5 + tkinter
- **打包工具：** PyInstaller 6.22.2

---

## 功能特性

### 1. 两种工作模式

#### 分压电阻模式
- 输入 R1/R2 电阻值及单位（Ω / kΩ / MΩ）
- 自动计算分压比 `R2 / (R1 + R2)`
- ADC值 → ADC引脚电压 → 分压前电压

#### 手动设定模式
- 直接指定目标电压范围（如 0~50V）
- ADC值 → ADC引脚电压 → 目标电压（线性映射）
- 切换到手动模式时，右侧电路原理图自动隐藏

### 2. ADC引脚电压范围
- 始终可手动设定（默认 0~2.5V）
- 两种模式共用

### 3. 双向转换
| 输入 | 输出 | 说明 |
|------|------|------|
| ADC值 (0~4095) | 电压值 + 分压前/目标电压 | 正向转换 |
| 电压值 | ADC值 + 分压前/目标电压 | 反向转换 |
| 分压前/目标电压 | ADC值 + 电压值 | 反向转换 |

### 4. 电路原理图
- 分压电阻模式下在右侧显示 `circuit_diagram.png`
- 使用 PIL/Pillow 自动缩放（最大200px宽度）
- 无 PIL 时回退到 tkinter 原生 PhotoImage

### 5. 界面布局
- 左右两列布局：左侧控件 + 右侧原理图
- 进度条可视化（ADC值 + 电压百分比）
- 状态栏显示完整转换链路

---

## 文件清单

| 文件 | 说明 |
|------|------|
| `adc_converter.py` | 主程序源码 |
| `circuit_diagram.png` | 分压电路原理图（随程序显示） |
| `A2V.png` | 应用图标源图 |
| `A2V.ico` | 应用图标（ICO格式，用于EXE打包） |
| `A2V-ADC_Converter.exe` | 打包后的可执行文件 |
| `A2V-ADC电压转换器_文档.md` | 本文档 |

---

## 转换公式

### 分压电阻模式
```
分压比 ratio = R2 / (R1 + R2)
ADC引脚电压 = Vmin + ADC × (Vmax - Vmin) / 4095
分压前电压 = ADC引脚电压 / ratio
```

### 手动设定模式
```
ADC引脚电压 = ADCmin + ADC × (ADCmax - ADCmin) / 4095
目标电压 = TargetMin + (ADC引脚电压 - ADCmin) × (TargetMax - TargetMin) / (ADCmax - ADCmin)
```

---

## 运行方式

### 直接运行 Python 脚本
```bash
python adc_converter.py
```

### 运行 EXE
```
双击 A2V-ADC_Converter.exe
```

---

## 依赖

### 运行时
- Python 3.x
- tkinter（Python 内置）
- Pillow（可选，用于图片缩放）

### 打包
- PyInstaller

### 打包命令
```bash
pyinstaller --onefile --windowed --name "A2V-ADC_Converter" --icon "A2V.ico" --add-data "circuit_diagram.png;." adc_converter.py
```

---

## 开发历史

1. **基础版本** — ADC 0~4095 ↔ 0~2.5V 双向转换
2. **自定义电压范围** — 电压范围不再固定，支持手动输入
3. **分压电阻计算** — 添加 R1/R2 输入，计算分压比和分压前电压
4. **电路原理图** — 在界面中显示分压电路原理图
5. **原理图位置调整** — 从底部移到右侧
6. **电阻单位下拉框** — R1/R2 支持 Ω/kΩ/MΩ 单位选择
7. **手动设定模式** — 新增分压电阻/手动设定两种模式切换
8. **逻辑重构** — ADC引脚电压范围始终可设定，手动模式隐藏电路图
9. **手动模式修正** — 显示 ADC 引脚电压和目标电压的正确映射关系
10. **EXE 打包** — 使用 PyInstaller 打包为独立可执行文件
11. **应用图标** — 使用 A2V.png 作为 EXE 图标
12. **版本号** — 界面右上角显示 V1.0.0
13. **窗口标题** — 改为 "A2V-ADC电压转换"

---

## Bug 修复记录

| 问题 | 修复 |
|------|------|
| `ttk.Radiobutton` 不支持 `-font` 参数 | 移除 `font` 参数 |
| `pre_label_var` 在 `_on_mode_change()` 之前未定义 | 提前定义变量 |
| `pre_input_label_var` 重复定义 | 改为 `.set()` 调用 |
| `adc_var` 在 `_recalculate()` 中访问时未定义 | 添加 `hasattr` 保护检查 |
| 手动模式电压映射不正确 | 修正为基于 ADC 引脚范围线性映射 |
