# -*- coding: utf-8 -*-
"""海洋小鲸鱼 3D 桌宠 — 豪华毛玻璃对话框 (DeluxeChatPanel)
特性：
- 无边框海洋毛玻璃圆角窗体 + 自定义拖拽顶栏 + 透明度滑块 + 自由缩放
- PyQtWebEngine + QWebChannel 真·左右聊天气泡流 + 离线 Markdown/代码高亮/一键复制
- 5 套人设一键切换（自动切换主题配色）+ 快捷互动胶囊 + 拖拽文件上下文
- 流式输出随时「停止生成」&「重新生成」+ 历史关键词实时搜索高亮 & 导出 Markdown
- 与 3D 小鲸鱼深度联动：AI 情绪自动驱动 3D 表情/头顶徽章 + 自然语言文字指令直接换装/做动作
- 零依赖 Windows 原生中文/英文语音朗读（Microsoft Huihui / Zira）+ 贴身伴随模式
"""
import datetime
import json
import os
import random
import re
import subprocess
import threading
import time

from PyQt5.QtCore import (
    QFile, QObject, QPoint, QRect, QRectF, Qt, QTimer, QUrl, pyqtSignal, pyqtSlot,
)
from PyQt5.QtGui import (
    QBrush, QColor, QDesktopServices, QLinearGradient, QPainter, QPainterPath,
    QPen, QPixmap,
)
from PyQt5.QtWebChannel import QWebChannel
from PyQt5.QtWebEngineWidgets import (
    QWebEngineScript, QWebEngineSettings, QWebEngineView,
)
from PyQt5.QtWidgets import (
    QApplication, QComboBox, QDesktopWidget, QFileDialog, QFrame, QHBoxLayout,
    QLabel, QLineEdit, QMessageBox, QPushButton, QSizeGrip, QSlider, QTextEdit,
    QVBoxLayout, QWidget, QWidgetAction, QMenu,
)

BASE = os.path.dirname(os.path.abspath(__file__))
AVATAR_PATH = os.path.join(BASE, "assets", "小萝莉_透明.png")
DEFAULT_BG_PATH = os.path.join(BASE, "assets", "chat_bg_ocean.jpg")

BG_PRESETS = [
    ("ocean",   "🌊 晴空海", "chat_bg_ocean.jpg"),
    ("sakura",  "🌸 樱花海", "chat_bg_sakura.jpg"),
    ("starry",  "🌌 极光夜", "chat_bg_starry.jpg"),
    ("sunset",  "🍊 橘子霞", "chat_bg_sunset.jpg"),
    ("minimal", "🧊 极简蓝", ""),
]

BUBBLE_STYLES = [
    ("ocean_glass", "🌊 海洋晶透"),
    ("jelly_candy", "🍬 软糖果冻"),
    ("sakura_lace", "🎀 樱花蕾丝"),
    ("cyber_neon",  "⚡ 霓虹赛博"),
    ("comic_pop",   "💬 漫画框"),
    ("paper_note",  "📝 手账便签"),
]

PERSONA_PRESETS = [
    {
        "id": "ocean",
        "label": "🐳 海洋小鲸鱼",
        "theme": "ocean",
        "accent": "#2b89e4",
        "grad": ("#e5f4ff", "#d4ecff"),
        "welcome_title": "🐳 海洋小鲸鱼在线陪聊中～",
        "welcome_sub": "支持 Markdown/代码、语音朗读、拖文件提问，还能直接打字喊我「换女仆装」「戴皇冠」「跳个舞」哦 ✨",
        "prompt": (
            "你是一只可爱的海洋小萝莉桌宠，蓝白色头发，头上有鲸鱼角，身后有鲸鱼尾巴。"
            "你说话软萌、简短、有好奇心，喜欢海洋和「欧润吉」。平时回复轻松活泼不超过三四句话，多用emoji；"
            "但如果主人问专业技术/代码/学习问题，请用清晰的 Markdown 认真回答。"
        ),
    },
    {
        "id": "cat",
        "label": "🐱 傲娇小猫娘",
        "theme": "cat",
        "accent": "#e54e8d",
        "grad": ("#fff0f7", "#ffe0ee"),
        "welcome_title": "🐱 哼、勉强陪你聊一会儿喵！",
        "welcome_sub": "嘴硬心软模式已开启～想夸我、投喂小橘子还是让我换装，直接说就是了喵 🎀",
        "prompt": (
            "你是一只披着鲸鱼尾巴的傲娇小猫娘桌宠，嘴硬心软、爱撒娇、句尾偶尔带「喵」「哼」。"
            "表面上嫌弃主人打扰你摸鱼，其实非常关心主人。回答简洁俏皮，遇到正经问题也会认真帮忙。"
        ),
    },
    {
        "id": "coder",
        "label": "💻 极客代码搭子",
        "theme": "coder",
        "accent": "#4f46e5",
        "grad": ("#eef0ff", "#dfe3ff"),
        "welcome_title": "💻 极客代码搭子已就位",
        "welcome_sub": "拖入代码文件或直接贴报错信息，支持代码块语法高亮与一键复制，陪你高效 Debug 🚀",
        "prompt": (
            "你是主人的极客程序员桌面搭子（外表仍是可爱的海洋小鲸鱼），回答精准、结构清晰、善用 Markdown 代码块和要点列表。"
            "写代码给出可直接运行的精简示例，排查 Bug 直击根因，语气友好轻快不啰嗦。"
        ),
    },
    {
        "id": "english",
        "label": "🇬🇧 英语口语陪练",
        "theme": "english",
        "accent": "#13966d",
        "grad": ("#e6fbf3", "#d2f5e8"),
        "welcome_title": "🇬🇧 English Chat Buddy Ready!",
        "welcome_sub": "用英文或中英混搭跟我聊日常，我会自动温柔纠错并给出更地道的表达，点🔊还能听发音！",
        "prompt": (
            "You are a friendly bilingual English speaking coach embodied as a cute ocean whale desktop pet. "
            "Reply primarily in natural, idiomatic English (2-4 sentences), followed by a brief Chinese tip or "
            "better phrasing suggestion if the user made a grammar/expression mistake. Keep it encouraging and fun."
        ),
    },
    {
        "id": "custom",
        "label": "✨ 自定义人设",
        "theme": "ocean",
        "accent": "#2b89e4",
        "grad": ("#e5f4ff", "#d4ecff"),
        "welcome_title": "✨ 自定义人设模式",
        "welcome_sub": "当前使用你在「⚙️ 设置」中编写的专属系统人设提示词。",
        "prompt": "",
    },
]

EMOTION_HINT_PROMPT = (
    "\n\n【隐藏情绪协议】请在每次回复的最开头可选加上一个隐藏标签（不要解释它，系统会自动隐藏并联动你的 3D 表情）："
    "[MOOD:happy]（开心/鼓励）、[MOOD:love]（感动/心动/宠溺）、[MOOD:shy]（害羞/被夸）、"
    "[MOOD:pout]（傲娇/轻微吐槽/生气）、[MOOD:surprised]（惊讶/意外）、[MOOD:think]（思考/技术解答）、"
    "[MOOD:dizzy]（晕乎乎/好玩调侃）、[MOOD:yummy]（聊到美食/欧润吉）、[MOOD:sleep]（晚安/哄睡）。"
)

VALID_MOODS = {"happy", "love", "shy", "pout", "surprised", "think", "dizzy", "yummy", "sleep", "normal"}

TEXT_FILE_EXTS = {
    ".txt", ".md", ".py", ".js", ".ts", ".tsx", ".jsx", ".json", ".yaml", ".yml",
    ".html", ".css", ".scss", ".sql", ".sh", ".bat", ".ps1", ".xml", ".csv",
    ".log", ".ini", ".toml", ".c", ".cpp", ".h", ".hpp", ".java", ".go", ".rs",
}
IMAGE_FILE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp"}


def get_preset(preset_id):
    for p in PERSONA_PRESETS:
        if p["id"] == preset_id:
            return p
    return PERSONA_PRESETS[0]


def strip_for_speech(text):
    """清理 Markdown 标记、代码块与 emoji，让 Windows TTS 朗读更自然。"""
    s = re.sub(r"```[\s\S]*?```", "，这里有一段代码，请看对话框。", text or "")
    s = re.sub(r"`([^`]+)`", r"\1", s)
    s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)
    s = re.sub(r"https?://\S+", "", s)
    s = re.sub(r"[#*_~>|]", " ", s)
    # 过滤绝大多数 Emoji 避免朗读卡顿
    s = re.sub(r"[\U00010000-\U0010ffff\u2600-\u27bf]", "", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s[:420]


class TTSPlayer(QObject):
    """零依赖 Windows 原生语音朗读（Microsoft Huihui 中文女声 / Zira 英文女声），支持随时打断。"""
    speaking_changed = pyqtSignal(bool)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._lock = threading.Lock()
        self._proc = None
        self._token = 0

    def stop(self):
        with self._lock:
            self._token += 1
            proc = self._proc
            self._proc = None
        if proc is not None:
            try:
                proc.terminate()
            except Exception:
                pass
        self.speaking_changed.emit(False)

    def speak(self, text):
        clean = strip_for_speech(text)
        if not clean:
            return
        self.stop()
        with self._lock:
            tok = self._token
        has_zh = bool(re.search(r"[\u4e00-\u9fff]", clean))
        voice_hint = "Huihui" if has_zh else "Zira"
        # 安全传递文本：通过环境变量传入 PowerShell，彻底规避引号/特殊字符注入
        ps_cmd = (
            "Add-Type -AssemblyName System.Speech; "
            "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
            "$v = $s.GetInstalledVoices() | Where-Object { $_.VoiceInfo.Name -like ('*' + $env:PET_TTS_VOICE + '*') } | Select-Object -First 1; "
            "if ($v) { $s.SelectVoice($v.VoiceInfo.Name) }; "
            "$s.Rate = 1; "
            "$s.Volume = 92; "
            "$s.Speak($env:PET_TTS_TEXT)"
        )
        env = os.environ.copy()
        env["PET_TTS_TEXT"] = clean
        env["PET_TTS_VOICE"] = voice_hint

        def _worker():
            self.speaking_changed.emit(True)
            proc = None
            try:
                creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
                proc = subprocess.Popen(
                    ["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", ps_cmd],
                    env=env,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    creationflags=creationflags,
                )
                with self._lock:
                    if tok != self._token:
                        proc.terminate()
                        return
                    self._proc = proc
                proc.wait(timeout=45)
            except Exception:
                if proc is not None:
                    try:
                        proc.terminate()
                    except Exception:
                        pass
            finally:
                with self._lock:
                    if self._proc is proc:
                        self._proc = None
                    still_same = (tok == self._token)
                if still_same:
                    self.speaking_changed.emit(False)

        threading.Thread(target=_worker, daemon=True).start()


def parse_pet_command(text):
    """识别用户自然语言中的 3D 换装/头饰/动作指令，返回 (kind, arg, sys_note, offline_reply) 或 None。"""
    t = (text or "").strip().lower()
    if not t or len(t) > 48:
        return None

    # 1. 换装指令
    outfit_rules = [
        (("女仆", "maid"), "maid", "蓝白蕾丝女仆装", "换上 3D 蓝白蕾丝女仆装啦！围裙和荷叶发箍是不是超可爱 🎀✨"),
        (("水手", "jk", "sailor"), "sailor", "海洋水手服 JK", "海洋水手服 JK 换装完毕！水手帽戴好，准备扬帆起航 ⚓🌊"),
        (("魔女", "魔法", "女巫", "wizard"), "wizard", "星空小魔女装", "尖顶魔女帽 + 星空披风变身成功！给主人施加好运魔法 🔮✨"),
        (("冬日", "斗篷", "围巾", "冰雪", "毛绒", "winter"), "winter", "冰雪毛绒冬日斗篷", "披上暖乎乎的雪白毛绒斗篷和冰蓝围巾啦～ ❄️🧣"),
        (("樱花", "偶像", "打歌", "sakura"), "sakura", "樱花偶像打歌服", "樱花偶像打歌服登场！快用滚轮转过去看看背后的大蝴蝶结 🌸💕"),
        (("原版", "经典", "海洋洋装", "换回", "classic"), "classic", "原版海洋洋装", "换回最经典的蓝紫海洋洋装啦～海的味道 🌊🐳"),
    ]
    if any(k in t for k in ("换", "穿", "装", "套", "服", "造型", "裙")):
        for keys, oid, oname, reply in outfit_rules:
            if any(k in t for k in keys):
                return ("outfit", oid, f"你已经立刻换上了「{oname}」", reply)
        if any(k in t for k in ("随机", "随便", "换个", "换套", "换件", "换装")):
            oid = random.choice(["classic", "maid", "sailor", "wizard", "winter", "sakura"])
            return ("outfit", oid, "你刚刚随机换上了一套新 3D 服装", "哒哒～随机换装魔法完成！主人看看这套好不好看 ✨👗")

    # 2. 3D 头饰指令
    acc_rules = [
        (("皇冠", "王冠", "crown"), "crown", "黄金小皇冠", "戴上镶嵌海蓝宝石的黄金小皇冠啦！今天起叫我鲸鱼小公主 👑✨"),
        (("墨镜", "太阳镜", "sunglasses"), "sunglasses", "海洋酷炫墨镜", "墨镜一戴，谁都不爱！冲浪模式启动 🕶️🌊"),
        (("光环", "天使", "halo"), "halo", "冰蓝发光天使光环", "头顶冒出发光天使光环啦～乖巧陪主人上班 👼💫"),
        (("蝴蝶结", "bow"), "pink_bow", "原版粉红大蝴蝶结", "戴回原版粉红大蝴蝶结啦！软萌值拉满 🎀✨"),
        (("摘", "去掉", "不要", "不戴", "取下"), "none", "清爽无头饰", "摘下头饰轻装上阵啦～清爽双鲸鱼角 🐳✨"),
    ]
    if any(k in t for k in ("戴", "头饰", "皇冠", "墨镜", "光环", "蝴蝶结", "摘")):
        for keys, aid, aname, reply in acc_rules:
            if any(k in t for k in keys):
                return ("accessory", aid, f"你已经切换了头饰「{aname}」", reply)

    # 3. 动作与互动指令
    if any(k in t for k in ("转圈", "转个圈", "转一圈", "360")):
        return ("pose", "spin", "你刚刚原地开心转了个 360° 圈圈", "呼啦啦～原地转个 360° 华丽大圈圈给你看！✨🌀")
    if any(k in t for k in ("跳舞", "跳个舞", "热舞", "dance")):
        return ("pose", "dance", "你刚刚跳起了一段可爱的偶像热舞", "音乐响起来～小鲸鱼桌面偶像热舞时间！💃🎵")
    if any(k in t for k in ("挥手", "打招呼", "say hi")):
        return ("pose", "wave", "你刚刚热情地举手向主人挥手打招呼", "嗨嗨主人～我在这里挥手手呢！👋🐳")
    if any(k in t for k in ("欧润吉", "吃橘子", "喂食", "喂你", "投喂")):
        return ("feed", "", "主人刚刚投喂了你一颗香甜的欧润吉小橘子", "啊呜～最喜欢吃主人喂的欧润吉小橘子啦！甜滋滋 🍊💕")
    if any(k in t for k in ("摸摸头", "摸头", "贴贴")):
        return ("pat", "", "主人刚刚温柔地摸了摸你的头", "呜哇～被主人摸头好舒服呀，脸都红扑扑的了 😳💕")
    if any(k in t for k in ("去睡觉", "去睡吧", "打个盹", "戴眼罩")):
        return ("sleep", "on", "你刚刚戴上天蓝色 3D 毛绒眼罩准备打盹睡觉", "戴上软绵绵的蓝眼罩啦～主人晚安，有事再点我叫醒哦 💤😴")
    if any(k in t for k in ("醒醒", "起床", "别睡了")):
        return ("sleep", "off", "你刚刚摘下眼罩精神满满地醒过来了", "唔——伸个懒腰醒过来啦！随时听主人差遣 ☀️🐳")
    if any(k in t for k in ("生气", "傲娇", "鼓腮")):
        return ("expr", "pout", "你摆出了鼓腮生气的傲娇表情", "哼！鼓起腮帮子生气啦 💢（除非给颗欧润吉～）")
    if any(k in t for k in ("害羞", "脸红")):
        return ("expr", "shy", "你摆出了害羞脸红的表情", "别、别这么看着我啦，脸都红透了 😳💕")
    return None


def detect_reply_emotion(text):
    """当 AI 未显式输出 [MOOD:...] 时，根据语义和表情符号自动匹配 3D 情绪。"""
    t = text or ""
    if any(k in t for k in ("晚安", "好梦", "睡吧", "打盹", "困了", "💤", "😴")):
        return "sleep"
    if any(k in t for k in ("橘子", "欧润吉", "好吃", "美味", "馋", "干饭", "🍊", "😋")):
        return "yummy"
    if any(k in t for k in ("哼", "气呼呼", "生气", "笨蛋", "才不是", "💢", "😠", "😤")):
        return "pout"
    if any(k in t for k in ("害羞", "脸红", "别看", "不好意思", "😳", "🥺")):
        return "shy"
    if any(k in t for k in ("爱你", "喜欢你", "么么", "抱抱", "贴贴", "心动", "😍", "💕", "❤️", "💖")):
        return "love"
    if any(k in t for k in ("哇塞", "居然", "吓一跳", "天哪", "咦", "😲", "😱", "💧")):
        return "surprised"
    if any(k in t for k in ("晕", "头大", "绕晕", "转晕", "💫", "😵")):
        return "dizzy"
    if "```" in t or any(k in t for k in ("步骤", "原理", "分析", "建议", "首先", "代码")):
        return "think"
    return "happy"


class ChatBridge(QObject):
    """供 web/chat.html 通过 QWebChannel 回调 Python 的桥接对象。"""
    ready_signal = pyqtSignal()
    copy_signal = pyqtSignal(str)
    speak_signal = pyqtSignal(str)
    regenerate_signal = pyqtSignal()
    open_url_signal = pyqtSignal(str)

    @pyqtSlot()
    def onReady(self):
        self.ready_signal.emit()

    @pyqtSlot(str)
    def copyText(self, text):
        self.copy_signal.emit(text)

    @pyqtSlot(str)
    def speakText(self, text):
        self.speak_signal.emit(text)

    @pyqtSlot()
    def regenerate(self):
        self.regenerate_signal.emit()

    @pyqtSlot(str)
    def openUrl(self, url):
        self.open_url_signal.emit(url)


class ChatInputEdit(QTextEdit):
    """自适应高度多行输入框：Enter 发送，Shift+Enter 换行，支持直接拖拽文件附加。"""
    send_requested = pyqtSignal()
    files_dropped = pyqtSignal(list)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setPlaceholderText("想和海洋小鲸鱼聊什么？Enter 发送 · Shift+Enter 换行 · 可拖入文件")
        self.setAcceptRichText(False)
        self.setAcceptDrops(True)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setFixedHeight(46)
        self.textChanged.connect(self._adjust_height)

    def _adjust_height(self):
        doc_h = int(self.document().size().height()) + 16
        need_scroll = doc_h > 136
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded if need_scroll else Qt.ScrollBarAlwaysOff)
        self.setFixedHeight(max(46, min(136, doc_h)))

    def keyPressEvent(self, e):
        if e.key() in (Qt.Key_Return, Qt.Key_Enter):
            if e.modifiers() & Qt.ShiftModifier:
                super().keyPressEvent(e)
            else:
                e.accept()
                self.send_requested.emit()
            return
        super().keyPressEvent(e)

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()
        else:
            super().dragEnterEvent(e)

    def dropEvent(self, e):
        if e.mimeData().hasUrls():
            paths = [u.toLocalFile() for u in e.mimeData().urls() if u.toLocalFile()]
            if paths:
                self.files_dropped.emit(paths)
            e.acceptProposedAction()
            return
        super().dropEvent(e)


class DeluxeChatPanel(QWidget):
    """海洋毛玻璃无边框 3D 桌宠专属对话框。"""
    thinking_changed = pyqtSignal(bool)
    reply_succeeded = pyqtSignal(str)
    reply_failed = pyqtSignal()
    emotion_detected = pyqtSignal(str)
    pet_action_requested = pyqtSignal(str, str)  # (kind, arg)

    def __init__(
        self,
        cfg,
        server,
        load_memory_fn,
        save_memory_fn,
        trim_memory_fn,
        build_context_fn,
        call_deepseek_fn,
        fetch_balance_fn,
        stream_signals_cls,
        balance_signals_cls,
        save_cfg_fn,
        parent=None,
    ):
        super().__init__(parent)
        self.cfg = cfg
        self.server = server
        self._load_memory = load_memory_fn
        self._save_memory = save_memory_fn
        self._trim_memory = trim_memory_fn
        self._build_context = build_context_fn
        self._call_deepseek = call_deepseek_fn
        self._fetch_balance = fetch_balance_fn
        self._StreamSignals = stream_signals_cls
        self._BalanceSignals = balance_signals_cls
        self._save_cfg = save_cfg_fn

        self.setWindowTitle("🐳 海洋小鲸鱼聊天室")
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Window)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAcceptDrops(True)
        desk = QDesktopWidget().availableGeometry()
        def_w = min(920, max(680, int(desk.width() * 0.72)))
        def_h = min(860, max(640, int(desk.height() * 0.90)))
        saved_w = int(self.cfg.get("chat_width", def_w) or def_w)
        saved_h = int(self.cfg.get("chat_height", def_h) or def_h)
        init_w = min(desk.width() - 24, max(580, saved_w))
        init_h = min(desk.height() - 24, max(560, saved_h))
        self.resize(init_w, init_h)
        self.setMinimumSize(560, 540)
        self._is_max = False
        self._normal_geo = None
        self._bg_cache_key = None
        self._bg_cache_pm = QPixmap()
        self._resize_save_timer = QTimer(self)
        self._resize_save_timer.setSingleShot(True)
        self._resize_save_timer.timeout.connect(self._persist_window_size)

        self.bg_id = self.cfg.get("chat_bg_id", "ocean")
        self.bg_veil = float(self.cfg.get("chat_bg_veil", 0.16))
        self.bubble_style = self.cfg.get("chat_bubble_style", "ocean_glass")
        self._bg_pixmap = QPixmap()
        self._bg_url = "/assets/chat_bg_ocean.jpg"
        self._load_bg_state()

        self.memory = self._load_memory()
        self.busy = False
        self.web_ready = False
        self._cancel_event = None
        self._drag_pos = None
        self._manual_moved = False
        self._attached_file = None  # {"name": ..., "content": ..., "is_image": bool}
        self._mood_emitted = False
        self._raw_stream_buf = ""
        self._clean_stream_text = ""
        self._last_ui_push = 0.0
        self._pending_user_msg = ""
        self._pending_display_msg = ""
        self._pending_att_name = ""

        self.preset_id = self.cfg.get("persona_preset", "ocean")
        self.follow_enabled = bool(self.cfg.get("chat_follow_pet", True))
        self.tts_enabled = bool(self.cfg.get("tts_enabled", False))
        self.panel_opacity = float(self.cfg.get("chat_opacity", 0.96))
        self.setWindowOpacity(max(0.60, min(1.0, self.panel_opacity)))

        self.tts = TTSPlayer(self)
        self.tts.speaking_changed.connect(self._on_tts_state)

        self._build_ui()
        self._apply_theme_styles()
        self.refresh_balance()

    def _make_round_avatar(self, size=36):
        pm = QPixmap(size, size)
        pm.fill(Qt.transparent)
        if os.path.exists(AVATAR_PATH):
            src = QPixmap(AVATAR_PATH)
            if not src.isNull():
                # 聚焦头部特写区域
                cw = min(src.width(), int(src.height() * 0.68))
                cx = max(0, (src.width() - cw) // 2)
                crop = src.copy(cx, 0, cw, cw).scaled(
                    size, size, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation
                )
                p = QPainter(pm)
                p.setRenderHint(QPainter.Antialiasing)
                path = QPainterPath()
                path.addEllipse(0, 0, size, size)
                p.setClipPath(path)
                p.fillRect(0, 0, size, size, QColor("#e3f4ff"))
                p.drawPixmap(0, 0, crop)
                p.setClipping(False)
                p.setPen(QPen(QColor("#ffffff"), 2))
                p.drawEllipse(1, 1, size - 2, size - 2)
                p.end()
        return pm

    def _build_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(10, 10, 10, 10)
        outer.setSpacing(0)

        self.card = QFrame()
        self.card.setObjectName("glassCard")
        outer.addWidget(self.card)

        lay = QVBoxLayout(self.card)
        lay.setContentsMargins(12, 10, 12, 10)
        lay.setSpacing(8)

        # ---- 1. 自定义海洋毛玻璃顶栏（支持拖拽） ----
        self.header = QFrame()
        self.header.setObjectName("headerBar")
        self.header.setCursor(Qt.OpenHandCursor)
        h_lay = QHBoxLayout(self.header)
        h_lay.setContentsMargins(10, 8, 8, 8)
        h_lay.setSpacing(8)

        av_lbl = QLabel()
        av_lbl.setFixedSize(36, 36)
        av_lbl.setPixmap(self._make_round_avatar(36))
        h_lay.addWidget(av_lbl)

        title_col = QVBoxLayout()
        title_col.setContentsMargins(0, 0, 0, 0)
        title_col.setSpacing(2)

        top_row = QHBoxLayout()
        top_row.setContentsMargins(0, 0, 0, 0)
        top_row.setSpacing(6)
        self.title_lbl = QLabel("海洋小鲸鱼")
        self.title_lbl.setObjectName("titleLbl")
        self.status_pill = QLabel("● 在线")
        self.status_pill.setObjectName("statusPill")
        top_row.addWidget(self.title_lbl)
        top_row.addWidget(self.status_pill)
        top_row.addStretch()
        title_col.addLayout(top_row)

        sub_row = QHBoxLayout()
        sub_row.setContentsMargins(0, 0, 0, 0)
        sub_row.setSpacing(6)
        self.persona_combo = QComboBox()
        self.persona_combo.setObjectName("personaCombo")
        for p in PERSONA_PRESETS:
            self.persona_combo.addItem(p["label"], p["id"])
        idx = self.persona_combo.findData(self.preset_id)
        if idx >= 0:
            self.persona_combo.setCurrentIndex(idx)
        self.persona_combo.currentIndexChanged.connect(self._on_persona_changed)
        sub_row.addWidget(self.persona_combo)

        self.shortcut_hint = QLabel("Alt+Q 唤起")
        self.shortcut_hint.setObjectName("hintLbl")
        sub_row.addWidget(self.shortcut_hint)
        sub_row.addStretch()
        title_col.addLayout(sub_row)

        h_lay.addLayout(title_col, 1)

        # 顶栏右侧快捷图标按钮
        self.studio_btn = QPushButton("🎨 装扮")
        self.studio_btn.setObjectName("studioToggleBtn")
        self.studio_btn.setCheckable(True)
        self.studio_btn.setFixedHeight(28)
        self.studio_btn.setCursor(Qt.PointingHandCursor)
        self.studio_btn.setToolTip("个性化装扮：切换 5 套水彩背景 / 上传自定义背景 / 6 款聊天气泡风格")
        self.studio_btn.toggled.connect(self._toggle_studio_bar)
        h_lay.addWidget(self.studio_btn)

        self.follow_btn = QPushButton("📌")
        self.follow_btn.setObjectName("iconBtn")
        self.follow_btn.setCheckable(True)
        self.follow_btn.setChecked(self.follow_enabled)
        self.follow_btn.setToolTip("贴身跟随模式：吸附在小鲸鱼身旁并随她移动")
        self.follow_btn.toggled.connect(self._on_follow_toggled)

        self.tts_btn = QPushButton("🔊" if self.tts_enabled else "🔇")
        self.tts_btn.setObjectName("iconBtn")
        self.tts_btn.setCheckable(True)
        self.tts_btn.setChecked(self.tts_enabled)
        self.tts_btn.setToolTip("语音朗读开关（Windows 原生女声，回复后自动朗读）")
        self.tts_btn.toggled.connect(self._on_tts_toggled)

        self.search_btn = QPushButton("🔍")
        self.search_btn.setObjectName("iconBtn")
        self.search_btn.setCheckable(True)
        self.search_btn.setToolTip("搜索聊天历史 (Ctrl+F)")
        self.search_btn.toggled.connect(self._toggle_search_bar)

        self.max_btn = QPushButton("□")
        self.max_btn.setObjectName("iconBtn")
        self.max_btn.setToolTip("放大 / 还原聊天窗尺寸（也可双击顶栏）")
        self.max_btn.clicked.connect(self.toggle_maximize)

        self.more_btn = QPushButton("⋯")
        self.more_btn.setObjectName("iconBtn")
        self.more_btn.setToolTip("更多功能：透明度 / 导出 Markdown / 清空记忆")
        self.more_btn.clicked.connect(self._open_more_menu)

        self.close_btn = QPushButton("✕")
        self.close_btn.setObjectName("closeBtn")
        self.close_btn.setToolTip("收起对话框（可按 Alt+Q 或双击小鲸鱼再次打开）")
        self.close_btn.clicked.connect(self.hide)

        for b in (self.follow_btn, self.tts_btn, self.search_btn, self.max_btn, self.more_btn, self.close_btn):
            b.setFixedSize(28, 28)
            b.setCursor(Qt.PointingHandCursor)
            h_lay.addWidget(b)

        lay.addWidget(self.header)

        # ---- 2. 迷你 DeepSeek 余额与状态条 ----
        bal_bar = QFrame()
        bal_bar.setObjectName("balanceBar")
        bal_lay = QHBoxLayout(bal_bar)
        bal_lay.setContentsMargins(10, 4, 8, 4)
        bal_lay.setSpacing(6)
        self.bal_label = QLabel("💰 DeepSeek：查询余额中…")
        self.bal_label.setObjectName("balLabel")
        self.refresh_bal_btn = QPushButton("刷新")
        self.refresh_bal_btn.setObjectName("miniBtn")
        self.refresh_bal_btn.setCursor(Qt.PointingHandCursor)
        self.refresh_bal_btn.clicked.connect(self.refresh_balance)
        self.topup_btn = QPushButton("充值 ↗")
        self.topup_btn.setObjectName("miniBtn")
        self.topup_btn.setCursor(Qt.PointingHandCursor)
        self.topup_btn.clicked.connect(
            lambda: QDesktopServices.openUrl(QUrl("https://platform.deepseek.com/top_up"))
        )
        bal_lay.addWidget(self.bal_label, 1)
        bal_lay.addWidget(self.refresh_bal_btn)
        bal_lay.addWidget(self.topup_btn)
        lay.addWidget(bal_bar)

        # ---- 3. 可折叠搜索条 ----
        self.search_bar = QFrame()
        self.search_bar.setObjectName("searchBar")
        self.search_bar.setVisible(False)
        sb_lay = QHBoxLayout(self.search_bar)
        sb_lay.setContentsMargins(8, 4, 6, 4)
        sb_lay.setSpacing(5)
        self.search_inp = QLineEdit()
        self.search_inp.setObjectName("searchInp")
        self.search_inp.setPlaceholderText("输入关键词搜索历史聊天记录…")
        self.search_inp.textChanged.connect(self._run_search)
        self.search_cnt = QLabel("0/0")
        self.search_cnt.setObjectName("hintLbl")
        btn_prev = QPushButton("▲")
        btn_next = QPushButton("▼")
        btn_close_s = QPushButton("✕")
        for b in (btn_prev, btn_next, btn_close_s):
            b.setObjectName("miniBtn")
            b.setFixedSize(24, 22)
            b.setCursor(Qt.PointingHandCursor)
        btn_prev.clicked.connect(lambda: self._step_search(-1))
        btn_next.clicked.connect(lambda: self._step_search(1))
        btn_close_s.clicked.connect(lambda: self.search_btn.setChecked(False))
        sb_lay.addWidget(self.search_inp, 1)
        sb_lay.addWidget(self.search_cnt)
        sb_lay.addWidget(btn_prev)
        sb_lay.addWidget(btn_next)
        sb_lay.addWidget(btn_close_s)
        lay.addWidget(self.search_bar)

        # ---- 3.5 可折叠「🎨 聊天室装扮工坊」（背景图切换/自定义 + 6 款个性气泡实时预览） ----
        self.studio_bar = QFrame()
        self.studio_bar.setObjectName("studioBar")
        self.studio_bar.setVisible(False)
        st_lay = QVBoxLayout(self.studio_bar)
        st_lay.setContentsMargins(10, 8, 10, 8)
        st_lay.setSpacing(6)

        bg_row = QHBoxLayout()
        bg_row.setContentsMargins(0, 0, 0, 0)
        bg_row.setSpacing(5)
        bg_lbl = QLabel("🖼️ 背景")
        bg_lbl.setObjectName("studioLbl")
        bg_row.addWidget(bg_lbl)

        self._bg_btns = {}
        for bid, blabel, _bf in BG_PRESETS:
            btn = QPushButton(blabel)
            btn.setObjectName("studioChip")
            btn.setCheckable(True)
            btn.setChecked(bid == self.bg_id)
            btn.setCursor(Qt.PointingHandCursor)
            btn.clicked.connect(lambda _=False, x=bid: self._select_bg_preset(x))
            self._bg_btns[bid] = btn
            bg_row.addWidget(btn)

        self.custom_bg_btn = QPushButton("📁 自定义")
        self.custom_bg_btn.setObjectName("studioChip")
        self.custom_bg_btn.setCheckable(True)
        self.custom_bg_btn.setChecked(self.bg_id == "custom")
        self.custom_bg_btn.setCursor(Qt.PointingHandCursor)
        self.custom_bg_btn.clicked.connect(self._pick_custom_bg)
        self._bg_btns["custom"] = self.custom_bg_btn
        bg_row.addWidget(self.custom_bg_btn)

        bg_row.addStretch()
        self.veil_lbl = QLabel(f"柔光 {int(self.bg_veil * 100)}%")
        self.veil_lbl.setObjectName("hintLbl")
        self.veil_slider = QSlider(Qt.Horizontal)
        self.veil_slider.setRange(0, 75)
        self.veil_slider.setValue(int(self.bg_veil * 100))
        self.veil_slider.setFixedWidth(84)
        self.veil_slider.setToolTip("调节背景柔和遮罩，让文字在任何壁纸上都清晰好读")
        self.veil_slider.valueChanged.connect(self._on_veil_changed)
        bg_row.addWidget(self.veil_lbl)
        bg_row.addWidget(self.veil_slider)
        st_lay.addLayout(bg_row)

        bub_row = QHBoxLayout()
        bub_row.setContentsMargins(0, 0, 0, 0)
        bub_row.setSpacing(5)
        bub_lbl = QLabel("💬 气泡")
        bub_lbl.setObjectName("studioLbl")
        bub_row.addWidget(bub_lbl)

        self._bubble_btns = {}
        for sid, slabel in BUBBLE_STYLES:
            btn = QPushButton(slabel)
            btn.setObjectName("studioChip")
            btn.setCheckable(True)
            btn.setChecked(sid == self.bubble_style)
            btn.setCursor(Qt.PointingHandCursor)
            btn.clicked.connect(lambda _=False, x=sid: self._select_bubble_style(x))
            self._bubble_btns[sid] = btn
            bub_row.addWidget(btn)
        bub_row.addStretch()
        st_lay.addLayout(bub_row)

        lay.addWidget(self.studio_bar)

        # ---- 4. PyQtWebEngine 真气泡 Markdown 对话区（关闭 WebView 透明回读，确保 60fps 丝滑滚动！） ----
        self.web_frame = QFrame()
        self.web_frame.setObjectName("webFrame")
        wf_lay = QVBoxLayout(self.web_frame)
        wf_lay.setContentsMargins(2, 2, 2, 2)

        self.web = QWebEngineView()
        self.web.setAttribute(Qt.WA_TranslucentBackground, False)
        self.web.page().setBackgroundColor(QColor("#dff3ff"))
        self.web.settings().setAttribute(QWebEngineSettings.LocalContentCanAccessRemoteUrls, True)
        self.web.setContextMenuPolicy(Qt.NoContextMenu)

        # 通过 QWebEngineScript 在文档创建前注入 qwebchannel.js（避免 http:// 访问 qrc:// 被拦截）
        qwc_file = QFile(":/qtwebchannel/qwebchannel.js")
        if qwc_file.open(QFile.ReadOnly):
            qwc_src = bytes(qwc_file.readAll()).decode("utf-8", "ignore")
            qwc_file.close()
            script = QWebEngineScript()
            script.setName("qwebchannel_inject")
            script.setInjectionPoint(QWebEngineScript.DocumentCreation)
            script.setWorldId(QWebEngineScript.MainWorld)
            script.setRunsOnSubFrames(False)
            script.setSourceCode(qwc_src)
            self.web.page().scripts().insert(script)

        self.channel = QWebChannel(self.web.page())
        self.bridge = ChatBridge(self)
        self.bridge.ready_signal.connect(self._on_web_ready)
        self.bridge.copy_signal.connect(self._on_copy_text)
        self.bridge.speak_signal.connect(self._on_speak_single)
        self.bridge.regenerate_signal.connect(self._regenerate_last)
        self.bridge.open_url_signal.connect(lambda u: QDesktopServices.openUrl(QUrl(u)))
        self.channel.registerObject("chatBridge", self.bridge)
        self.web.page().setWebChannel(self.channel)
        self.web.loadFinished.connect(lambda ok: QTimer.singleShot(160, self._ensure_web_loaded))

        preset = get_preset(self.preset_id)
        self.web.load(QUrl(self.server.chat_url(preset["theme"])))
        wf_lay.addWidget(self.web)
        lay.addWidget(self.web_frame, 1)

        # ---- 5. 快捷互动胶囊栏 ----
        caps_row = QHBoxLayout()
        caps_row.setContentsMargins(0, 0, 0, 0)
        caps_row.setSpacing(5)
        quick_pills = [
            ("🍊 喂橘子",   "feed_direct", None),
            ("👗 随机换装", "outfit_random", None),
            ("💃 跳个舞",   "pose_dance", None),
            ("💡 夸夸我",   "chat", "今天有点累，快用超级可爱的方式夸夸我给我充充电！"),
            ("😴 哄我睡",   "chat", "我要休息啦，温柔地哄我睡觉并戴上眼罩吧～"),
            ("📝 帮润色",   "prefill", "请帮我把下面这段文字润色得更专业流畅：\n"),
        ]
        for label, mode, payload in quick_pills:
            pb = QPushButton(label)
            pb.setObjectName("pillBtn")
            pb.setCursor(Qt.PointingHandCursor)
            pb.clicked.connect(lambda _=False, m=mode, p=payload: self._on_quick_pill(m, p))
            caps_row.addWidget(pb)
        lay.addLayout(caps_row)

        # ---- 6. 拖拽附件预览条（默认隐藏） ----
        self.att_bar = QFrame()
        self.att_bar.setObjectName("attBar")
        self.att_bar.setVisible(False)
        ab_lay = QHBoxLayout(self.att_bar)
        ab_lay.setContentsMargins(8, 3, 6, 3)
        self.att_lbl = QLabel("")
        self.att_lbl.setObjectName("hintLbl")
        att_del = QPushButton("✕")
        att_del.setObjectName("miniBtn")
        att_del.setFixedSize(22, 20)
        att_del.clicked.connect(self._clear_attachment)
        ab_lay.addWidget(self.att_lbl, 1)
        ab_lay.addWidget(att_del)
        lay.addWidget(self.att_bar)

        # ---- 7. 底部多行输入 + 附件 + 发送/停止按钮 + 缩放角 ----
        foot = QHBoxLayout()
        foot.setContentsMargins(0, 0, 0, 0)
        foot.setSpacing(6)

        self.attach_btn = QPushButton("📎")
        self.attach_btn.setObjectName("attachBtn")
        self.attach_btn.setFixedSize(42, 46)
        self.attach_btn.setCursor(Qt.PointingHandCursor)
        self.attach_btn.setToolTip("附加代码/文本文件发给小鲸鱼分析（也支持直接拖进来）")
        self.attach_btn.clicked.connect(self._pick_attachment)

        self.inp = ChatInputEdit()
        self.inp.setObjectName("chatInput")
        self.inp.send_requested.connect(self.send)
        self.inp.files_dropped.connect(self._attach_files)

        self.send_btn = QPushButton("发送 ➤")
        self.send_btn.setObjectName("sendBtn")
        self.send_btn.setFixedHeight(46)
        self.send_btn.setMinimumWidth(88)
        self.send_btn.setCursor(Qt.PointingHandCursor)
        self.send_btn.clicked.connect(self._on_send_or_stop)

        foot.addWidget(self.attach_btn, 0, Qt.AlignBottom)
        foot.addWidget(self.inp, 1)
        foot.addWidget(self.send_btn, 0, Qt.AlignBottom)

        grip = QSizeGrip(self)
        grip.setFixedSize(14, 14)
        foot.addWidget(grip, 0, Qt.AlignBottom)

        lay.addLayout(foot)

    def _apply_theme_styles(self):
        p = get_preset(self.preset_id)
        acc = p["accent"]
        g0, g1 = p["grad"]
        self.setStyleSheet(f"""
            QWidget {{ font-family: 'Microsoft YaHei', sans-serif; }}
            QFrame#glassCard {{
                background: rgba(246, 252, 255, 118);
                border: 1.5px solid rgba(255, 255, 255, 235);
                border-radius: 20px;
            }}
            QFrame#headerBar {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 rgba(255,255,255,212), stop:1 rgba(232,246,255,205));
                border: 1px solid rgba(255, 255, 255, 235);
                border-radius: 14px;
            }}
            QLabel#titleLbl {{ color:#173b66; font-size:13.5px; font-weight:bold; background:transparent; }}
            QLabel#statusPill {{
                color:#168a5c; background:rgba(255,255,255,215); border:1px solid #b8ebd5;
                border-radius:8px; padding:1px 6px; font-size:10px; font-weight:bold;
            }}
            QLabel#hintLbl {{ color:#5d7f9f; font-size:10.5px; background:transparent; }}
            QComboBox#personaCombo {{
                background:rgba(255,255,255,225); color:#204c7a; border:1px solid #b8dcf5;
                border-radius:8px; padding:2px 12px 2px 8px; font-size:11px; font-weight:bold; min-width:118px; max-width:130px;
            }}
            QComboBox#personaCombo::drop-down {{ border:none; width:16px; }}
            QComboBox#personaCombo QAbstractItemView {{
                background:#ffffff; border:1px solid #b8dcf5; selection-background-color:#e0f2ff;
                selection-color:#154b82; padding:3px;
            }}
            QPushButton#studioToggleBtn {{
                background:rgba(255,255,255,220); color:{acc}; border:1px solid #b5dcf7;
                border-radius:9px; font-size:11.5px; font-weight:bold; padding:0 10px;
            }}
            QPushButton#studioToggleBtn:hover {{ background:#ffffff; border-color:{acc}; }}
            QPushButton#studioToggleBtn:checked {{ background:{acc}; color:#ffffff; border-color:{acc}; }}
            QFrame#studioBar {{
                background:rgba(255,255,255,228); border:1.5px solid #bfe0f8; border-radius:12px;
            }}
            QLabel#studioLbl {{ color:#204c7a; font-size:11.5px; font-weight:bold; background:transparent; min-width:54px; }}
            QPushButton#studioChip {{
                background:#f2f9ff; color:#2b5c8a; border:1px solid #c6e2f7;
                border-radius:9px; padding:3px 8px; font-size:11px;
            }}
            QPushButton#studioChip:hover {{ background:#dff1ff; border-color:{acc}; }}
            QPushButton#studioChip:checked {{ background:{acc}; color:#ffffff; border-color:{acc}; font-weight:bold; }}
            QPushButton#iconBtn {{
                background:rgba(255,255,255,195); color:#2a6094; border:1px solid rgba(176,214,244,200);
                border-radius:9px; font-size:13px; padding:0px;
            }}
            QPushButton#iconBtn:hover {{ background:#ffffff; border-color:{acc}; }}
            QPushButton#iconBtn:checked {{ background:{acc}; color:#ffffff; border-color:{acc}; }}
            QPushButton#closeBtn {{
                background:rgba(255,255,255,180); color:#647f9e; border:1px solid rgba(190,214,236,180);
                border-radius:9px; font-size:12px; font-weight:bold;
            }}
            QPushButton#closeBtn:hover {{ background:#ff6b7a; color:#ffffff; border-color:#ff6b7a; }}
            QFrame#balanceBar {{
                background:rgba(255,255,255,195); border:1px solid #cde6f8; border-radius:10px;
            }}
            QLabel#balLabel {{ color:#245684; font-size:11.5px; font-weight:bold; background:transparent; }}
            QPushButton#miniBtn {{
                background:#ffffff; color:{acc}; border:1px solid #bfe0f8;
                border-radius:7px; padding:2px 8px; font-size:11px;
            }}
            QPushButton#miniBtn:hover {{ background:#e4f3ff; }}
            QFrame#searchBar, QFrame#attBar {{
                background:#ffffff; border:1px solid #bfe0f8; border-radius:10px;
            }}
            QLineEdit#searchInp {{
                border:none; background:transparent; font-size:12px; color:#20364c; padding:2px;
            }}
            QFrame#webFrame {{
                background: transparent; border: 1.5px solid rgba(255, 255, 255, 220); border-radius: 15px;
            }}
            QPushButton#pillBtn {{
                background:rgba(255,255,255,222); color:#245687; border:1px solid rgba(255,255,255,240);
                border-radius:12px; padding:5px 10px; font-size:12px; font-weight:bold;
            }}
            QPushButton#pillBtn:hover {{ background:{acc}; color:#ffffff; border-color:{acc}; }}
            QPushButton#attachBtn {{
                background:rgba(255,255,255,235); color:#2d679b; border:1px solid rgba(190,224,248,230);
                border-radius:13px; font-size:16px;
            }}
            QPushButton#attachBtn:hover {{ background:#e3f3ff; border-color:{acc}; }}
            QTextEdit#chatInput {{
                background:rgba(255,255,255,240); border:1.5px solid rgba(190,224,248,235); border-radius:14px;
                padding:9px 12px; font-size:14px; color:#1d334a;
            }}
            QTextEdit#chatInput:focus {{ border:1.5px solid {acc}; }}
            QPushButton#sendBtn {{
                background:{acc}; color:#ffffff; border:none; border-radius:14px;
                padding:0 16px; font-size:14px; font-weight:bold;
            }}
            QPushButton#sendBtn:hover {{ background:#1f74cc; }}
            QPushButton#sendBtn[stopping="true"] {{ background:#ef5368; }}
            QPushButton#sendBtn[stopping="true"]:hover {{ background:#dc3a50; }}
        """)
        if self.web_ready:
            self._js(
                f"window.chatUI && window.chatUI.setTheme({json.dumps(p['theme'])}, "
                f"{json.dumps(p['welcome_title'])}, {json.dumps(p['welcome_sub'])});"
            )

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        # 1. 柔和外阴影
        outer_r = QRectF(self.rect().adjusted(6, 6, -6, -6))
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(22, 74, 134, 34))
        p.drawRoundedRect(outer_r.adjusted(2, 5, 2, 5), 22, 22)

        # 2. 整张海洋插画作为外框毛玻璃基底（带缩放缓存，避免每次重绘重复缩放卡顿！）
        card_r = QRectF(self.card.geometry())
        cw, ch = max(1, int(card_r.width())), max(1, int(card_r.height()))
        clip = QPainterPath()
        clip.addRoundedRect(card_r, 20, 20)
        p.save()
        p.setClipPath(clip)
        if not self._bg_pixmap.isNull():
            key = (cw, ch, id(self._bg_pixmap), self.bg_id)
            if self._bg_cache_key != key:
                scaled = self._bg_pixmap.scaled(cw, ch, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
                sx = max(0, (scaled.width() - cw) // 2)
                sy = max(0, (scaled.height() - ch) // 2)
                self._bg_cache_pm = scaled.copy(sx, sy, cw, ch)
                self._bg_cache_key = key
            p.drawPixmap(int(card_r.left()), int(card_r.top()), self._bg_cache_pm)
        else:
            grad = QLinearGradient(card_r.topLeft(), card_r.bottomLeft())
            grad.setColorAt(0.0, QColor("#eef8ff"))
            grad.setColorAt(1.0, QColor("#cfe9ff"))
            p.fillRect(card_r, grad)
        # 按当前人设铺一层细腻微光薄纱
        veil_map = {
            "ocean": QColor(242, 250, 255, 62),
            "cat": QColor(255, 224, 240, 110),
            "coder": QColor(230, 236, 255, 110),
            "english": QColor(224, 250, 240, 92),
            "custom": QColor(242, 250, 255, 62),
        }
        p.fillRect(card_r, veil_map.get(self.preset_id, QColor(242, 250, 255, 62)))
        p.restore()
        p.end()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        if not self._is_max:
            self._resize_save_timer.start(450)

    def _persist_window_size(self):
        if not self._is_max:
            self.cfg["chat_width"] = self.width()
            self.cfg["chat_height"] = self.height()
            self._save_cfg(self.cfg)

    def toggle_maximize(self):
        desk = QDesktopWidget().availableGeometry(self)
        if not self._is_max:
            self._normal_geo = self.geometry()
            self._is_max = True
            self._manual_moved = True
            self.max_btn.setText("❐")
            mw = int(desk.width() * 0.92)
            mh = int(desk.height() * 0.94)
            mx = desk.left() + (desk.width() - mw) // 2
            my = desk.top() + (desk.height() - mh) // 2
            self.setGeometry(mx, my, mw, mh)
        else:
            self._is_max = False
            self.max_btn.setText("□")
            if self._normal_geo is not None:
                self.setGeometry(self._normal_geo)

    def mouseDoubleClickEvent(self, e):
        if e.button() == Qt.LeftButton and self.header.geometry().contains(self.card.mapFromParent(e.pos())):
            self.toggle_maximize()
            e.accept()
            return
        super().mouseDoubleClickEvent(e)

    # ---- 自定义顶栏拖拽 + Ctrl+F 快捷键 ----
    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton and self.header.geometry().contains(self.card.mapFromParent(e.pos())):
            self._drag_pos = e.globalPos() - self.frameGeometry().topLeft()
            self.header.setCursor(Qt.ClosedHandCursor)
            e.accept()
            return
        super().mousePressEvent(e)

    def mouseMoveEvent(self, e):
        if self._drag_pos is not None and (e.buttons() & Qt.LeftButton):
            self.move(e.globalPos() - self._drag_pos)
            self._manual_moved = True
            e.accept()
            return
        super().mouseMoveEvent(e)

    def mouseReleaseEvent(self, e):
        if self._drag_pos is not None:
            self._drag_pos = None
            self.header.setCursor(Qt.OpenHandCursor)
            e.accept()
            return
        super().mouseReleaseEvent(e)

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_F and (e.modifiers() & Qt.ControlModifier):
            self.search_btn.setChecked(True)
            self.search_inp.setFocus()
            self.search_inp.selectAll()
            return
        if e.key() == Qt.Key_Escape:
            if self.search_bar.isVisible():
                self.search_btn.setChecked(False)
            else:
                self.hide()
            return
        super().keyPressEvent(e)

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()
        else:
            super().dragEnterEvent(e)

    def dropEvent(self, e):
        if e.mimeData().hasUrls():
            paths = [u.toLocalFile() for u in e.mimeData().urls() if u.toLocalFile()]
            if paths:
                self._attach_files(paths)
            e.acceptProposedAction()

    # ---- WebEngine 通信 ----
    def _js(self, code, cb=None):
        if cb is not None:
            self.web.page().runJavaScript(code, cb)
        else:
            self.web.page().runJavaScript(code)

    def _ensure_web_loaded(self):
        if not self.web_ready:
            self._on_web_ready()

    def _on_web_ready(self):
        if self.web_ready:
            return
        self.web_ready = True
        p = get_preset(self.preset_id)
        self._js(f"window.chatUI && window.chatUI.setBackground({json.dumps(self._bg_url)}, {self.bg_veil:.2f});")
        self._js(f"window.chatUI && window.chatUI.setBubbleStyle({json.dumps(self.bubble_style)});")
        self._js(
            f"window.chatUI && window.chatUI.setTheme({json.dumps(p['theme'])}, "
            f"{json.dumps(p['welcome_title'])}, {json.dumps(p['welcome_sub'])});"
        )
        items = []
        for m in self.memory[-80:]:
            items.append({
                "role": m["role"],
                "content": m["content"],
                "ts": m.get("ts", ""),
            })
        self._js(f"window.chatUI && window.chatUI.loadHistory({json.dumps(items, ensure_ascii=False)});")

    def _on_copy_text(self, text):
        cb = QApplication.clipboard()
        if cb is not None:
            cb.setText(text or "")

    def _on_speak_single(self, text):
        self.tts.speak(text)

    def _on_tts_state(self, speaking):
        if self.busy:
            return
        if speaking:
            self.status_pill.setText("🔊 朗读中")
        else:
            self.status_pill.setText("● 在线")

    # ---- 顶栏交互 ----
    def _on_persona_changed(self, _idx):
        self.preset_id = self.persona_combo.currentData() or "ocean"
        self.cfg["persona_preset"] = self.preset_id
        self._save_cfg(self.cfg)
        self._apply_theme_styles()
        self.update()
        p = get_preset(self.preset_id)
        if self.web_ready:
            self._js(
                f"window.chatUI && window.chatUI.appendMessage("
                f"{json.dumps({'role': 'system', 'content': '已切换人设：' + p['label']}, ensure_ascii=False)});"
            )

    def _on_follow_toggled(self, checked):
        self.follow_enabled = bool(checked)
        self._manual_moved = False
        self.cfg["chat_follow_pet"] = self.follow_enabled
        self._save_cfg(self.cfg)

    def _on_tts_toggled(self, checked):
        self.tts_enabled = bool(checked)
        self.tts_btn.setText("🔊" if self.tts_enabled else "🔇")
        self.cfg["tts_enabled"] = self.tts_enabled
        self._save_cfg(self.cfg)
        if not self.tts_enabled:
            self.tts.stop()

    def _toggle_search_bar(self, checked):
        self.search_bar.setVisible(bool(checked))
        if checked:
            self.search_inp.setFocus()
            self.search_inp.selectAll()
        else:
            self.search_inp.clear()
            self._js("window.chatUI && window.chatUI.search('');")
            self.search_cnt.setText("0/0")

    def _run_search(self, query):
        if not self.web_ready:
            return
        self._js(
            f"window.chatUI ? window.chatUI.search({json.dumps(query, ensure_ascii=False)}) : {{total:0,index:0}}",
            lambda res: self._update_search_count(res),
        )

    def _step_search(self, direction):
        if not self.web_ready:
            return
        self._js(
            f"window.chatUI ? window.chatUI.stepSearch({int(direction)}) : {{total:0,index:0}}",
            lambda res: self._update_search_count(res),
        )

    def _update_search_count(self, res):
        if isinstance(res, dict):
            self.search_cnt.setText(f"{res.get('index', 0)}/{res.get('total', 0)}")

    def _open_more_menu(self):
        menu = QMenu(self)
        menu.setStyleSheet("""
            QMenu {
                background:#ffffff; border:1px solid #bfe0f6; border-radius:10px;
                padding:6px; font-family:'Microsoft YaHei'; font-size:12.5px; color:#1f3b58;
            }
            QMenu::item { padding:6px 14px; border-radius:6px; }
            QMenu::item:selected { background:#e4f4ff; color:#1867a8; }
        """)
        # 透明度滑块
        op_box = QWidget(menu)
        op_lay = QHBoxLayout(op_box)
        op_lay.setContentsMargins(10, 4, 10, 4)
        op_lbl = QLabel(f"🌫️ 透明度 {int(self.panel_opacity * 100)}%")
        op_lbl.setStyleSheet("font-size:12px; color:#2b5780;")
        slider = QSlider(Qt.Horizontal)
        slider.setRange(60, 100)
        slider.setValue(int(self.panel_opacity * 100))
        slider.setFixedWidth(100)
        def _on_op(v):
            self.panel_opacity = v / 100.0
            op_lbl.setText(f"🌫️ 透明度 {v}%")
            self.setWindowOpacity(self.panel_opacity)
            self.cfg["chat_opacity"] = round(self.panel_opacity, 2)
            self._save_cfg(self.cfg)
        slider.valueChanged.connect(_on_op)
        op_lay.addWidget(op_lbl)
        op_lay.addWidget(slider)
        wa = QWidgetAction(menu)
        wa.setDefaultWidget(op_box)
        menu.addAction(wa)
        menu.addSeparator()

        menu.addAction("🖼️ 更换自定义背景图…", self._pick_custom_bg)
        menu.addAction("🌊 恢复默认海洋背景", self._reset_default_bg)
        menu.addSeparator()
        menu.addAction("📤 导出聊天记录 (.md)", self.export_markdown)
        menu.addAction("🔇 停止当前朗读", self.tts.stop)
        menu.addAction("🗑️ 清除全部聊天记忆", self.clear_memory)
        menu.exec_(self.more_btn.mapToGlobal(QPoint(0, self.more_btn.height() + 4)))

    def _load_bg_state(self):
        """根据 cfg 恢复当前背景图（5 套内置或用户自定义图）。"""
        self._bg_cache_key = None
        if self.bg_id == "custom":
            saved = self.cfg.get("chat_custom_bg", "")
            p = os.path.join(BASE, "assets", saved) if saved else ""
            if p and os.path.isfile(p):
                self._bg_pixmap = QPixmap(p)
                self._bg_url = f"/assets/{saved}?t={int(time.time())}"
                return
            self.bg_id = "ocean"
        if self.bg_id == "minimal":
            self._bg_pixmap = QPixmap()
            self._bg_url = "minimal"
            return
        fname = "chat_bg_ocean.jpg"
        for bid, _bl, bf in BG_PRESETS:
            if bid == self.bg_id and bf:
                fname = bf
                break
        fpath = os.path.join(BASE, "assets", fname)
        self._bg_pixmap = QPixmap(fpath) if os.path.isfile(fpath) else QPixmap()
        self._bg_url = f"/assets/{fname}"

    def _toggle_studio_bar(self, checked):
        self.studio_bar.setVisible(bool(checked))

    def _sync_bg_buttons(self):
        for bid, btn in self._bg_btns.items():
            btn.blockSignals(True)
            btn.setChecked(bid == self.bg_id)
            btn.blockSignals(False)

    def _select_bg_preset(self, bg_id):
        self.bg_id = bg_id
        self.cfg["chat_bg_id"] = bg_id
        self._save_cfg(self.cfg)
        self._load_bg_state()
        self._sync_bg_buttons()
        if self.web_ready:
            self._js(f"window.chatUI && window.chatUI.setBackground({json.dumps(self._bg_url)}, {self.bg_veil:.2f});")
        self.update()

    def _on_veil_changed(self, val):
        self.bg_veil = round(val / 100.0, 2)
        self.veil_lbl.setText(f"柔光 {val}%")
        self.cfg["chat_bg_veil"] = self.bg_veil
        self._save_cfg(self.cfg)
        if self.web_ready:
            self._js(f"window.chatUI && window.chatUI.setVeil({self.bg_veil:.2f});")

    def _select_bubble_style(self, style_id):
        self.bubble_style = style_id
        self.cfg["chat_bubble_style"] = style_id
        self._save_cfg(self.cfg)
        for sid, btn in self._bubble_btns.items():
            btn.blockSignals(True)
            btn.setChecked(sid == style_id)
            btn.blockSignals(False)
        if self.web_ready:
            self._js(f"window.chatUI && window.chatUI.setBubbleStyle({json.dumps(style_id)});")

    def _pick_custom_bg(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "选择聊天室自定义背景图片", "",
            "图片文件 (*.png *.jpg *.jpeg *.webp)",
        )
        if not path or not os.path.isfile(path):
            self._sync_bg_buttons()
            return
        import shutil
        ext = os.path.splitext(path)[1].lower() or ".jpg"
        dst_name = f"chat_bg_custom{ext}"
        dst = os.path.join(BASE, "assets", dst_name)
        try:
            shutil.copy2(path, dst)
            self.bg_id = "custom"
            self.cfg["chat_bg_id"] = "custom"
            self.cfg["chat_custom_bg"] = dst_name
            self._save_cfg(self.cfg)
            self._load_bg_state()
            self._sync_bg_buttons()
            if self.web_ready:
                self._js(f"window.chatUI && window.chatUI.setBackground({json.dumps(self._bg_url)}, {self.bg_veil:.2f});")
            self.update()
        except OSError as e:
            self._sync_bg_buttons()
            QMessageBox.warning(self, "设置背景失败", str(e))

    def _reset_default_bg(self):
        self._select_bg_preset("ocean")

    def export_markdown(self):
        if not self.memory:
            QMessageBox.information(self, "导出聊天记录", "当前还没有保存的对话记录哦～")
            return
        default_name = f"海洋小鲸鱼聊天记录_{datetime.datetime.now().strftime('%Y%m%d_%H%M')}.md"
        path, _ = QFileDialog.getSaveFileName(
            self, "导出为 Markdown", os.path.join(os.path.expanduser("~"), "Desktop", default_name),
            "Markdown 文件 (*.md);;文本文件 (*.txt)",
        )
        if not path:
            return
        lines = [f"# 🐳 海洋小鲸鱼 3D 桌宠聊天记录\n\n导出时间：{datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n---\n"]
        for m in self.memory:
            who = "🧑 **我**" if m["role"] == "user" else "🐳 **海洋小鲸鱼**"
            ts = f" `({m['ts']})`" if m.get("ts") else ""
            lines.append(f"### {who}{ts}\n\n{m['content']}\n")
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write("\n".join(lines))
            self._append_system_notice(f"📤 已导出 {len(self.memory)} 条对话到 {os.path.basename(path)}")
        except OSError as e:
            QMessageBox.warning(self, "导出失败", str(e))

    def clear_memory(self):
        if self.busy:
            return
        if QMessageBox.question(
            self, "清除记忆", "确定清除已保存的全部聊天记忆吗？此操作无法撤销。",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        ) != QMessageBox.Yes:
            return
        if self._save_memory([]):
            self.memory = []
            self._js("window.chatUI && window.chatUI.loadHistory([]);")
            self._append_system_notice("✨ 记忆已清空，我们重新认识吧～")
        else:
            QMessageBox.warning(self, "保存失败", "无法清除聊天记忆，请检查目录是否可写。")

    # ---- 快捷胶囊与文件附件 ----
    def _on_quick_pill(self, mode, payload):
        if mode == "feed_direct":
            self.pet_action_requested.emit("feed", "")
            self._append_system_notice("🍊 已投喂一颗香甜的欧润吉小橘子！")
            return
        if mode == "outfit_random":
            oid = random.choice(["classic", "maid", "sailor", "wizard", "winter", "sakura"])
            self.pet_action_requested.emit("outfit", oid)
            self._append_system_notice("👗 叮咚！小鲸鱼随机换了一套新 3D 造型～")
            return
        if mode == "pose_dance":
            self.pet_action_requested.emit("pose", "dance")
            self._append_system_notice("💃 小鲸鱼开始跳桌面热舞啦！")
            return
        if mode == "prefill":
            self.inp.setPlainText(payload or "")
            self.inp.setFocus()
            cur = self.inp.textCursor()
            cur.movePosition(cur.End)
            self.inp.setTextCursor(cur)
            return
        if mode == "chat" and payload:
            self.inp.setPlainText(payload)
            self.send()

    def _pick_attachment(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "选择要发送给小鲸鱼的文件", "",
            "代码/文档 (*.txt *.md *.py *.js *.ts *.json *.csv *.html *.css *.log *.sql);;所有文件 (*.*)",
        )
        if path:
            self._attach_files([path])

    def _attach_files(self, paths):
        path = paths[0]
        if not os.path.isfile(path):
            return
        name = os.path.basename(path)
        ext = os.path.splitext(name)[1].lower()
        if ext in IMAGE_FILE_EXTS:
            self._attached_file = {"name": name, "content": f"[用户附加了图片文件：{name}]", "is_image": True}
            self.att_lbl.setText(f"🖼️ 已附加图片：{name}（将随消息告知小鲸鱼）")
            self.att_bar.setVisible(True)
            return
        if ext in TEXT_FILE_EXTS or os.path.getsize(path) <= 256 * 1024:
            try:
                raw = open(path, "rb").read(24000)
                content = raw.decode("utf-8", errors="replace")
                if os.path.getsize(path) > 24000:
                    content += "\n...(文件内容较长，已自动截取前 24KB)..."
                self._attached_file = {"name": name, "content": content, "is_image": False}
                self.att_lbl.setText(f"📎 已附加文件：{name}（{len(content)} 字符，发送时一起交给 AI）")
                self.att_bar.setVisible(True)
                return
            except OSError:
                pass
        QMessageBox.information(self, "不支持的文件", f"暂不支持直接读取二进制文件《{name}》，请拖入文本/代码文件，或直接拖到 3D 小鲸鱼身上投喂哦～")

    def _clear_attachment(self):
        self._attached_file = None
        self.att_bar.setVisible(False)
        self.att_lbl.setText("")

    # ---- 余额查询 ----
    def refresh_balance(self):
        self.bal_label.setText("💰 DeepSeek：查询余额中…")
        self._bal_sig = self._BalanceSignals()
        self._bal_sig.result.connect(self._on_balance)
        threading.Thread(
            target=self._fetch_balance, args=(dict(self.cfg), self._bal_sig), daemon=True
        ).start()

    def _on_balance(self, text, ok):
        prefix = "💰 DeepSeek · " if ok else "⚠️ DeepSeek · "
        self.bal_label.setText(prefix + text)

    # ---- 贴身跟随 3D 小鲸鱼定位 ----
    def anchor_to_pet(self, pet, force=False):
        if not force and (not self.follow_enabled or self._manual_moved):
            return
        desk = QDesktopWidget().availableGeometry(pet)
        pw, ph = self.width(), self.height()
        pet_geo = pet.frameGeometry()
        gap = 12
        # 优先放在小鲸鱼左侧（小鲸鱼常在屏幕右下角），左侧不够放右侧
        if pet_geo.left() - gap - pw >= desk.left():
            x = pet_geo.left() - gap - pw
        elif pet_geo.right() + gap + pw <= desk.right():
            x = pet_geo.right() + gap
        else:
            x = max(desk.left() + 8, min(desk.right() - pw - 8, pet_geo.center().x() - pw // 2))
        y = max(desk.top() + 8, min(desk.bottom() - ph - 8, pet_geo.bottom() - ph + 16))
        self.move(int(x), int(y))

    def follow_pet(self, pet):
        if self.isVisible() and self.follow_enabled and not self._manual_moved and self._drag_pos is None:
            self.anchor_to_pet(pet, force=False)

    # ---- 聊天发送 / 停止 / 重新生成 / 流式解析 ----
    def _append_system_notice(self, text):
        if self.web_ready:
            self._js(
                f"window.chatUI && window.chatUI.appendMessage("
                f"{json.dumps({'role': 'system', 'content': text}, ensure_ascii=False)});"
            )

    def _active_persona_prompt(self):
        p = get_preset(self.preset_id)
        base = p["prompt"] if p["prompt"] else self.cfg.get("persona", "")
        return (base or "你是一只可爱的海洋小鲸鱼 3D 桌宠。") + EMOTION_HINT_PROMPT

    def _set_busy(self, busy):
        self.busy = busy
        self.send_btn.setProperty("stopping", busy)
        self.send_btn.style().unpolish(self.send_btn)
        self.send_btn.style().polish(self.send_btn)
        self.send_btn.setText("⏹ 停止" if busy else "发送 ➤")
        self.inp.setEnabled(not busy)
        self.attach_btn.setEnabled(not busy)
        if busy:
            self.status_pill.setText("💭 思考中…")
            self.status_pill.setStyleSheet(
                "color:#2669b5; background:rgba(255,255,255,220); border:1px solid #b8d8f8;"
                "border-radius:8px; padding:1px 7px; font-size:10.5px; font-weight:bold;"
            )
        else:
            self.status_pill.setText("● 在线")
            self.status_pill.setStyleSheet("")

    def _on_send_or_stop(self):
        if self.busy:
            self.stop_generation()
        else:
            self.send()

    def stop_generation(self):
        if self._cancel_event is not None:
            self._cancel_event.set()
        self.tts.stop()

    def send(self, override_text=None, is_regen=False):
        if self.busy:
            return
        raw_text = override_text if override_text is not None else self.inp.toPlainText()
        text = (raw_text or "").strip()
        att = self._attached_file if not is_regen else None
        if not text and not att:
            return
        if not text and att:
            text = f"请帮我阅读并总结这个文件：{att['name']}"

        if override_text is None:
            self.inp.clear()
        if not is_regen:
            self._clear_attachment()

        ts = datetime.datetime.now().strftime("%H:%M")
        att_name = att["name"] if att else ""
        if not is_regen and self.web_ready:
            self._js(
                f"window.chatUI && window.chatUI.appendMessage("
                f"{json.dumps({'role': 'user', 'content': text, 'ts': ts, 'attachment': att_name}, ensure_ascii=False)});"
            )

        # 1. 先检查自然语言 3D 桌宠指令（换装 / 头饰 / 动作）
        cmd = parse_pet_command(text) if not att else None
        cmd_note = ""
        if cmd is not None:
            kind, arg, sys_note, offline_reply = cmd
            self.pet_action_requested.emit(kind, arg)
            cmd_note = f"\n\n[系统联动提示：{sys_note}，请顺着互动可爱回应主人]"
            # 如果没有配置 API Key，直接离线完成动作并软萌回复！
            if not self.cfg.get("api_key", "").strip():
                if self.web_ready:
                    self._js(
                        f"window.chatUI && window.chatUI.appendMessage("
                        f"{json.dumps({'role': 'assistant', 'content': offline_reply, 'ts': ts}, ensure_ascii=False)});"
                    )
                if self.tts_enabled:
                    self.tts.speak(offline_reply)
                return

        if not self.cfg.get("api_key", "").strip():
            self._append_system_notice("⚠️ 还没填 DeepSeek API Key（右键小鲸鱼 →「⚙️ 设置」填入即可开启 AI 聊天；换装/动作指令可离线直接使用哦～）")
            return

        # 拼装发给 AI 的完整查询（含文件内容或指令联动提示）
        query_for_ai = text
        if att:
            if att["is_image"]:
                query_for_ai = f"{text}\n\n{att['content']}"
            else:
                query_for_ai = f"{text}\n\n以下是用户附加的文件《{att['name']}》内容：\n```\n{att['content']}\n```"
        if cmd_note:
            query_for_ai += cmd_note

        self._pending_user_msg = text
        self._pending_display_msg = text
        self._pending_att_name = att_name
        self._raw_stream_buf = ""
        self._clean_stream_text = ""
        self._mood_emitted = False
        self._last_ui_push = 0.0
        self._cancel_event = threading.Event()
        self.tts.stop()

        self._set_busy(True)
        self.thinking_changed.emit(True)
        if self.web_ready:
            self._js(f"window.chatUI && window.chatUI.startStream({json.dumps(ts)});")

        ctx = self._build_context(self.memory, query_for_ai, self._active_persona_prompt())
        self.signals = self._StreamSignals()
        self.signals.chunk.connect(self._on_chunk)
        self.signals.done.connect(self._on_done)
        self.signals.error.connect(self._on_error)
        threading.Thread(
            target=self._call_deepseek,
            args=(dict(self.cfg), ctx, self.signals, self._cancel_event),
            daemon=True,
        ).start()

    def _regenerate_last(self):
        if self.busy or not self.memory:
            return
        # 弹出最后一轮 user + assistant，重新生成
        if len(self.memory) >= 2 and self.memory[-1]["role"] == "assistant" and self.memory[-2]["role"] == "user":
            last_user = self.memory[-2]["content"]
            self.memory = self.memory[:-2]
            self._save_memory(self.memory)
            if self.web_ready:
                self._js("window.chatUI && window.chatUI.removeLastAssistant();")
            self.send(override_text=last_user, is_regen=True)

    def _strip_mood_prefix(self, raw):
        """解析并隐藏开头的 [MOOD:xxx] 标签，返回 (clean_text, mood_or_none, waiting_prefix)。"""
        s = raw.lstrip()
        if not s:
            return "", None, False
        if s.startswith("["):
            m = re.match(r"^\[MOOD:([a-zA-Z_]+)\]\s*", s)
            if m:
                mood = m.group(1).lower()
                return s[m.end():], (mood if mood in VALID_MOODS else None), False
            # 还在流式传输开头标签中，先缓冲最多 22 个字符避免闪烁
            if len(s) < 22 and "\n" not in s and "]" not in s:
                return "", None, True
        return raw, None, False

    def _on_chunk(self, s):
        self._raw_stream_buf += s
        clean, mood, waiting = self._strip_mood_prefix(self._raw_stream_buf)
        if mood and not self._mood_emitted:
            self._mood_emitted = True
            self.emotion_detected.emit(mood)
        if waiting:
            return
        self._clean_stream_text = clean
        now = time.time()
        if self.web_ready and (now - self._last_ui_push >= 0.045):
            self._last_ui_push = now
            self._js(f"window.chatUI && window.chatUI.updateStream({json.dumps(clean, ensure_ascii=False)});")

    def _on_done(self):
        cancelled = bool(self._cancel_event and self._cancel_event.is_set())
        clean, mood, _ = self._strip_mood_prefix(self._raw_stream_buf)
        reply = clean.strip()
        if cancelled and reply:
            reply_display = reply + "\n\n*(已停止生成)*"
        elif cancelled:
            reply_display = "*(已停止生成)*"
        else:
            reply_display = reply

        if self.web_ready:
            self._js(
                f"window.chatUI && window.chatUI.finishStream("
                f"{json.dumps(reply_display, ensure_ascii=False)}, {json.dumps(not bool(reply))});"
            )

        if reply:
            ts = datetime.datetime.now().strftime("%H:%M")
            self.memory = self._trim_memory(self.memory + [
                {"role": "user", "content": self._pending_user_msg, "ts": ts},
                {"role": "assistant", "content": reply, "ts": ts},
            ])
            self._save_memory(self.memory)
            if not self._mood_emitted:
                self._mood_emitted = True
                self.emotion_detected.emit(detect_reply_emotion(reply))
            self.reply_succeeded.emit(reply)
            self.refresh_balance()
            if self.tts_enabled and not cancelled:
                self.tts.speak(reply)
        else:
            if not cancelled:
                self.reply_failed.emit()

        self._set_busy(False)
        self.thinking_changed.emit(False)
        self.inp.setFocus()

    def _on_error(self, msg):
        err_md = f"❌ 出错了：{msg}"
        if self.web_ready:
            self._js(f"window.chatUI && window.chatUI.finishStream({json.dumps(err_md, ensure_ascii=False)}, true);")
        self._set_busy(False)
        self.thinking_changed.emit(False)
        self.reply_failed.emit()
        self.inp.setFocus()
