---
name: video-face-swap
description: >
  手动逐段视频换脸工作流（FaceFusion Free 5.0）。
  用户提供 60 秒切片目录，逐条手动执行换脸，
  全部验证通过后合并为完整视频。
  源自 2026-07-13 → 2026-07-14 实战（82 段全成功，1h21min 完整输出）。
trigger:
  - "调用skill进行视频换脸"
  - "换脸"
  - "face swap"
  - "face-swap"
windows_only: true
cuda_required: true
---

# video-face-swap — 手动逐段换脸工作流

## 概述

本技能封装了经过验证的 FaceFusion Free 5.0 手动换脸工作流。
**核心原则：逐段手动执行，不批处理，全部验证后再合并。**

## 触发方式

老板说 **"调用skill进行视频换脸"** 时，执行本工作流。

## 先决条件

- FaceFusion Free 5.0 整合包：`C:\AI\FaceFusionFree5.0`
- 已验证的 `run_one.bat`（见下方模板）
- 换脸素材图（PNG）
- 已切好的 60 秒视频切片，统一放在一个目录下

## 工作流步骤

### Step 1: 确认参数

| 参数 | 本次验证值 | 说明 |
|------|-----------|------|
| source | `{用户提供的素材图}` | PNG 格式 |
| processors | `face_swapper` | 仅换脸，不加增强 |
| face-swapper-model | `hyperswap_1a_256` | 已验证最佳 |
| output-video-encoder | `h264_nvenc` | NVIDIA 硬编码 |
| output-video-quality | `90` | ⭐ 用户偏好：质量 90 |
| execution-providers | `cuda` | GPU 加速 |

**分辨率**：自动继承源视频切片的分辨率，不做固定。

### Step 2: 先看时间

```bash
date '+%H:%M'
```

**铁律**：说时间之前必须先执行 `date` 命令看实际时间。不许凭记忆、不许估算。

### Step 3: 逐段换脸（核心循环）

每段使用以下模式：

```bash
# ① 清理上一段残留（安全时机：新段尚未启动）
cmd //c "taskkill /F /IM python.exe 2>nul" 2>/dev/null

# ② 运行 facefusion
cmd //c "D:\{workdir}\run_one.bat \
  -s D:\{workdir}\{source.png} \
  -t D:\{workdir}\{chunks_dir}\{PartNNN.mp4} \
  -o D:\{workdir}\{output_dir}\{PartNNN_swapped.mp4} \
  --processors face_swapper \
  --face-swapper-model hyperswap_1a_256 \
  --output-video-encoder h264_nvenc \
  --output-video-quality 90 \
  --execution-providers cuda" 2>&1 | grep "视频处理成功"
```

**timeout**：480 秒（8 分钟，足够冷启动 + 处理）。

**关键原则**：
- 每段单独一个 terminal() 调用
- 不在 `cmd //c` 内链式 `&&` 串联多个 FaceFusion 调用
- 不将 stdout 重定向到文件（某些路径下静默失败）
- 每段输出确认通过后再跑下一段
- **迭代预算协议**：当系统提示"迭代预算已耗尽"或达到工具调用上限时，对新会话说"需要我手工回复确认继续"，等待用户回复"继续"后再开新会话处理下一批。禁止用 execute_code 绕开逐段监督、禁止写批处理脚本一轮跑完。

### Step 4: 输出确认

```bash
ls -lh {output_dir}/PartNNN_swapped.mp4
```

检查项：
- 文件存在
- 大小合理（360×720 约 12-17MB/段）
- 文件名不附带时间戳后缀（如遇 `*_swapped-headless-*.mp4` 需 `mv` 修正）

### Step 5: 全部完成后全面检查

```bash
# 统计总文件数
ls {output_dir}/*_swapped.mp4 | wc -l

# 逐号检查缺失（显式写所有3位数，避免 bash 将 08/09 视为非法八进制）
for i in 001 002 003 004 005 006 007 008 009 010 011 012 013 014 015 016 017 018 019 020 021 022 023 024 025 026 027 028 029 030 031 032 033 034 035 036 037 038 039 040 041 042 043 044 045 046 047 048 049 050 051 052 053 054 055 056 057 058 059 060 061 062 063 064 065 066 067 068 069 070 071 072 073 074 075 076 077 078 079 080 081 082; do
  [ -f "{output_dir}/Part${i}_swapped.mp4" ] && echo -n "." || echo -n "X$i"
done
echo ""

# 检查零字节文件
find {output_dir}/ -name "*_swapped.mp4" -size 0

# 检查最大/最小文件（看是否异常）
ls -lhS {output_dir}/*_swapped.mp4 | head -3
ls -lhS {output_dir}/*_swapped.mp4 | tail -3
```

### Step 6: 合并

全部验证通过后：

```bash
FFMPEG="C:\\AI\\FaceFusionFree5.0\\wzf312\\ffmpeg\\bin\\ffmpeg.exe"
CONCAT_FILE="{workdir}/concat_list.txt"
rm -f "$CONCAT_FILE"

# 显式列表，避免 bash seq/printf 对 08/09 的八进制问题
for i in 001 002 003 004 005 006 007 008 009 010 011 012 013 014 015 016 017 018 019 020 021 022 023 024 025 026 027 028 029 030 031 032 033 034 035 036 037 038 039 040 041 042 043 044 045 046 047 048 049 050 051 052 053 054 055 056 057 058 059 060 061 062 063 064 065 066 067 068 069 070 071 072 073 074 075 076 077 078 079 080 081 082; do
  echo "file 'D:\\{workdir}\\{output_dir}\\Part${i}_swapped.mp4'" >> "$CONCAT_FILE"
done

# 无损合并
"$FFMPEG" -y -f concat -safe 0 -i "$CONCAT_FILE" -c copy "{workdir}/final_swapped_full.mp4"
```
# 验证
ls -lh "{workdir}/final_swapped_full.mp4"
```

---

## 经验与教训（2026-07-13 实战复盘，82 段全成功）

### ✅ 成功经验

1. **GPU 预热后每段稳定 ~2 分钟**（116–122 秒/段 for 360×720，135-145 秒/段 for 720×1440）
2. **首段冷启动约 5-6 分钟**（模型加载 + CUDA 编译）
3. **`hyperswap_1a_256` 无增强**效果良好，面部稳定不跳跃
4. **事后 taskkill** 有效清理 8-10 个 worker 子进程残留（360×720 分段跑时必现）
5. **720×1440 热启动无需 taskkill**——全程 45+ 段无显存泄漏（2026-07-14 实测）
6. **多会话接力**：82 段分两轮跑完（Part001~048 + Part049~082），中间跨会话、跨上下文压缩，热启动状态不受影响

### 性能基准 — 按分辨率

| 分辨率 | 热启动/段 | 文件大小/段 | 实测来源 | 说明 |
|--------|-----------|------------|----------|------|
| **360×720** | **~2 min** (116-122s) | **~16 MB** | 2026-07-13 (82段) | 原始 60s 切片 |
| 720×1440 | ~2.3 min (133-145s) | ~110-120 MB | 2026-07-14 (82段完整) | 高清垂直视频，quality=90 |

### 完整项目数据（2026-07-14, 82/82 段）

| 指标 | 数值 |
|------|------|
| 总段数 | 82 |
| 总时长 | 01:21:48 (4908s) |
| 总输出大小 | 9.4 GB |
| 冷启动（Part001） | ~138s |
| 热启动平均 | ~137s/段 |
| 最慢段 | 179s（Part032，偶发） |
| 最快段 | 106s（Part082，1169帧略短） |
| 分辨率 | 720×1440 |
| 编码器 | h264_nvenc, quality=90 |
| 总处理时间（不含人工） | ~3.2h |

| 阶段 | 360×720 | 720×1440 |
|------|---------|----------|
| 首段冷启动 | ~5-6 min | ~5-6 min（模型加载不变） |
| 后续段（热启动） | 116-122 秒 | 135-145 秒 |
| 段间清理 | ~1 秒（taskkill） | 无需显式清理 |
| 合并 | ~30 秒 | ~30 秒 |

帧率剖面（720×1440, 1500 帧, hyperswap_1a_256, h264_nvenc, CUDA）：
- 分析阶段：25-600+ fps → 稳定 ~150-200 fps（~8-12 秒）
- 处理阶段：10-17 fps（约 90-110 秒）
- 合并阶段：120-200 fps（~11 秒）

### ❌ 踩过的坑——以后避坑

#### 🔴 坑 1：taskkill 竞态条件（最致命）

**现象**：新段启动后 15-30 秒 exit=1 崩溃，无明确错误。

**根因**：`taskkill /F /IM python.exe` 在新段初始化阶段（加载模型/检测 GPU）执行，误杀了正在启动的 FaceFusion 进程。

**修复**：taskkill 只允许在**前一段已退出、新段尚未启动**时执行。新段启动后 **至少 30 秒内不得执行任何 taskkill**。

**验证案例**：seg 002 启动 17 秒后 exit=1。取消前置 taskkill 后相同命令在前台正常跑至 53%（801/1500 帧）。

#### 🔴 坑 2：.bat 文件不能含中文

**现象**：MSYS bash 通过 `cmd //c` 调用 .bat 时，中文注释导致行解析错乱。

**修复**：`run_one.bat` 必须纯英文 ASCII。

#### 🔴 坑 3：cmd //c 内链式 && 不可靠

**现象**：`cmd //c "taskkill && run_one && taskkill && run_one" 2>&1 | grep` 整条链意外终止。

**修复**：每段单独 terminal() 调用，不串联多处 FaceFusion 运行。

#### 🔴 坑 4：输出文件名偶带时间戳

**现象**：`-o PartNNN_swapped.mp4` 有时输出为 `PartNNN_swapped-headless-2026-07-13-17-58-24-0.mp4`。

**修复**：每次运行后检查文件名，必要时 `mv` 修正。

#### 🔴 坑 5：并发冲突

**现象**：手动循环和批处理脚本同时运行，taskkill 误杀另一个工作流的进程。

**规则**：**二选一**——要么全手动，要么全自动。绝对不要混合运行。

#### 🔴 坑 6：显存泄漏（视情况而定）

**现象**：连续多段后 GPU OOM，后继段 exit=1。

**根因**：FaceFusion 每段退出后遗留 8-10 个 worker 子进程，累积消耗 GPU 显存。

**修复**：每段完成后执行 `taskkill /F /IM python.exe`。

**⚠️ 并非必现**：实际行为因 FaceFusion 版本/配置而异。
- 2026-07-13 实测（82段）：每段后必须 taskkill，否则 OOM
- **2026-07-14 实测（45段连续，720×1440）**：未执行任何显式 taskkill，全程无 OOM
- **判断依据**：观察第二段是否顺利处理到 80%+。若前几段正常而后续段在 0-10% 即 exit=1，可能是显存泄漏；若每段都稳定跑到结束，则无需 taskkill

#### 🔴 坑 8：FaceFusion 偶发 `NoneType` 帧错误

**现象**：`AttributeError: 'NoneType' object has no attribute 'ndim'`，但输出文件已部分写入（大小正常）。

**根因**：FaceFusion 读取到损坏/空帧，通常为偶发 GPU 瞬态错误，非切片本身损坏。

**修复**：直接重跑同一段即可。重跑后正常完成，输出文件被覆盖为完整版本。无需修改参数或检查源文件。

#### 🔴 坑 9：迭代预算耗尽后不可硬撑

**现象**：单次对话工具调用配额用尽后，系统强制中断工具调用。

**修复**：提示用户"需要我手工回复确认继续"，用户在新会话回复"继续"后即可接力处理剩余段。热启动状态跨会话不受影响（已验证 2 轮：Part001~048 → Part049~082）。

---

### ✅ 本次验证（2026-07-14 下午）

- 82 段完整走通，单次对话可分多会话接力完成
- 协议 **"迭代耗尽 → 提示确认 → 用户回复继续 → 新会话继续"** 跨会话验证通过
- Part057 偶发 NoneType 错误，重跑即恢复（无需任何参数变更）
- 最终产物：**final_swapped_full.mp4**，9.4GB，01:21:48

**现象**：合并文件远小于预期（如 40 段 × 16MB = 640MB 但产出仅 108MB）。

**修复**：合并后用 `ffprobe` 检查总时长。如有异常改用重新编码：
```bash
"$FFMPEG" -y -f concat -safe 0 -i "$CONCAT_FILE" \
  -c:v h264_nvenc -preset fast -cq 23 \
  -c:a aac -b:a 128k "output.mp4"
```

---

## run_one.bat 模板

```batch
@echo off
setlocal
set "BASE_DIR=C:\AI\FaceFusionFree5.0"
cd /d "%BASE_DIR%"
set "PYTHON_PATH=%BASE_DIR%\wzf312"
set "PYTHONHOME="
set "PYTHONPATH="
set "CUDA_PATH=%PYTHON_PATH%\Library\bin"
set "TENSORRT_PATH=%PYTHON_PATH%\Lib\site-packages\tensorrt_libs"
set "HF_HUB_OFFLINE=1"
set "TRANSFORMERS_OFFLINE=1"
set "HF_HOME=%BASE_DIR%\hf_download"
set "TRANSFORMERS_CACHE=%BASE_DIR%\tf_download"
set "TEMP=%BASE_DIR%\temp"
set "TMP=%BASE_DIR%\temp"
set "PYTHONUTF8=1"
set "PATH=%PYTHON_PATH%;%PYTHON_PATH%\Scripts;%PYTHON_PATH%\ffmpeg\bin;%PYTHON_PATH%\Library\bin;%TENSORRT_PATH%;%WINDIR%\system32;%WINDIR%;%WINDIR%\System32\Wbem"
"%PYTHON_PATH%\python.exe" facefusion.py headless-run %*
```

---

## 参考

- `facefusion-workflow` skill — 更全面的 FaceFusion 知识库（含环境变量、模型对比、扩展参数）
