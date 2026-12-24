<div align="center">

![海洋小鲸鱼 3D 桌宠 · Ocean Whale 3D Desktop Pet](docs/images/hero_banner.png)

# 🐳 海洋小鲸鱼 3D 桌宠 (Ocean Whale 3D Desktop Pet)

**基于 PyQt5 + PyQtWebEngine + Three.js 的高精度 3D 桌面宠物**  
16 骨骼全身驱动 · 6 套真实 3D 立体换装 · 10 种萌系小表情 & 3D 情绪徽章 · DeepSeek AI 对话记忆

[![Platform](https://img.shields.io/badge/Platform-Windows%2010%2F11-0078D6?logo=windows)](https://github.com/saver-user/ocean-whale-3d-pet/releases)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Three.js](https://img.shields.io/badge/3D-Three.js%20%2B%20GLB%2FVRM-000000?logo=three.js)](https://threejs.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

[📥 免安装绿色版直接下载 (Releases)](https://github.com/saver-user/ocean-whale-3d-pet/releases/latest) · [✨ 功能亮点](#-核心亮点) · [👗 3D 换装展示](#-6-套真实-3d-立体换装) · [😍 表情展示](#-10-种表情与-3d-动漫情绪徽章) · [🚀 源码运行](#-源码运行指南)

</div>

---

## ✨ 核心亮点

- **🦴 16 骨骼全身驱动 & 独立摆尾**：专属 `ocean_whale_girl.glb` 高精度 UV 模型内置全身骨骼（头/颈/胸/脊柱/胯/双臂/双腿 + 三段式鲸鱼大尾巴），支持自由 360° 旋转观赏、原地蹦跳、挥手打招呼、转圈、奔跑、撒娇、打盹等十余种灵动编舞动作。
- **👗 6 套真实 3D 立体服装 + 5 款 3D 头饰**：不仅是贴图变色——女仆蕾丝围裙与发箍、藏青双白杠水手领与水手帽、尖顶星空魔女帽与披风、雪白毛绒冬日斗篷与围巾、樱花偶像腰后巨型蝴蝶结，均以独立 3D 立体部件挂载在对应骨骼上，动作时自然随行！
- **😍 10 种 UV 原生小表情 + 头顶 3D 动漫情绪徽章**：支持开心星星眼、心动爱心眼（飘出双粉红 3D 爱心 💕）、傲娇生气（跳动 3D 红色十字青筋 💢）、惊讶冒汗（3D 晶莹汗滴 💧）、思考（3D 旋转灵感小灯泡 💡）、转晕（蚊香眼 + 3D 旋转黄金星星 ⭐）、馋嘴吃橘子（3D 迷你小橘子 🍊）、晚安打盹（自动戴上 3D 天蓝色毛绒睡眠眼罩 💤）。
- **🖐️ 60fps 虚拟物理 & 趣味桌面互动**：
  - 左键拖动拎起悬空挣扎、甩飞抛物线反弹与落地 Q 弹挤压
  - 摸头触发脸红爱心、戳脸撒娇、捏尾巴炸毛、滚轮 360° 自由旋转查看背面大尾巴
  - 直接将桌面文件拖到她身上即可投喂互动，附带 9 组轻快异步交互音效
- **🤖 DeepSeek AI 对话 & 长期记忆（可选）**：内置离线开箱即用的全部动作/换装/表情互动；填入自己的 DeepSeek API Key（或任意 OpenAI 兼容接口）即可开启软萌海洋少女 AI 聊天、工作陪伴与对话记忆。
- **🧩 兼容自定义 `.glb` / `.vrm` 模型**：支持通过右键菜单一键导入任意本地 `.vrm` 或 `.glb` 3D 角色模型。

---

## 👗 6 套真实 3D 立体换装

![6 套真实 3D 立体换装展示](docs/images/outfits_showcase.png)

> 右键小鲸鱼 → **「👗 3D 换装与头饰」** 即可实时切换全部 6 套立体造型与 5 款 3D 头饰（原版粉红大蝴蝶结 / 黄金小皇冠 / 发光天使光环 / 酷炫冲浪墨镜 / 清爽无头饰）。

---

## 😍 10 种表情与 3D 动漫情绪徽章

![丰富小表情与 3D 动漫情绪徽章](docs/images/expressions_showcase.png)

> 右键小鲸鱼 → **「😊 表情展示」** 或通过摸头、投喂、打盹、拖动等日常互动自动触发对应表情与立体头顶符号。

---

## 💬 海洋毛玻璃气泡对话框（v1.1 豪华升级）

<div align="center">
<img src="docs/images/chat_showcase.png" alt="海洋毛玻璃气泡对话框" width="460" />
</div>

- **海洋毛玻璃无边框窗体**：自定义拖拽顶栏、圆角半透明玻璃卡片、透明度滑块与自由缩放。
- **真·气泡对话流 + 离线 Markdown/代码高亮**：左右圆角头像气泡、语法高亮代码块与一键复制、悬停复制/朗读/重说操作条。
- **5 套人设一键切换**：`海洋小鲸鱼 / 傲娇小猫娘 / 极客代码搭子 / 英语口语陪练 / 自定义人设`，切换后自动联动主题配色。
- **3D 情绪与自然语言指令联动**：AI 情绪自动触发 3D 表情与头顶徽章；直接打字「换女仆装」「戴皇冠」「跳个舞」「去睡觉」即可实时控制 3D 小鲸鱼（离线可用）。
- **丝滑交互 & 语音朗读**：自适应多行输入（`Enter` 发送、`Shift+Enter` 换行）、拖入代码/文档提问、流式「停止生成」、历史关键词搜索高亮、导出 Markdown、Windows 原生女声 TTS 朗读、贴身跟随模式，以及 **双击桌宠 / `Alt+Q` 全局快捷键** 随时唤起。

---

## 📥 方式一：免安装绿色版（推荐普通玩家）

如果你不想配置 Python 环境，直接前往本仓库右侧 **[Releases 页面](https://github.com/saver-user/ocean-whale-3d-pet/releases/latest)** 下载：

1. 下载 `OceanWhale3D-Pet-v1.0.0-Windows-Portable.zip`（约 135 MB，内置完整独立运行环境）。
2. **先完整解压**到任意文件夹（完美支持中文路径）。
3. 双击文件夹内的 **`双击启动桌宠.bat`** 即可直接玩！

---

## 🚀 方式二：源码运行指南（适合开发者）

### 环境要求
- Windows 10 / 11（64 位）
- Python 3.10 – 3.13

### 安装与启动

```bash
# 1. 克隆仓库
git clone https://github.com/saver-user/ocean-whale-3d-pet.git
cd ocean-whale-3d-pet

# 2. 创建并激活虚拟环境（建议纯英文路径，避免 Qt5WebEngine 中文路径 ICU 限制）
python -m venv .venv
.venv\Scripts\activate

# 3. 安装依赖
pip install -r requirements.txt

# 4. 启动桌宠（或直接双击 start.bat）
python pet.py
```

> **提示（中文路径兼容）**：如果项目放在含中文的目录下，直接双击仓库里的 `start.bat` 会自动通过 `C:\Users\Public\OceanWhalePetRT` 纯英文目录联接启动，彻底规避 Qt5WebEngine 在中文路径下无法加载 ICU 数据的问题。

### 配置 DeepSeek AI 聊天（可选）
- 不配置 API Key 也可**离线体验全部 3D 互动、换装、表情、动作与音效**。
- 如需开启 AI 聊天：启动后右键桌宠 → **「⚙️ 设置」** → 填入你自己的 DeepSeek API Key（或手动复制 `config.example.json` 为 `config.json` 后填写）。`config.json` 与 `chat_memory.json` 已加入 `.gitignore`，不会意外泄露密钥。

---

## 🎮 常用操作速查

| 操作 | 效果 |
| :--- | :--- |
| **左键拖拽** | 拎起小鲸鱼在桌面任意移动 / 轻甩抛物线弹跳 |
| **单击 / 摸头** | 触发可爱气泡互动、爱心眼与软萌回应 |
| **鼠标滚轮** | 360° 自由旋转视角，随时欣赏背面摇曳的大鲸鱼尾巴 |
| **右键菜单** | 换装衣橱、表情展示、动作编舞、喂食欧润吉、AI 聊天窗口、设置与导入 VRM/GLB 模型 |
| **拖拽文件到桌宠** | 投喂文件触发馋嘴与开心反馈 |

---

## 📁 项目结构

```text
ocean-whale-3d-pet/
├── pet.py                  # 主程序：透明置顶桌面窗口、60fps 物理、气泡、菜单与全局快捷键
├── chat_panel.py           # 海洋毛玻璃无边框豪华对话框：Markdown/TTS/人设/3D指令联动
├── animations.py           # 全身动作编舞与状态机
├── model_hub.py            # 3D 模型库、换装衣橱面板与本地离线静态资源 HTTP 服务
├── sound_fx.py             # 异步轻量音效管理器
├── selfcheck.py            # 自动化健康与 3D 渲染自检脚本
├── web/
│   ├── viewer.html         # Three.js + @pixiv/three-vrm 离线 3D 渲染、骨骼/表情/立体换装引擎
│   └── chat.html           # 离线毛玻璃气泡聊天流与 Markdown/代码高亮前端
│   └── vendor/             # 离线 Three.js / GLTFLoader / three-vrm 库
├── assets/
│   ├── models/             # 16 骨骼 ocean_whale_girl.glb、换装贴图与 UV 原生表情贴图
│   └── sfx/                # 9 组轻快交互音效
├── docs/images/            # README 效果展示图
├── config.example.json     # 脱敏配置模板
├── requirements.txt        # Python 依赖清单
├── start.bat               # Windows 开发者一键启动脚本（含中文路径兼容）
└── LICENSE                 # MIT 开源协议
```

---

## 🛠️ 开源技术栈与致谢

- [PyQt5](https://www.riverbankcomputing.com/software/pyqt/) & PyQtWebEngine
- [Three.js](https://threejs.org/) & [@pixiv/three-vrm](https://github.com/pixiv/three-vrm)
- [DeepSeek API](https://platform.deepseek.com/)

---

## 📄 开源协议

本项目基于 **[MIT License](LICENSE)** 开源，欢迎 Star ⭐、Fork 或二次创作！
