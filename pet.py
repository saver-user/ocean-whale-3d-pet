# -*- coding: utf-8 -*-
"""海洋小萝莉桌宠 v2.0（抖音 DeepSeek 鲸鱼桌宠旗舰版）
核心特性：
- 类 Live2D 局部微动：原图独立摆尾、头顶双蓝鳍弹性、眼球追随鼠标、自然眨眼、说话嘴型微动
- 同形象全身 6 大姿态无缝切换：happy / shy / grab / work / sleep / eat，配合「动势遮断」Q 弹过渡
- 60fps 虚拟弹簧物理：拖拽荡秋千摇摆、拎起悬空挣扎、抛物线甩飞+速度残影+四边反弹+落地挤压
- 分区深度互动：摸头脸红、长按头部持续喷爱心、戳脸果冻撒娇、捏尾巴炸毛、三连击彩带庆祝、拖放桌面文件投喂
- 炫酷氛围与音效：独立 Q 弹带尾巴气泡、爱心/星光/泡泡/五彩纸屑/工作光环、轻快异步交互音效
- DeepSeek AI 深度联动：聊天思考自动切换「抱电脑认真工作」态、完成庆祝、实时账户余额看板
"""
import json
import math
import os
import random
import re
import sys
import threading
import time
import urllib.error
import urllib.request

# ==== Qt 插件与 WebEngine 中文路径隔离 ====
os.environ.setdefault(
    "QTWEBENGINE_CHROMIUM_FLAGS",
    "--enable-webgl --ignore-gpu-blocklist --autoplay-policy=no-user-gesture-required",
)
_BASE = os.path.dirname(os.path.abspath(__file__))
_VENV_ASCII = r"C:\Users\Public\OceanWhalePetRT" if os.path.isdir(r"C:\Users\Public") else os.path.join(os.environ.get("LOCALAPPDATA", _BASE), "OceanWhalePetRT")
if not os.path.exists(_VENV_ASCII):
    try:
        import subprocess as _sp
        _sp.run(["cmd", "/c", "mklink", "/J", _VENV_ASCII, os.path.join(_BASE, ".venv")],
                capture_output=True, check=False)
    except Exception:
        pass
_SITE_ASCII = os.path.join(_VENV_ASCII, "Lib", "site-packages")
if os.path.isdir(_SITE_ASCII) and _SITE_ASCII not in sys.path:
    sys.path.insert(0, _SITE_ASCII)
_QT5_ROOT = os.path.join(_SITE_ASCII if os.path.isdir(_SITE_ASCII) else os.path.join(_BASE, ".venv", "Lib", "site-packages"), "PyQt5", "Qt5")
_QT_BIN = os.path.join(_QT5_ROOT, "bin")
_QT_PLUGINS = os.path.join(_QT5_ROOT, "plugins", "platforms")
if os.path.isdir(_QT_PLUGINS):
    os.environ["QT_QPA_PLATFORM_PLUGIN_PATH"] = _QT_PLUGINS
if os.path.isdir(_QT_BIN):
    _old_path = os.environ.get("PATH", "")
    _clean = os.pathsep.join(
        p for p in _old_path.split(os.pathsep)
        if p and "anaconda" not in p.replace("\\", "/").lower()
    )
    os.environ["PATH"] = _QT_BIN + os.pathsep + _clean

from PyQt5.QtCore import (
    QAbstractNativeEventFilter, QObject, QPoint, QPointF, QRectF, Qt, QTimer,
    QUrl, pyqtSignal,
)
from PyQt5.QtGui import (
    QBrush, QColor, QCursor, QDesktopServices, QFont, QFontMetrics, QIcon,
    QLinearGradient, QPainter, QPainterPath, QPen, QPixmap, QPolygonF,
    QRadialGradient, QTransform,
)
from PyQt5.QtWebEngineWidgets import QWebEngineView
from PyQt5.QtWidgets import (
    QAction, QApplication, QCheckBox, QDesktopWidget, QFrame, QHBoxLayout,
    QLabel, QLineEdit, QMenu, QMessageBox, QPushButton, QSystemTrayIcon,
    QTextEdit, QVBoxLayout, QWidget,
)

from animations import ACTION_CATALOG, ActionChoreographer
from chat_panel import DeluxeChatPanel
from model_hub import (
    LocalAssetServer, MODELS_DIR, ModelHubPanel, WHALE_ACCESSORIES,
    WHALE_OUTFITS, Wardrobe3DPanel, get_accessory_by_id, get_available_models,
    get_model_by_id, get_model_yaw_offset, get_outfit_by_id, load_custom_models,
    open_orig_art_folder, save_custom_models, set_model_yaw_offset,
)
from sound_fx import SoundFX

BASE = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.join(BASE, "assets", "小萝莉_透明.png")
POSES_DIR = os.path.join(BASE, "assets", "poses")
SFX_DIR = os.path.join(BASE, "assets", "sfx")
CFG = os.path.join(BASE, "config.json")
BOND = os.path.join(BASE, "bond.json")
CHAT_MEMORY = os.path.join(BASE, "chat_memory.json")

MEMORY_TOKEN_LIMIT = 300000
REQUEST_TOKEN_LIMIT = 12000
RECENT_PAIRS = 8
RECALL_PAIRS = 5

DEFAULT_CFG = {
    "api_key": "",
    "base_url": "https://api.deepseek.com",
    "model": "deepseek-chat",
    "persona": (
        "你是一只可爱的海洋小萝莉桌宠，蓝白色头发，头上有鲸鱼角，身后有鲸鱼尾巴。"
        "你说话软萌、简短、有好奇心，喜欢海洋和「欧润吉」。每次回复不超过三句话，多用emoji。"
    ),
    "pet_size": 280,
    "sound_enabled": True,
    "model_id": "ocean_whale_3d",
    "outfit_id": "classic",
    "accessory_id": "pink_bow",
    "persona_preset": "ocean",
    "tts_enabled": False,
    "chat_follow_pet": True,
    "chat_opacity": 0.96,
}

EXPRESSION_CATALOG = [
    ("happy",     "✨ 星星眼开心",     "star",     "sparkle",   "眼睛里装满星星啦！今天超开心的 ✨🐳"),
    ("love",      "😍 爱心眼心动",     "heart",    "pat",       "呜哇～满眼都是主人！爱心眼发射 💕😍"),
    ("shy",       "😳 害羞水汪汪脸红", "heart",    "pat",       "别、别一直盯着我看啦…脸都要烧起来了 😳💕"),
    ("pout",      "😠 傲娇鼓腮生气",   "star",     "tail",      "哼！头顶冒生气符号了！快用欧润吉哄我 💢😠"),
    ("surprised", "😲 惊讶冒大汗滴",   "bubble",   "pop",       "咦呀？！吓我一跳，额头都冒汗滴啦 💧😲"),
    ("dizzy",     "😵 晕乎乎蚊香眼",   "star",     "pop",       "转太快啦…眼里全是小星星在转圈圈 🌀😵"),
    ("think",     "🤔 好奇灵感小灯泡", "spark",    "sparkle",   "叮咚！灵感小灯泡亮起来啦，让我认真想想 💡🤔"),
    ("yummy",     "😋 馋嘴欧润吉星眼", "star",     "eat",       "哇塞是超大颗欧润吉！眼睛都发光啦 🍊😋"),
    ("sleep",     "💤 戴毛绒眼罩打盹", "zzz",      "sleep",     "戴上我的小蓝毛绒眼罩…晚安呼呼 Zzz 💤🐳"),
    ("normal",    "😊 元气日常微笑",   "bubble",   "pop",       "恢复元气满满的日常笑脸啦～ 😊✨"),
]

# ---- 丰富情境台词池 ----
LINES = {
    "idle": [
        "主人在忙什么呀？我也在偷偷看屏幕哦 👀",
        "今天也要元气满满呀 ✨",
        "欧润吉最好吃了！主人要分我一口吗？🍊",
        "双击我就能打开 DeepSeek 聊天哦～ 💬",
        "（甩甩大尾巴）桌面好干净，最喜欢这里啦！🐳",
        "工作辛苦啦，记得喝口水休息一下嘛～ 🥤",
        "摸鱼可以，别被发现哦 嘿嘿～ ✨",
        "把桌面上的文件拖给我，我会一口吃掉哦！（放心不会真删啦）📁",
        "海的味道～我知道！🌊",
        "（吐泡泡）啵噜啵噜… 🫧",
    ],
    "pat": [
        "嘻嘻～最喜欢主人摸摸头啦 🐳💕",
        "呜哇…蓝鳍角要被摸软啦～",
        "主人手心暖暖的，好舒服… ✨",
        "再多摸一下下嘛…（蹭蹭）💕",
        "尾巴开心得停不下来啦！",
        "被摸头会犯困的啦…呼噜呼噜 💤",
    ],
    "pat_hold": [
        "呜嗯～持续摸头太犯规啦…脸好烫 💕",
        "好喜欢…再摸一会儿好不好～ ✨",
        "（眯眼享受）今天好感度疯狂暴涨中！💗",
        "头顶冒泡泡啦…嘿嘿嘿 🫧💕",
    ],
    "cheek": [
        "哇！别戳脸颊啦，软软的会被戳扁的！👉💕",
        "哼唧～再戳我就把你的鼠标叼走哦！",
        "（鼓起腮帮）Q弹吗？是不是超 Q 弹！✨",
        "呜哇！脸颊红红的都是主人害的～ 😳",
    ],
    "tail": [
        "呀！！尾巴是敏感地带不能随便捏啦！！🐳💢",
        "呜哇！！尾巴要炸毛啦！放开我的大肥尾！💦",
        "（猛甩尾巴）坏主人！不准偷袭尾巴！⚡",
        "咦呀——！尾巴一抖一抖的停不下来啦！",
    ],
    "feed": [
        "啊呜啊呜～大橘子欧润吉最好吃了！🍊✨",
        "谢谢主人投喂！幸福感拉满～ 💕",
        "嚼嚼嚼…酸酸甜甜的，最爱主人了！🍊",
        "尾巴摇成螺旋桨啦，还要还要～ ✨",
    ],
    "full": [
        "肚子圆滚滚啦…游不动了 🍊💦",
        "嗝～吃太多欧润吉要变成球啦…",
        "明天再吃吧主人，我先消化一下下～ ✨",
    ],
    "tickle": [
        "哈哈哈哈好痒！别挠肚子啦～ 😆",
        "尾巴要甩飞啦！投降投降！💦",
        "嘻嘻嘻…笑得没力气游啦！✨",
    ],
    "praise": [
        "嘿嘿…被夸了会翘尾巴的！✨",
        "主人最好了～给你比个大大大耶！✌️💕",
        "开心得想原地起飞转圈圈！🌀",
    ],
    "grab": [
        "呜哇哇～被拎起来啦！双脚离地了！💫",
        "救命呀～别把我甩太高！🐳💦",
        "摇摇晃晃的…头有点晕晕的啦～ 💫",
    ],
    "drop": [
        "安全着陆！这里视野超棒哒 ✨",
        "（拍拍裙摆）呼～稳稳落地！",
        "换个风水宝地陪主人摸鱼～ 🌞",
    ],
    "throw": [
        "哇啊啊啊啊——起飞啦！！🚀💫",
        "要撞墙啦要撞墙啦！！🐳💨",
        "旋转跳跃我闭着眼——呜哇！💫",
    ],
    "bounce": [
        "咚！好Q弹！弹回来啦～ 💫",
        "哎呀！撞到屏幕边边啦！🌟",
        "duang～我的尾巴当缓冲垫啦！",
    ],
    "sleep": [
        "抱紧大尾巴…Zzz…欧润吉…💤",
        "（打盹）主人晚安，有事点我就醒哦… 🌙",
    ],
    "dream": [
        "Zzz…超大颗欧润吉…别跑…🍊",
        "（梦话）尾巴软绵绵的…好暖和… 💤",
        "Zzz…DeepSeek 算力满满…呼呼…",
        "（梦里吐泡泡）啵噜啵噜… 🫧",
    ],
    "wake": [
        "呜哇！我睡着了吗？马上精神百倍！✨",
        "伸个大懒腰～继续陪主人打怪！🐳",
        "哈欠…刚梦见大橘子呢～ 🍊",
    ],
    "walk": [
        "哒哒哒～去那边巡逻一下！🐾",
        "换个位置陪你呀～ 🌊",
        "桌面散步时间到！✨",
    ],
    "celebrate": [
        "三连击达成！撒花庆祝！！🎉✨",
        "耶！！和主人配合满分！！✌️🎊",
        "彩带雨来啦～今天好运爆棚！💕🎉",
    ],
    "work_start": [
        "收到！掏出我的小鲸鱼笔记本认真思考中… 💻✨",
        "DeepSeek 大脑全速运转中，稍等一下下哦～ 🧠⚡",
        "哒哒哒敲键盘…马上给主人写好回复！💻",
    ],
    "work_done": [
        "搞定啦！快看看我的回答吧～ ✌️✨",
        "思考完毕！是不是超厉害！🎉",
        "任务完成！求夸夸求摸头～ 💕",
    ],
    "work_error": [
        "呜呜…刚才网络打了个喷嚏，我们再试一次吧 🥺",
        "接口好像有点累了，稍后再试一下下哦 💦",
    ],
    "lowmood": [
        "主人…好久没摸摸我了… 🥺",
        "（戳戳手指）我一直在旁边等你哦…",
    ],
}


def approx_tokens(text):
    return max(1, (len(text.encode("utf-8")) + 2) // 3)


def trim_memory(messages):
    total = sum(approx_tokens(m["content"]) for m in messages)
    while len(messages) >= 2 and total > MEMORY_TOKEN_LIMIT:
        if len(messages) == 2:
            allowance = MEMORY_TOKEN_LIMIT * 3 // 2
            messages = [{"role": m["role"], "content": m["content"][-allowance:]}
                        for m in messages]
            while sum(approx_tokens(m["content"]) for m in messages) > MEMORY_TOKEN_LIMIT:
                longest = max(messages, key=lambda m: len(m["content"]))
                longest["content"] = longest["content"][max(1, len(longest["content"]) // 10):]
            break
        total -= sum(approx_tokens(m["content"]) for m in messages[:2])
        messages = messages[2:]
    return messages


def memory_terms(text):
    zh = re.findall(r"[\u4e00-\u9fff]+", text.lower())
    terms = {word[i:i + 2] for word in zh for i in range(len(word) - 1)}
    terms.update(w for w in re.findall(r"[a-z0-9]{3,}", text.lower()))
    return terms


def build_chat_context(memory, query, persona):
    recent_start = max(0, len(memory) - RECENT_PAIRS * 2)
    terms = memory_terms(query)
    ranked = []
    for i in range(0, recent_start, 2):
        pair = memory[i:i + 2]
        score = len(terms & memory_terms(" ".join(m["content"] for m in pair)))
        if score:
            ranked.append((score, i))
    ranked.sort(key=lambda item: (-item[0], -item[1]))
    recalled = sorted(i for _, i in ranked[:RECALL_PAIRS])
    budget = REQUEST_TOKEN_LIMIT - approx_tokens(persona) - approx_tokens(query) - 1200
    recent = []
    for i in range(len(memory) - 2, recent_start - 1, -2):
        pair = memory[i:i + 2]
        cost = sum(approx_tokens(m["content"]) for m in pair)
        if cost > budget:
            break
        recent.insert(0, pair)
        budget -= cost
    recall = []
    for i in reversed(recalled):
        pair = memory[i:i + 2]
        cost = sum(approx_tokens(m["content"]) for m in pair)
        if cost <= budget:
            recall.insert(0, pair)
            budget -= cost
    messages = [{"role": "system", "content": persona}]
    if recall:
        messages.append({
            "role": "system",
            "content": "以下是根据当前问题找出的较早对话，请结合它们回答；较新的信息优先。",
        })
        for pair in recall:
            messages.extend(pair)
    for pair in recent:
        messages.extend(pair)
    messages.append({"role": "user", "content": query})
    return messages


def load_cfg():
    cfg = dict(DEFAULT_CFG)
    if os.path.exists(CFG):
        try:
            with open(CFG, encoding="utf-8") as f:
                cfg.update(json.load(f))
        except Exception as e:
            print("配置读取失败，使用默认:", e)
    return cfg


def save_cfg(cfg):
    with open(CFG, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=4)


def load_bond():
    b = {"mood": 78, "affection": 0, "satiety": 0}
    try:
        with open(BOND, encoding="utf-8") as f:
            b.update(json.load(f))
    except Exception:
        pass
    return b


def save_bond(b):
    try:
        with open(BOND, "w", encoding="utf-8") as f:
            json.dump(b, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def load_chat_memory():
    try:
        with open(CHAT_MEMORY, encoding="utf-8") as f:
            raw = json.load(f)
        if not isinstance(raw, list):
            return []
        messages = []
        for item in raw:
            if (isinstance(item, dict) and item.get("role") in ("user", "assistant")
                    and isinstance(item.get("content"), str)):
                entry = {"role": item["role"], "content": item["content"]}
                if isinstance(item.get("ts"), str):
                    entry["ts"] = item["ts"]
                messages.append(entry)
        pairs = []
        pending = None
        for message in messages:
            if message["role"] == "user":
                pending = message
            elif pending is not None and message["content"].strip():
                pairs.extend((pending, message))
                pending = None
        return trim_memory(pairs)
    except (OSError, ValueError, TypeError):
        return []


def save_chat_memory(messages):
    temp = CHAT_MEMORY + ".tmp"
    try:
        with open(temp, "w", encoding="utf-8") as f:
            json.dump(trim_memory(messages), f, ensure_ascii=False, indent=2)
        os.replace(temp, CHAT_MEMORY)
        return True
    except OSError:
        return False


class StreamSignals(QObject):
    chunk = pyqtSignal(str)
    done = pyqtSignal()
    error = pyqtSignal(str)


class BalanceSignals(QObject):
    result = pyqtSignal(str, bool)  # (text, ok)


def fetch_deepseek_balance(cfg, signals):
    """查询 DeepSeek 官方账户余额接口 /user/balance。"""
    key = cfg.get("api_key", "").strip()
    if not key:
        signals.result.emit("未配置 API Key", False)
        return
    base = cfg.get("base_url", "https://api.deepseek.com").rstrip("/")
    if base.endswith("/v1"):
        base = base[:-3]
    url = base + "/user/balance"
    req = urllib.request.Request(url, method="GET")
    req.add_header("Accept", "application/json")
    req.add_header("Authorization", "Bearer " + key)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8", "ignore"))
        infos = data.get("balance_infos") or []
        if not infos:
            avail = "可用" if data.get("is_available") else "余额不足"
            signals.result.emit(f"状态: {avail}", True)
            return
        parts = []
        for info in infos:
            cur = info.get("currency", "CNY")
            sym = "¥" if cur == "CNY" else ("$" if cur == "USD" else cur + " ")
            bal = info.get("total_balance", "0")
            parts.append(f"{sym}{bal}")
        signals.result.emit("余额 " + " / ".join(parts), True)
    except urllib.error.HTTPError as e:
        if e.code == 401:
            signals.result.emit("Key 无效 (401)", False)
        else:
            signals.result.emit(f"查询失败 ({e.code})", False)
    except Exception:
        signals.result.emit("余额查询暂不可用", False)


def call_deepseek(cfg, messages, signals, cancel_event=None):
    url = cfg["base_url"].rstrip("/") + "/chat/completions"
    payload = json.dumps({"model": cfg["model"], "messages": messages, "stream": True}).encode("utf-8")
    req = urllib.request.Request(url, data=payload, method="POST")
    req.add_header("Content-Type", "application/json")
    req.add_header("Authorization", "Bearer " + cfg["api_key"])
    try:
        resp = None
        for _attempt in range(2):
            if cancel_event is not None and cancel_event.is_set():
                signals.done.emit()
                return
            try:
                resp = urllib.request.urlopen(req, timeout=60)
                break
            except urllib.error.URLError:
                if _attempt == 0:
                    time.sleep(1.0)
                    continue
                raise
        with resp:
            for raw in resp:
                if cancel_event is not None and cancel_event.is_set():
                    break
                line = raw.decode("utf-8", "ignore").strip()
                if not line.startswith("data:"):
                    continue
                data = line[5:].strip()
                if data == "[DONE]":
                    break
                try:
                    delta = json.loads(data)["choices"][0]["delta"].get("content", "")
                    if delta:
                        signals.chunk.emit(delta)
                except Exception:
                    continue
        signals.done.emit()
    except urllib.error.HTTPError as e:
        signals.error.emit("HTTP %s: %s" % (e.code, e.read().decode("utf-8", "ignore")[:300]))
    except urllib.error.URLError:
        signals.error.emit("网络被拒绝或超时，稍后再试一次～")
    except Exception as e:
        signals.error.emit(str(e))


# ================= 独立 Q 弹毛玻璃聊天气泡 =================
class BubbleWidget(QWidget):
    """独立置顶不抢焦点的圆角指向气泡，自带弹性缩放弹出动画。"""

    def __init__(self):
        super().__init__(None)
        self.setWindowFlags(
            Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool | Qt.WindowTransparentForInput
        )
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self._text = ""
        self._tail_on_left = True
        self._scale = 1.0
        self._pop_t = 1.0
        self._font = QFont("Microsoft YaHei", 10)
        self._font.setWeight(QFont.Medium)

    def show_message(self, text):
        self._text = text
        self._pop_t = 0.0
        fm = QFontMetrics(self._font)
        max_text_w = 228
        rect = fm.boundingRect(0, 0, max_text_w, 400, Qt.TextWordWrap, text)
        w = max(92, min(max_text_w, rect.width()) + 34)
        h = max(44, rect.height() + 34)
        self.resize(w + 12, h + 16)
        self.show()
        self.update()

    def step_anim(self, dt):
        if self._pop_t < 1.0:
            self._pop_t = min(1.0, self._pop_t + dt * 5.2)
            # 弹性过冲曲线（pop-in overshoot）
            t = self._pop_t
            self._scale = 1.0 + 0.14 * math.sin(t * math.pi) * (1.0 - t * 0.45) - 0.35 * ((1.0 - t) ** 3)
            self.update()

    def anchor_to_pet(self, pet_widget):
        if not self.isVisible():
            return
        g = QDesktopWidget().availableGeometry()
        # 角色头部顶缘在屏幕上的坐标（确保气泡稳稳悬在头顶上方，绝不遮挡脸部）
        head_x = pet_widget.x() + pet_widget.pad_x + pet_widget.pet_w * 0.5
        head_y = pet_widget.y() + pet_widget.pad_top * 0.42
        # 默认气泡放到头顶上方，绝不超出屏幕边界也不遮挡脸部
        bx = int(head_x - self.width() * 0.5)
        by = int(head_y - self.height() + 4)
        if by < g.top() + 8:
            # 顶部空间不够时自动放在身体左侧或右侧
            by = int(pet_widget.y() + pet_widget.pad_top + pet_widget.pet_h * 0.12)
            if head_x > g.left() + g.width() * 0.5:
                bx = int(pet_widget.x() + pet_widget.pad_x - self.width() + 8)
                self._tail_on_left = False
            else:
                bx = int(pet_widget.x() + pet_widget.pad_x + pet_widget.pet_w - 8)
                self._tail_on_left = True
        bx = max(g.left() + 8, min(g.right() - self.width() - 8, bx))
        by = max(g.top() + 8, min(g.bottom() - self.height() - 8, by))
        self.move(bx, by)

    def paintEvent(self, _e):
        if not self._text:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        s = max(0.2, self._scale)
        p.translate(w * 0.5, h * 0.85)
        p.scale(s, s)
        p.translate(-w * 0.5, -h * 0.85)

        card = QRectF(6, 4, w - 12, h - 18)
        # 柔和投影
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(80, 140, 200, 36))
        p.drawRoundedRect(card.adjusted(0, 3, 0, 3), 14, 14)

        # 冰蓝白渐变主气泡 + 底部小尾巴
        path = QPainterPath()
        path.addRoundedRect(card, 14, 14)
        tail_x = card.center().x()
        tail = QPolygonF([
            QPointF(tail_x - 7, card.bottom() - 1),
            QPointF(tail_x + 7, card.bottom() - 1),
            QPointF(tail_x, card.bottom() + 9),
        ])
        path.addPolygon(tail)

        grad = QLinearGradient(0, card.top(), 0, card.bottom())
        grad.setColorAt(0.0, QColor(255, 255, 255, 246))
        grad.setColorAt(1.0, QColor(238, 248, 255, 242))
        p.setBrush(grad)
        p.setPen(QPen(QColor(150, 208, 248, 225), 1.6))
        p.drawPath(path)

        # 文本
        p.setFont(self._font)
        p.setPen(QColor(34, 62, 92))
        p.drawText(card.adjusted(13, 8, -13, -8), Qt.AlignCenter | Qt.TextWordWrap, self._text)
        p.end()


# ================= 海洋风 DeepSeek 聊天窗口 + 余额看板 =================
class ChatPanel(QWidget):
    thinking_changed = pyqtSignal(bool)
    reply_succeeded = pyqtSignal(str)
    reply_failed = pyqtSignal()

    def __init__(self, cfg, parent=None):
        super().__init__(parent)
        self.cfg = cfg
        self.setWindowTitle("🐳 和海洋小萝莉聊天 · DeepSeek")
        self.setWindowFlags(Qt.Dialog | Qt.WindowStaysOnTopHint)
        self.resize(450, 560)
        self.setStyleSheet("""
            QWidget { background:#f2faff; font-family:'Microsoft YaHei'; }
            QFrame#balanceBar {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #e3f4ff, stop:1 #eef7ff);
                border: 1px solid #bfe3fb; border-radius: 10px;
            }
            QLabel#balLabel { color:#1d5784; font-size:12px; font-weight:bold; background:transparent; }
            QPushButton#miniBtn {
                background:#ffffff; color:#2b7ab8; border:1px solid #b5dcf8;
                border-radius:8px; padding:3px 9px; font-size:11px;
            }
            QPushButton#miniBtn:hover { background:#dff2ff; }
            QTextEdit {
                background:white; border:1px solid #cce6f7; border-radius:12px;
                padding:10px; font-size:13px; color:#22354a;
            }
            QLineEdit {
                border:1px solid #bfe0f5; border-radius:14px; padding:9px 12px;
                font-size:13px; background:white;
            }
            QLineEdit:focus { border:1.5px solid #5bb3ea; }
            QPushButton {
                background:#5fb8f0; color:white; border:none; border-radius:12px;
                padding:8px 16px; font-size:13px; font-weight:bold;
            }
            QPushButton:hover { background:#3fa3e5; }
            QPushButton:disabled { background:#bddaf0; }
            QPushButton#ghostBtn {
                background:#e6f4fd; color:#3d6f96; font-weight:normal;
            }
            QPushButton#ghostBtn:hover { background:#d4ecfb; }
        """)

        # 顶部 DeepSeek 账户余额看板
        bal_bar = QFrame()
        bal_bar.setObjectName("balanceBar")
        bal_lay = QHBoxLayout(bal_bar)
        bal_lay.setContentsMargins(10, 6, 10, 6)
        self.bal_label = QLabel("💰 DeepSeek 余额：查询中…")
        self.bal_label.setObjectName("balLabel")
        self.refresh_bal_btn = QPushButton("刷新")
        self.refresh_bal_btn.setObjectName("miniBtn")
        self.refresh_bal_btn.clicked.connect(self.refresh_balance)
        self.topup_btn = QPushButton("充值 ↗")
        self.topup_btn.setObjectName("miniBtn")
        self.topup_btn.clicked.connect(
            lambda: QDesktopServices.openUrl(QUrl("https://platform.deepseek.com/top_up"))
        )
        bal_lay.addWidget(self.bal_label, 1)
        bal_lay.addWidget(self.refresh_bal_btn)
        bal_lay.addWidget(self.topup_btn)

        self.memory = load_chat_memory()
        self.view = QTextEdit()
        self.view.setReadOnly(True)
        self.view.append("🐳 你好呀主人～我是你的海洋小萝莉！聊天时我会抱起小蓝笔记本认真帮你想哦 ✨")
        for message in self.memory[-60:]:
            label = "🧑 你：" if message["role"] == "user" else "🐳 "
            self.view.append("")
            self.view.insertPlainText(label + message["content"])

        self.inp = QLineEdit()
        self.inp.setPlaceholderText("想和海洋小萝莉聊什么？回车发送…")
        self.inp.returnPressed.connect(self.send)
        self.btn = QPushButton("发送")
        self.btn.clicked.connect(self.send)
        self.clear_btn = QPushButton("清除聊天记忆")
        self.clear_btn.setObjectName("ghostBtn")
        self.clear_btn.clicked.connect(self.clear_memory)

        row = QHBoxLayout()
        row.addWidget(self.inp, 1)
        row.addWidget(self.btn)
        lay = QVBoxLayout(self)
        lay.addWidget(bal_bar)
        lay.addWidget(self.view, 1)
        lay.addLayout(row)
        lay.addWidget(self.clear_btn)
        self.busy = False
        self.refresh_balance()

    def refresh_balance(self):
        self.bal_label.setText("💰 DeepSeek：查询余额中…")
        self._bal_sig = BalanceSignals()
        self._bal_sig.result.connect(self._on_balance)
        threading.Thread(target=fetch_deepseek_balance, args=(dict(self.cfg), self._bal_sig), daemon=True).start()

    def _on_balance(self, text, ok):
        prefix = "💰 DeepSeek · " if ok else "⚠️ DeepSeek · "
        self.bal_label.setText(prefix + text)

    def clear_memory(self):
        if self.busy:
            return
        if QMessageBox.question(
            self, "清除记忆", "清除已保存的聊天记忆？此操作无法撤销。",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        ) != QMessageBox.Yes:
            return
        if save_chat_memory([]):
            self.memory = []
            self.view.clear()
            self.view.append("🐳 记忆清空啦，我们重新认识吧～ ✨")
        else:
            QMessageBox.warning(self, "保存失败", "无法清除聊天记忆，请检查项目目录是否可写。")

    def send(self):
        text = self.inp.text().strip()
        if not text or self.busy:
            return
        if not self.cfg.get("api_key"):
            self.view.append("\n⚠️ 还没填 DeepSeek API Key，右键小萝莉 → 「设置」填一下哦～")
            return
        self.inp.clear()
        self.view.append("")
        self.view.insertPlainText("🧑 你：" + text)
        self.view.append("\n🐳 ")
        self.reply_parts = []
        self.busy = True
        self.inp.setEnabled(False)
        self.btn.setEnabled(False)
        self.clear_btn.setEnabled(False)
        self.pending_text = text
        self.thinking_changed.emit(True)

        self.signals = StreamSignals()
        self.signals.chunk.connect(self.on_chunk)
        self.signals.done.connect(self.on_done)
        self.signals.error.connect(self.on_error)
        threading.Thread(
            target=call_deepseek,
            args=(dict(self.cfg), build_chat_context(self.memory, text, self.cfg["persona"]), self.signals),
            daemon=True,
        ).start()

    def on_chunk(self, s):
        self.reply_parts.append(s)
        cursor = self.view.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        cursor.insertText(s)
        self.view.setTextCursor(cursor)

    def on_done(self):
        reply = "".join(self.reply_parts).strip()
        if reply:
            self.memory = trim_memory(self.memory + [
                {"role": "user", "content": self.pending_text},
                {"role": "assistant", "content": reply},
            ])
            if not save_chat_memory(self.memory):
                self.view.append("\n⚠️ 聊天记忆未能保存到磁盘，重启后可能丢失。")
            self.reply_succeeded.emit(reply)
            self.refresh_balance()
        else:
            self.view.append("\n⚠️ 这次没有收到回复，请重试。")
            self.reply_failed.emit()
        self.busy = False
        self.thinking_changed.emit(False)
        self.inp.setEnabled(True)
        self.btn.setEnabled(True)
        self.clear_btn.setEnabled(True)
        self.inp.setFocus()

    def on_error(self, msg):
        self.view.append("\n❌ 出错了：" + msg)
        self.busy = False
        self.thinking_changed.emit(False)
        self.reply_failed.emit()
        self.inp.setEnabled(True)
        self.btn.setEnabled(True)
        self.clear_btn.setEnabled(True)
        self.inp.setFocus()


class SettingsPanel(QWidget):
    settings_saved = pyqtSignal()

    def __init__(self, cfg, parent=None):
        super().__init__(parent)
        self.cfg = cfg
        self.setWindowTitle("⚙️ 桌宠设置")
        self.setWindowFlags(Qt.Dialog | Qt.WindowStaysOnTopHint)
        self.resize(460, 460)
        self.setStyleSheet("""
            QWidget { background:#f4fbff; font-family:'Microsoft YaHei'; font-size:13px; }
            QLabel { color:#334; }
            QLineEdit, QTextEdit { border:1px solid #cfe6f5; border-radius:8px; padding:6px; background:white; }
            QPushButton { background:#5fb8f0; color:white; border:none; border-radius:10px; padding:8px 16px; font-weight:bold; }
            QPushButton:hover { background:#3fa3e5; }
        """)
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel("DeepSeek API Key（sk- 开头）："))
        self.key = QLineEdit(cfg.get("api_key", ""))
        self.key.setEchoMode(QLineEdit.Password)
        lay.addWidget(self.key)
        lay.addWidget(QLabel("接口地址："))
        self.url = QLineEdit(cfg.get("base_url", ""))
        lay.addWidget(self.url)
        lay.addWidget(QLabel("模型名："))
        self.model = QLineEdit(cfg.get("model", ""))
        lay.addWidget(self.model)
        lay.addWidget(QLabel("人设（说话风格）："))
        self.persona = QTextEdit()
        self.persona.setPlainText(cfg.get("persona", ""))
        self.persona.setFixedHeight(105)
        lay.addWidget(self.persona)
        lay.addWidget(QLabel("桌宠宽度（像素，建议 220-360）："))
        self.size = QLineEdit(str(cfg.get("pet_size", 280)))
        lay.addWidget(self.size)
        self.sound_cb = QCheckBox("开启 Q 弹交互音效（摸头/撞墙/庆祝/投喂）")
        self.sound_cb.setChecked(bool(cfg.get("sound_enabled", True)))
        lay.addWidget(self.sound_cb)
        btn = QPushButton("保存设置")
        btn.clicked.connect(self.save)
        lay.addWidget(btn)
        tip = QLabel("Key 仅保存在本机 config.json，不会外传。")
        tip.setStyleSheet("color:#789; font-size:11px;")
        lay.addWidget(tip)

    def save(self):
        self.cfg["api_key"] = self.key.text().strip()
        self.cfg["base_url"] = self.url.text().strip()
        self.cfg["model"] = self.model.text().strip()
        self.cfg["persona"] = self.persona.toPlainText().strip()
        self.cfg["sound_enabled"] = self.sound_cb.isChecked()
        try:
            self.cfg["pet_size"] = max(160, min(520, int(self.size.text())))
        except ValueError:
            pass
        save_cfg(self.cfg)
        self.settings_saved.emit()
        QMessageBox.information(self, "保存成功", "设置已保存！音效与 API 立即生效，尺寸改动重启后生效。")
        self.close()


# ================= 全透明前景粒子与舞台特效层 =================
class FXOverlay(QWidget):
    """覆盖在 WebGL 3D 视口正上方的透明特效画布（鼠标穿透，绘制前景彩带/爱心/星光/大泡泡/符号）。"""

    def __init__(self, pet_owner):
        super().__init__(pet_owner)
        self.pet = pet_owner
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        pet = self.pet
        if pet.twirl_active and 0.14 <= pet.twirl_t <= 1.06:
            twirl_u = (pet.twirl_t - 0.14) / 0.92
            ease = twirl_u * twirl_u * (3.0 - 2.0 * twirl_u)
            twirl_phase = ease * math.tau
            twirl_lift = -26.0 * math.sin(twirl_u * math.pi)
            pet._draw_twirl_stage_and_ribbons(p, twirl_u, twirl_phase, twirl_lift, front=True)
        if pet.choreo.is_running():
            pet.choreo.draw_front(p)
        pet._draw_particles(p)
        p.end()


# ================= 旗舰 60fps 专业 3D VRM/GLB 桌宠主引擎 =================
class Pet(QWidget):
    def __init__(self, cfg):
        super().__init__()
        self.cfg = cfg
        self.bond = load_bond()
        self.sfx = SoundFX(SFX_DIR, enabled=bool(cfg.get("sound_enabled", True)))

        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAcceptDrops(True)
        self.setMouseTracking(True)

        # ---- 尺寸与宽裕透明画布（确保旋转/跳跃/飘逸长发/彩带绝不裁切） ----
        self.src = QPixmap(IMG)
        self.pet_w = int(cfg.get("pet_size", 280))
        self.pet_h = int(round(self.pet_w * self.src.height() / max(1, self.src.width())))
        self.pad_x = int(self.pet_w * 0.36)
        self.pad_top = int(self.pet_h * 0.24)
        self.pad_bot = int(self.pet_h * 0.12)
        self.resize(self.pet_w + self.pad_x * 2, self.pet_h + self.pad_top + self.pad_bot)

        # ---- 专业 3D VRM/GLB WebGL 渲染核心（Three.js + @pixiv/three-vrm，支持 SpringBone 物理飘动） ----
        self.asset_server = LocalAssetServer()
        self.model_id = cfg.get("model_id", "ocean_whale_3d")
        self.outfit_id = cfg.get("outfit_id", "classic")
        self.accessory_id = cfg.get("accessory_id", "pink_bow")
        self.user_yaw = 0.0
        self.base_yaw = 0.0
        self._web_ready = False
        self._last_js_push = 0.0
        self.poses = {}

        self.web = QWebEngineView(self)
        self.web.setGeometry(0, 0, self.width(), self.height())
        self.web.setAttribute(Qt.WA_TranslucentBackground, True)
        self.web.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.web.setStyleSheet("background: transparent;")
        self.web.page().setBackgroundColor(Qt.transparent)
        self.web.loadFinished.connect(self._on_web_loaded)

        init_info = get_model_by_id(self.model_id)
        self.model_id = init_info["id"]
        self.base_yaw = get_model_yaw_offset(self.model_id)
        self.web.setUrl(QUrl(self.asset_server.viewer_url(init_info["file"], self.outfit_id, self.accessory_id)))

        # 前景粒子与舞台特效透明覆盖层
        self.fx_overlay = FXOverlay(self)
        self.fx_overlay.setGeometry(0, 0, self.width(), self.height())
        self.fx_overlay.raise_()

        # ---- 独立 Q 弹气泡窗 ----
        self.bubble = BubbleWidget()
        self.bubble_until = 0.0
        self.bubble_token = 0

        # ---- 窗口引用 ----
        self.chat_panel = None
        self.settings = None
        self.model_hub = None
        self.wardrobe = None
        self.ai_thinking = False

        # ---- 状态机 & 姿态动势遮断 ----
        self.state = "idle"
        self.current_pose = "idle"       # 实际正在绘制的姿态
        self.pending_pose = None         # 动势遮断待切目标姿态
        self.swap_t = 1.0                # 0..1 动势遮断过渡进度
        self.burst = None                # (state_name, until_ts)
        self.expr_override = ""          # 手动展示小表情覆盖
        self.expr_override_until = 0.0
        self.act_token = 0
        self.sleeping = False
        self.facing = 1
        self.last_action = time.time()

        # ---- 60fps 物理 & 弹簧 & 微动状态 ----
        self.t = 0.0
        self.last_tick_ts = time.time()
        self.drag_pos = None
        self._press_pos = QPoint()
        self._press_time = 0.0
        self._press_zone = "body"
        self._moved = False
        self._holding_pat = False
        self._last_hold_heart = 0.0
        self._returning = False

        # 虚拟弹簧（旋转摆角 + 弹性挤压 + 跳跃高度）
        self.swing_angle = 0.0
        self.swing_vel = 0.0
        self.squash_x = 1.0
        self.squash_y = 1.0
        self.squash_vx = 0.0
        self.squash_vy = 0.0
        self.hop_y = 0.0
        self.hop_vy = 0.0
        # 原地竖直中轴线 360° 优雅转圈状态（Y轴立体自转，绝不倒立翻跟头）
        self.twirl_active = False
        self.twirl_t = 0.0
        self.twirl_dur = 1.25
        self.twirl_landed = False
        self._twirl_spark_acc = 0.0
        # 12 大动作专属编舞与前后景舞台特效引擎
        self.choreo = ActionChoreographer(self)

        # 甩飞物理 + 速度残影
        self.vx = 0.0
        self.vy = 0.0
        self.samples = []
        self.trails = []                 # [(dx, dy, angle, alpha, pose)]
        self.click_times = []

        # Live2D 局部微动参数
        self.look_x = 0.0
        self.look_y = 0.0
        self.blink_t = 0.0
        self.blink_stage = 0             # 0=等待, 1=闭合中, 2=睁开中
        self.blink_double = False
        self.next_blink = time.time() + random.uniform(2.2, 4.5)
        self.tail_boost = 0.0            # 捏尾巴/开心时的摆尾兴奋度
        self.blush_level = 0.0

        # 漫步与自主调度
        self.walk_target = None
        self.next_walk = time.time() + random.uniform(16, 34)
        self.next_idle = time.time() + random.uniform(8, 16)
        self.next_bubble_part = time.time() + 4.5
        self.next_dream = time.time() + 20.0
        self.next_zzz = time.time() + 1.2
        self.parts = []

        self._position_bottom_right()

        # 系统托盘
        self.tray = QSystemTrayIcon(self)
        self.tray.setIcon(QIcon(self.src))
        self.tray.setToolTip("海洋小萝莉桌宠 · DeepSeek 旗舰版")
        self.tray.setContextMenu(self._build_menu())
        self.tray.activated.connect(self._tray_activated)
        self.tray.show()

        # 60fps 主驱动循环 (16ms)
        self.tick_timer = QTimer(self)
        self.tick_timer.timeout.connect(self._tick)
        self.tick_timer.start(16)

        # 置顶保活 + 定期存档
        self.top_timer = QTimer(self)
        self.top_timer.timeout.connect(self._keep_top)
        self.top_timer.start(2200)
        self.bond_timer = QTimer(self)
        self.bond_timer.timeout.connect(lambda: save_bond(self.bond))
        self.bond_timer.start(45000)

        # 开场问候 + 星星欢迎
        hour = time.localtime().tm_hour
        greet = (
            "夜深了…主人还不睡吗？我陪你熬夜哦 🌙" if hour < 6 else
            "早上好呀主人！今天也要元气满满！🌞✨" if hour < 11 else
            "中午好！记得吃午饭和欧润吉～ 🍊" if hour < 14 else
            "下午好呀～摸摸我的头充个电吧！✨" if hour < 18 else
            "晚上好呀主人～我来陪你摸鱼聊天啦 🐳💕"
        )
        self.burst = ("welcome", time.time() + 3.2)
        self.trigger_squash(1.12, 0.88)
        self.spawn("star", 10)
        self.spawn("confetti", 14)
        self.sfx.play("celebrate")
        self.say(greet, 5200)

    def _on_web_loaded(self, ok):
        self._web_ready = bool(ok)
        # 确保 QtWebEngine 内部动态创建的渲染子控件也全部穿透鼠标事件，让桌宠拖拽/摸头/右键/滚轮/拖放100%灵敏
        for child in self.web.findChildren(QWidget):
            child.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self._push_state_to_web(force=True)

    def _push_state_to_web(self, force=False):
        if not self._web_ready:
            return
        now = time.time()
        if not force and (now - self._last_js_push) < 0.032:
            return
        self._last_js_push = now
        talking = bool(self.bubble.isVisible() and now < self.bubble_until - 0.3)
        payload = {
            "state": self.state,
            "choreo": self.choreo.active or "",
            "choreo_t": round(self.choreo.t, 4),
            "choreo_dur": round(self.choreo.dur, 3),
            "twirl_active": bool(self.twirl_active),
            "twirl_t": round(self.twirl_t, 4),
            "look_x": round(self.look_x, 3),
            "look_y": round(self.look_y, 3),
            "user_yaw": round(self.user_yaw, 2),
            "base_yaw": round(self.base_yaw, 2),
            "swing_angle": round(self.swing_angle, 2),
            "squash_x": round(self.squash_x, 3),
            "squash_y": round(self.squash_y, 3),
            "hop_y": round(self.hop_y, 2),
            "facing": int(self.facing),
            "talking": talking,
            "tail_boost": round(self.tail_boost, 2),
            "expr_override": self.expr_override if now < self.expr_override_until else "",
        }
        js = f"window.petAPI && window.petAPI.setState({json.dumps(payload)});"
        self.web.page().runJavaScript(js)

    def apply_model(self, model_id, announce=True):
        """热切换专业 .vrm / .glb 3D 模型（无需重启，自带星光庆祝特效）。"""
        info = get_model_by_id(model_id)
        self.model_id = info["id"]
        self.base_yaw = get_model_yaw_offset(self.model_id)
        self.user_yaw = 0.0
        self.cfg["model_id"] = self.model_id
        save_cfg(self.cfg)
        self.touch()
        self.trigger_hop(-8.5)
        self.spawn("star", 12, origin="center")
        self.spawn("confetti", 18, origin="head")
        self.sfx.play("celebrate")
        url = self.asset_server.model_url(info["file"])
        if self._web_ready:
            self.web.page().runJavaScript(f"window.petAPI && window.petAPI.loadModel({json.dumps(url)});")
            self._push_state_to_web(force=True)
        else:
            self.web.setUrl(QUrl(self.asset_server.viewer_url(info["file"])))
        if announce:
            self.say(info.get("line", f"切换为 3D 模型「{info['name']}」啦！✨🧊"), 3600)
        if self.model_hub is not None and self.model_hub.isVisible():
            self.model_hub.refresh(self.model_id)

    def open_model_hub(self):
        self.touch()
        if self.model_hub is None:
            self.model_hub = ModelHubPanel(self.model_id)
            self.model_hub.model_selected.connect(self.apply_model)
        else:
            self.model_hub.refresh(self.model_id)
        self.model_hub.show()
        self.model_hub.raise_()
        self.model_hub.activateWindow()

    def open_wardrobe(self):
        self.touch()
        if self.wardrobe is None:
            self.wardrobe = Wardrobe3DPanel(self.outfit_id, self.accessory_id)
            self.wardrobe.outfit_selected.connect(self.apply_outfit)
            self.wardrobe.accessory_selected.connect(self.apply_accessory)
        else:
            self.wardrobe.refresh(self.outfit_id, self.accessory_id)
        self.wardrobe.show()
        self.wardrobe.raise_()
        self.wardrobe.activateWindow()

    def apply_outfit(self, outfit_id, announce=True):
        """实时热切换小鲸鱼 3D 换装时装（若当前不在原版小鲸鱼模型则自动切回）。"""
        info = get_outfit_by_id(outfit_id)
        self.outfit_id = info["id"]
        self.cfg["outfit_id"] = self.outfit_id
        save_cfg(self.cfg)
        if self.model_id != "ocean_whale_3d" and any(m["id"] == "ocean_whale_3d" for m in get_available_models()):
            self.apply_model("ocean_whale_3d", announce=False)
        self.touch()
        self.trigger_hop(-8.0)
        self.spawn("star", 10, origin="center")
        self.spawn("confetti", 14, origin="head")
        self.sfx.play("celebrate")
        url = self.asset_server.outfit_url(self.outfit_id)
        if self._web_ready:
            self.web.page().runJavaScript(f"window.petAPI && window.petAPI.setOutfit({json.dumps(url)}, {json.dumps(self.outfit_id)});")
        if announce:
            self.say(info["line"], 3200)
        if self.wardrobe is not None and self.wardrobe.isVisible():
            self.wardrobe.refresh(self.outfit_id, self.accessory_id)

    def apply_accessory(self, acc_id, announce=True):
        """实时佩戴/切换 3D 立体头饰（原版粉红蝴蝶结/小皇冠/天使光环/墨镜）。"""
        info = get_accessory_by_id(acc_id)
        self.accessory_id = info["id"]
        self.cfg["accessory_id"] = self.accessory_id
        save_cfg(self.cfg)
        if self.model_id != "ocean_whale_3d" and any(m["id"] == "ocean_whale_3d" for m in get_available_models()):
            self.apply_model("ocean_whale_3d", announce=False)
        self.touch()
        self.trigger_squash(1.09, 0.91)
        self.spawn("star", 8, origin="head")
        self.sfx.play("sparkle")
        if self._web_ready:
            self.web.page().runJavaScript(f"window.petAPI && window.petAPI.setAccessory({json.dumps(self.accessory_id)});")
        if announce:
            self.say(info["line"], 3000)
        if self.wardrobe is not None and self.wardrobe.isVisible():
            self.wardrobe.refresh(self.outfit_id, self.accessory_id)

    def _load_poses(self):
        poses = {}
        for name in ("happy", "shy", "grab", "work", "sleep", "eat", "back"):
            path = os.path.join(POSES_DIR, f"{name}.png")
            if os.path.exists(path):
                pm = QPixmap(path)
                if not pm.isNull():
                    poses[name] = pm.scaled(
                        self.pet_w, self.pet_h, Qt.IgnoreAspectRatio, Qt.SmoothTransformation
                    )
        return poses

    # ================= 动势遮断姿态切换 & 弹性控制 =================
    def _desired_mood_expr(self, st):
        if st == "choreo" and self.choreo.is_running():
            _, mood = self.choreo.desired_pose_and_mood()
            if mood:
                return mood
        if st in ("drag", "throw", "tail_shock"):
            return "grab"
        if st in ("pat", "pat_hold", "cheek"):
            return "shy"
        if st in ("celebrate", "joy", "welcome", "tickle"):
            return "happy"
        if st in ("eat", "feed_hover"):
            return "eat"
        if st in ("work", "think"):
            return "work"
        if st == "sleep":
            return "sleep"
        return "normal"

    def _desired_pose(self, st):
        if self.twirl_active:
            return "idle"
        if st == "choreo" and self.choreo.is_running():
            pose, _ = self.choreo.desired_pose_and_mood()
            if pose in ("sleep", "work", "eat"):
                return pose
            return "idle"
        if st in ("eat", "feed_hover"):
            return "eat"
        if st in ("work", "think"):
            return "work"
        if st == "sleep":
            return "sleep"
        return "idle"

    def _request_pose(self, target_pose):
        if target_pose not in self.poses and target_pose != "idle":
            target_pose = "idle"
        if target_pose == self.current_pose and self.pending_pose is None:
            return
        if target_pose == self.pending_pose:
            return
        # 启动 190ms 动势遮断过渡（下压 -> 换图 -> 弹起）
        self.pending_pose = target_pose
        self.swap_t = 0.0

    def trigger_squash(self, sx=1.14, sy=0.86):
        self.squash_x = sx
        self.squash_y = sy
        self.squash_vx = 0.0
        self.squash_vy = 0.0

    def trigger_hop(self, impulse=-9.5):
        self.hop_vy = impulse
        self.trigger_squash(0.90, 1.12)

    def trigger_spin(self):
        """原地绕竖直中轴线优雅转圈 360°（蓄力微蹲 → 踮脚轻盈浮空自转 + 3D星光丝带 → Q弹落地定格）。"""
        self.twirl_active = True
        self.twirl_t = 0.0
        self.twirl_dur = 1.25
        self.twirl_landed = False
        self._twirl_spark_acc = 0.0
        self.tail_boost = 1.5
        self.trigger_squash(1.12, 0.88)
        self.spawn("star", 6, origin="feet")
        self.sfx.play("sparkle")

    def act(self, name, ms, on_end=None):
        self.act_token += 1
        tok = self.act_token
        self.state = name
        if ms and ms > 0:
            QTimer.singleShot(ms, lambda: self._end_act(tok, on_end))

    def _end_act(self, tok, on_end):
        if tok != self.act_token:
            return
        if on_end:
            on_end()
        self.state = "idle"

    def _chat_open(self):
        return self.chat_panel is not None and self.chat_panel.isVisible()

    # ================= 60fps 核心主循环 =================
    def _tick(self):
        now = time.time()
        dt = min(0.05, max(0.004, now - self.last_tick_ts))
        self.last_tick_ts = now
        self.t += dt

        # 饱食/心情缓慢自然变化
        if random.random() < 0.0007:
            self.bond["satiety"] = max(0, self.bond["satiety"] - 1)
            delta_m = 0.8 if self.sleeping else -0.15
            self.bond["mood"] = max(0, min(100, self.bond["mood"] + delta_m))

        # ---- 1. 优先级状态机重算 ----
        if self._holding_pat:
            st = "pat_hold"
        elif self.drag_pos is not None and self._moved:
            st = "drag"
        elif self._returning:
            st = "return"
        elif self.state == "throw":
            st = "throw"
        elif self.state == "feed_hover":
            st = "feed_hover"
        elif self.ai_thinking:
            st = "work"
        elif self.choreo.is_running():
            st = "choreo"
        elif self.burst and now < self.burst[1]:
            st = self.burst[0]
        elif self.state in ("eat", "pat", "cheek", "tail_shock", "tickle", "demo", "joy", "wake"):
            st = self.state
        elif self.sleeping:
            st = "sleep"
        elif self.walk_target is not None:
            st = "walk"
        elif self._chat_open():
            st = "think"
        else:
            st = "idle"

        if st != self.state and st in ("idle", "walk", "sleep", "think", "work", "choreo"):
            self.state = st

        # 推进专属动作编舞时间轴
        if st == "choreo":
            self.choreo.update(dt)

        # ---- 2. 长按摸头持续检测 ----
        if self.drag_pos is not None and not self._moved and self._press_zone == "head":
            if now - self._press_time > 0.34:
                if not self._holding_pat:
                    self._holding_pat = True
                    self.touch()
                    self.say(random.choice(LINES["pat_hold"]), 3000)
                if now - self._last_hold_heart > 0.32:
                    self._last_hold_heart = now
                    self.spawn("heart", 3, origin="head")
                    self.trigger_squash(1.06, 0.94)
                    self._add_bond(mood=2, affection=1)
                    self.sfx.play("pat")

        # ---- 3. 动势遮断姿态切换 ----
        self._request_pose(self._desired_pose(st))
        if self.swap_t < 1.0:
            prev_t = self.swap_t
            self.swap_t = min(1.0, self.swap_t + dt * 5.6)  # ~180ms 完成
            if prev_t < 0.42 <= self.swap_t and self.pending_pose is not None:
                self.current_pose = self.pending_pose
                self.pending_pose = None
                self.trigger_squash(0.93, 1.08)

        # ---- 4. 弹簧弹性与旋转物理更新 ----
        # 二阶果冻弹性回弹到 (1.0, 1.0)
        k_sq, c_sq = 190.0, 16.0
        self.squash_vx += (-k_sq * (self.squash_x - 1.0) - c_sq * self.squash_vx) * dt
        self.squash_vy += (-k_sq * (self.squash_y - 1.0) - c_sq * self.squash_vy) * dt
        self.squash_x = max(0.74, min(1.28, self.squash_x + self.squash_vx * dt))
        self.squash_y = max(0.74, min(1.28, self.squash_y + self.squash_vy * dt))

        # 局部跳跃重力和落地回弹
        if self.hop_y < 0.0 or self.hop_vy < 0.0:
            self.hop_vy += 38.0 * dt
            self.hop_y += self.hop_vy * 60.0 * dt * 0.16
            if self.hop_y >= 0.0:
                self.hop_y = 0.0
                self.hop_vy = 0.0
                self.trigger_squash(1.13, 0.87)

        # 原地竖直轴 360° 优雅转圈进度推进
        if self.twirl_active:
            self.twirl_t += dt
            # 起势微蹲结束后，转圈过程中持续洒出星光
            if 0.14 <= self.twirl_t <= 1.06:
                self._twirl_spark_acc += dt
                if self._twirl_spark_acc >= 0.085:
                    self._twirl_spark_acc = 0.0
                    self.spawn("star", 2, origin="center")
            # 轻盈落地瞬间：Q弹挤压 + 撒花庆祝收尾
            if self.twirl_t >= 1.06 and not self.twirl_landed:
                self.twirl_landed = True
                self.trigger_squash(1.15, 0.85)
                self.spawn("confetti", 14, origin="head")
                self.spawn("star", 6, origin="feet")
                self.sfx.play("pop")
            if self.twirl_t >= self.twirl_dur:
                self.twirl_active = False
                self.twirl_t = 0.0

        # 拖拽钟摆/情绪摇摆角弹簧
        target_angle = self._target_tilt(st)
        k_ang = 120.0 if st == "drag" else 95.0
        c_ang = 11.0 if st == "drag" else 13.0
        self.swing_vel += (-k_ang * (self.swing_angle - target_angle) - c_ang * self.swing_vel) * dt
        self.swing_angle = max(-34.0, min(34.0, self.swing_angle + self.swing_vel * dt))

        # 尾巴兴奋度自然衰减
        self.tail_boost = max(0.0, self.tail_boost - dt * 1.4)

        # ---- 5. 类 Live2D 细节：眼球追随鼠标 + 靠近害羞 + 自然眨眼 ----
        cur = QCursor.pos()
        eye_center_x = self.x() + self.pad_x + self.pet_w * 0.44
        eye_center_y = self.y() + self.pad_top + self.pet_h * 0.35
        dx_m = cur.x() - eye_center_x
        dy_m = cur.y() - eye_center_y
        dist_m = math.hypot(dx_m, dy_m)
        tx_look = max(-1.0, min(1.0, dx_m / 240.0))
        ty_look = max(-1.0, min(1.0, dy_m / 200.0))
        lerp = min(1.0, dt * 11.0)
        self.look_x += (tx_look - self.look_x) * lerp
        self.look_y += (ty_look - self.look_y) * lerp

        # 鼠标靠近小萝莉脸部时微微脸红害羞！
        near_blush = 0.85 if dist_m < self.pet_w * 0.55 and st in ("idle", "think") else 0.0
        if st in ("pat", "pat_hold", "cheek", "joy"):
            near_blush = 1.0
        self.blush_level += (near_blush - self.blush_level) * min(1.0, dt * 4.5)

        # 自然眨眼状态机（偶发可爱快速双眨）
        if self.blink_stage == 0:
            if now >= self.next_blink:
                self.blink_stage = 1
                self.blink_double = (random.random() < 0.22)
        elif self.blink_stage == 1:
            self.blink_t = min(1.0, self.blink_t + dt * 13.5)
            if self.blink_t >= 1.0:
                self.blink_stage = 2
        elif self.blink_stage == 2:
            self.blink_t = max(0.0, self.blink_t - dt * 10.5)
            if self.blink_t <= 0.0:
                if self.blink_double:
                    self.blink_double = False
                    self.blink_stage = 1
                else:
                    self.blink_stage = 0
                    self.next_blink = now + random.uniform(2.6, 5.4)

        # ---- 6. 窗口位移动力学（回屏 / 抛物线甩飞 / 漫步） ----
        g = QDesktopWidget().availableGeometry()
        min_x = g.left() - self.pad_x + 8
        max_x = g.right() - self.width() + self.pad_x - 8
        min_y = g.top() - self.pad_top + 8
        max_y = g.bottom() - self.height() + self.pad_bot - 4

        if st == "return":
            tx = max(min_x, min(max_x, self.x()))
            ty = max(min_y, min(max_y, self.y()))
            dx, dy = tx - self.x(), ty - self.y()
            if abs(dx) < 3 and abs(dy) < 3:
                self.move(tx, ty)
                self._returning = False
                self.state = "idle"
                self.trigger_squash(1.10, 0.90)
                self.say(random.choice(LINES["drop"]), 2400)
            else:
                step_x = int(dx * 0.14) or (1 if dx > 0 else -1)
                step_y = int(dy * 0.14) or (1 if dy > 0 else -1)
                self.move(self.x() + step_x, self.y() + step_y)
        elif st == "throw":
            # 留下速度残影
            if len(self.trails) == 0 or math.hypot(self.vx, self.vy) > 6.0:
                self.trails.append({
                    "gx": self.x(), "gy": self.y(),
                    "angle": self.swing_angle, "alpha": 0.42, "pose": self.current_pose,
                })
                if len(self.trails) > 6:
                    self.trails.pop(0)
            self.vy += 42.0 * dt
            self.vx *= math.pow(0.78, dt)
            nx = self.x() + self.vx * dt * 60.0
            ny = self.y() + self.vy * dt * 60.0
            bounced = False
            if nx < min_x:
                nx = min_x
                self.vx = abs(self.vx) * 0.62
                bounced = True
            elif nx > max_x:
                nx = max_x
                self.vx = -abs(self.vx) * 0.62
                bounced = True
            if ny < min_y:
                ny = min_y
                self.vy = abs(self.vy) * 0.55
                bounced = True
            if ny > max_y:
                ny = max_y
                if abs(self.vy) > 4.2:
                    self.vy = -abs(self.vy) * 0.52
                    self.vx *= 0.80
                    self.trigger_squash(1.22, 0.78)
                    self.spawn("star", 6, origin="feet")
                    self.sfx.play("bounce")
                    if random.random() < 0.45:
                        self.say(random.choice(LINES["bounce"]), 1800)
                else:
                    self.vx = self.vy = 0.0
                    self.state = "idle"
                    self.trigger_squash(1.16, 0.84)
                    self.spawn("star", 4, origin="feet")
                    self.sfx.play("bounce")
                    self.say(random.choice(LINES["drop"]), 2500)
            elif bounced:
                self.trigger_squash(0.84, 1.16)
                self.spawn("star", 5, origin="center")
                self.sfx.play("bounce")
            self.move(int(round(nx)), int(round(ny)))
        elif st == "walk":
            dx = self.walk_target - self.x()
            if abs(dx) < 4:
                self.walk_target = None
                self.next_walk = now + random.uniform(18, 38)
                self.state = "idle"
            else:
                speed = 78.0 * dt
                step = min(abs(dx), speed)
                self.move(int(round(self.x() + (step if dx > 0 else -step))), self.y())
                self.facing = 1 if dx > 0 else -1

        # 残影衰减
        for tr in self.trails[:]:
            tr["alpha"] -= dt * 2.2
            if tr["alpha"] <= 0.02:
                self.trails.remove(tr)

        # 屏外安全兜底
        if st not in ("drag", "throw", "return") and (
            self.x() < min_x - 30 or self.x() > max_x + 30 or
            self.y() < min_y - 30 or self.y() > max_y + 30
        ):
            self._returning = True

        # ---- 7. 自主行为与环境粒子 ----
        if st == "idle" and not self._chat_open():
            if now >= self.next_walk and self.bond["mood"] > 25:
                self._start_walk()
            elif now >= self.next_idle:
                self._idle_act()
                self.next_idle = now + random.uniform(11, 22)
            if self.bond["mood"] < 30 and random.random() < 0.0012:
                self.say(random.choice(LINES["lowmood"]), 3500)
        if st == "sleep":
            if now >= self.next_zzz:
                self.spawn("zzz", 1, origin="head")
                self.next_zzz = now + random.uniform(1.1, 1.7)
            if now >= self.next_dream:
                self.say(random.choice(LINES["dream"]), 3200)
                self.next_dream = now + random.uniform(22, 42)
        if st in ("idle", "think") and now >= self.next_bubble_part:
            self.spawn("bubble", 2, origin="head")
            self.next_bubble_part = now + random.uniform(4.5, 9.5)
        if st == "work" and random.random() < 0.14:
            self.spawn("spark", 1, origin="center")
        if not self.sleeping and st == "idle" and now - self.last_action > 95:
            self._sleep()

        # ---- 8. 粒子动力学更新 ----
        for pt in self.parts[:]:
            pt["x"] += pt["vx"] * dt * 60.0
            pt["y"] += pt["vy"] * dt * 60.0
            pt["life"] -= dt
            pt["rot"] += pt["vrot"] * dt
            if pt["kind"] == "bubble":
                pt["x"] += math.sin(self.t * 4.5 + pt["seed"]) * 0.45
            elif pt["kind"] == "confetti":
                pt["vy"] += 4.8 * dt
                pt["vx"] *= math.pow(0.45, dt)
                pt["x"] += math.sin(self.t * 7.0 + pt["seed"]) * 0.8
            elif pt["kind"] == "heart":
                pt["x"] += math.sin(self.t * 5.0 + pt["seed"]) * 0.4
            elif pt["kind"] == "zzz":
                pt["x"] += 0.35
            if pt["life"] <= 0:
                self.parts.remove(pt)

        # ---- 9. 气泡跟随、聊天窗贴身跟随、同步状态到 3D WebGL 引擎并刷新前后景特效 ----
        if self.bubble.isVisible():
            self.bubble.step_anim(dt)
            self.bubble.anchor_to_pet(self)
        if self.chat_panel is not None and self.chat_panel.isVisible():
            self.chat_panel.follow_pet(self)

        self._push_state_to_web()
        self.update()
        self.fx_overlay.update()

    def _target_tilt(self, st):
        if st == "drag":
            # 随拖拽速度摇摆（在 mouseMoveEvent 里注入角速度冲量）
            return 4.0 * math.sin(self.t * 7.5)
        if st == "throw":
            return max(-28.0, min(28.0, self.vx * 1.45))
        if st == "walk":
            return 4.5 * math.sin(self.t * 10.0)
        if st in ("celebrate", "joy", "welcome"):
            return 6.0 * math.sin(self.t * 9.0)
        if st in ("pat", "pat_hold", "cheek"):
            return 3.5 * math.sin(self.t * 5.5)
        if st in ("tickle", "tail_shock"):
            return 9.0 * math.sin(self.t * 18.0)
        if st == "sleep":
            return 2.0 * math.sin(self.t * 1.4)
        if st == "work":
            return 1.2 * math.sin(self.t * 3.0)
        return 1.2 * math.sin(self.t * 1.8)

    # ================= 60fps 透明底命中区 + 后景舞台特效渲染 =================
    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)

        # 在人物核心站立区域绘 alpha=1（肉眼 100% 不可见，但确保 Windows 透明窗体可稳定点中拖拽，外围空白穿透桌面！）
        hit_rect = QRectF(
            self.pad_x + self.pet_w * 0.10,
            self.pad_top + self.pet_h * 0.04,
            self.pet_w * 0.80,
            self.pet_h * 0.94,
        )
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(0, 0, 0, 1))
        p.drawRoundedRect(hit_rect, 48, 48)

        # 1. 工作态科技光晕背光（在 3D 模型后方）
        if self.state in ("work", "think"):
            cx = self.pad_x + self.pet_w * 0.5
            cy = self.pad_top + self.pet_h * 0.52
            r_glow = self.pet_w * (0.62 + 0.04 * math.sin(self.t * 4.5))
            rg = QRadialGradient(cx, cy, r_glow)
            rg.setColorAt(0.0, QColor(90, 195, 255, 95 if self.state == "work" else 52))
            rg.setColorAt(0.55, QColor(125, 215, 255, 45 if self.state == "work" else 20))
            rg.setColorAt(1.0, QColor(125, 215, 255, 0))
            p.setPen(Qt.NoPen)
            p.setBrush(rg)
            p.drawEllipse(QPointF(cx, cy), r_glow, r_glow * 1.1)

            if self.state == "work":
                p.save()
                p.translate(cx, cy)
                p.rotate(self.t * 42.0)
                pen = QPen(QColor(110, 210, 255, 130), 2.0, Qt.DashLine)
                p.setPen(pen)
                p.setBrush(Qt.NoBrush)
                p.drawEllipse(QPointF(0, 0), self.pet_w * 0.56, self.pet_h * 0.34)
                p.restore()

        # 2. 转圈后景舞台光环与后景 3D 螺旋星光丝带
        if self.twirl_active and 0.14 <= self.twirl_t <= 1.06:
            twirl_u = (self.twirl_t - 0.14) / 0.92
            ease = twirl_u * twirl_u * (3.0 - 2.0 * twirl_u)
            twirl_phase = ease * math.tau
            twirl_lift = -26.0 * math.sin(twirl_u * math.pi)
            self._draw_twirl_stage_and_ribbons(p, twirl_u, twirl_phase, twirl_lift, front=False)

        # 3. 12 大专属编舞后景舞台光效（聚光灯 / 海浪 / 云朵 / 双层全息环）
        if self.choreo.is_running():
            self.choreo.draw_back(p)
        p.end()

    def _draw_twirl_stage_and_ribbons(self, p, u, phase, lift_y, front=False):
        """绘制原地 360° 转圈时的脚底舞台光环 + 3D 前后分层双螺旋星光丝带。"""
        cx = self.pad_x + self.pet_w * 0.5
        foot_y = self.pad_top + self.pet_h * 0.96
        env = math.sin(max(0.0, min(1.0, u)) * math.pi)
        if env <= 0.02:
            return

        # 脚底柔光圆环（仅在后景层画一次，衬托踮脚浮空感）
        if not front:
            ring_rx = self.pet_w * (0.44 + 0.08 * env)
            ring_ry = self.pet_w * 0.11
            rg = QRadialGradient(cx, foot_y, ring_rx)
            rg.setColorAt(0.0, QColor(120, 210, 255, int(105 * env)))
            rg.setColorAt(0.65, QColor(165, 225, 255, int(48 * env)))
            rg.setColorAt(1.0, QColor(165, 225, 255, 0))
            p.setPen(Qt.NoPen)
            p.setBrush(rg)
            p.drawEllipse(QPointF(cx, foot_y), ring_rx, ring_ry)

            p.setPen(QPen(QColor(125, 215, 255, int(165 * env)), 1.8))
            p.setBrush(Qt.NoBrush)
            p.drawEllipse(QPointF(cx, foot_y), ring_rx * 0.85, ring_ry * 0.78)

        # 双螺旋星光丝带（冰蓝 + 樱粉）：按 sin(ang) 拆分身前/身后段，形成真实 3D 环绕感
        ribbons = (
            (0.0, QColor(102, 206, 255), 0.56),
            (math.pi, QColor(255, 152, 198), 0.52),
        )
        steps = 28
        for offset, base_col, rad_ratio in ribbons:
            rx = self.pet_w * rad_ratio
            prev_pt = None
            prev_z = None
            for i in range(steps + 1):
                frac = i / float(steps)  # 0(尾) -> 1(头)
                ang = phase * 1.45 + offset - (1.0 - frac) * 2.5
                x = cx + math.cos(ang) * rx
                # 丝带随旋转自裙摆优雅螺旋上升到肩颈
                y_base = self.pad_top + self.pet_h * (0.86 - 0.56 * frac) + lift_y * 0.55
                y = y_base + math.sin(ang) * (self.pet_h * 0.045)
                z = math.sin(ang)  # z >= 0 在人物身前，z < 0 在人物身后
                pt = QPointF(x, y)

                if prev_pt is not None:
                    is_front_seg = ((z + prev_z) * 0.5) >= 0.0
                    if is_front_seg == front:
                        c = QColor(base_col)
                        # 身前更明亮、身后略柔和，尾部渐隐
                        alpha_mul = (1.0 if front else 0.48) * env * math.sin(frac * math.pi)
                        c.setAlpha(int(max(0, min(235, 235 * alpha_mul))))
                        width = (3.8 if front else 2.4) * (0.4 + 0.8 * frac)
                        pen = QPen(c, width)
                        pen.setCapStyle(Qt.RoundCap)
                        p.setPen(pen)
                        p.drawLine(prev_pt, pt)
                prev_pt = pt
                prev_z = z

            # 丝带前端闪耀小星点
            head_ang = phase * 1.45 + offset
            head_front = math.sin(head_ang) >= 0.0
            if head_front == front:
                hx = cx + math.cos(head_ang) * rx
                hy = self.pad_top + self.pet_h * 0.30 + lift_y * 0.55 + math.sin(head_ang) * (self.pet_h * 0.045)
                sc = QColor(255, 250, 220, int(245 * env))
                p.setPen(Qt.NoPen)
                p.setBrush(sc)
                p.drawEllipse(QPointF(hx, hy), 4.2, 4.2)

    def _draw_particles(self, p):
        for pt in self.parts:
            ratio = max(0.0, min(1.0, pt["life"] / max(0.01, pt["max"])))
            alpha = int(255 * min(1.0, ratio * 1.5))
            x, y, s = pt["x"], pt["y"], pt["size"]
            kind = pt["kind"]

            if kind == "heart":
                p.save()
                p.translate(x, y)
                sc = 0.65 + 0.45 * math.sin((1.0 - ratio) * math.pi)
                p.scale(sc, sc)
                c = QColor(pt["color"])
                c.setAlpha(alpha)
                p.setPen(Qt.NoPen)
                p.setBrush(c)
                p.drawEllipse(QPointF(-s * 0.32, -s * 0.25), s * 0.36, s * 0.36)
                p.drawEllipse(QPointF(s * 0.32, -s * 0.25), s * 0.36, s * 0.36)
                p.drawPolygon(QPolygonF([
                    QPointF(-s * 0.65, -s * 0.05),
                    QPointF(s * 0.65, -s * 0.05),
                    QPointF(0, s * 0.78),
                ]))
                p.restore()
            elif kind == "star":
                p.save()
                p.translate(x, y)
                p.rotate(pt["rot"])
                c = QColor(pt["color"])
                c.setAlpha(alpha)
                p.setPen(Qt.NoPen)
                p.setBrush(c)
                path = QPainterPath()
                path.moveTo(0, -s)
                path.quadTo(s * 0.18, -s * 0.18, s, 0)
                path.quadTo(s * 0.18, s * 0.18, 0, s)
                path.quadTo(-s * 0.18, s * 0.18, -s, 0)
                path.quadTo(-s * 0.18, -s * 0.18, 0, -s)
                p.drawPath(path)
                p.restore()
            elif kind == "confetti":
                p.save()
                p.translate(x, y)
                p.rotate(pt["rot"])
                flip = math.cos(self.t * 10.0 + pt["seed"])
                c = QColor(pt["color"])
                c.setAlpha(alpha)
                p.setPen(Qt.NoPen)
                p.setBrush(c)
                p.drawRoundedRect(QRectF(-s * 0.65, -s * 0.32 * abs(flip) - 1.2, s * 1.3, s * 0.65 * abs(flip) + 2.4), 2, 2)
                p.restore()
            elif kind == "bubble":
                c_edge = QColor(125, 202, 255, alpha)
                c_fill = QColor(210, 240, 255, int(alpha * 0.35))
                p.setPen(QPen(c_edge, 1.5))
                p.setBrush(c_fill)
                p.drawEllipse(QPointF(x, y), s, s)
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(255, 255, 255, int(alpha * 0.85)))
                p.drawEllipse(QPointF(x - s * 0.32, y - s * 0.32), s * 0.26, s * 0.26)
            elif kind == "zzz":
                c = QColor(110, 145, 225, alpha)
                p.setPen(c)
                f = QFont("Microsoft YaHei", int(max(9, s * 1.15)), QFont.Bold)
                p.setFont(f)
                p.drawText(QPointF(x, y), "Z" if s > 11 else "z")
            elif kind == "spark":
                c = QColor(100, 210, 255, alpha)
                p.setPen(Qt.NoPen)
                p.setBrush(c)
                p.drawEllipse(QPointF(x, y), s * 0.45, s * 0.45)

    # ================= 粒子发射器 =================
    def spawn(self, kind, n, origin="head"):
        cx = self.pad_x + self.pet_w * 0.5
        if origin == "head":
            oy = self.pad_top + self.pet_h * 0.18
            spread_x = self.pet_w * 0.36
        elif origin == "feet":
            oy = self.pad_top + self.pet_h * 0.90
            spread_x = self.pet_w * 0.35
        elif origin == "tail":
            cx = self.pad_x + self.pet_w * (0.82 if self.facing > 0 else 0.18)
            oy = self.pad_top + self.pet_h * 0.55
            spread_x = self.pet_w * 0.16
        else:
            oy = self.pad_top + self.pet_h * 0.45
            spread_x = self.pet_w * 0.42

        confetti_palette = [
            "#FF6B9D", "#FFD166", "#56CCF2", "#7CE0C3", "#B388FF", "#FF9F43",
        ]
        star_palette = ["#FFD452", "#74D2FF", "#FF9AC2", "#FFF1A6"]
        heart_palette = ["#FF648E", "#FF85A8", "#FF4F7B"]

        for _ in range(n):
            if kind == "confetti":
                ang = random.uniform(-math.pi * 0.92, -math.pi * 0.08)
                spd = random.uniform(2.8, 6.2)
                vx, vy = math.cos(ang) * spd, math.sin(ang) * spd
                life = random.uniform(1.1, 1.9)
                size = random.uniform(6.0, 10.0)
                col = random.choice(confetti_palette)
            elif kind == "heart":
                vx = random.uniform(-0.9, 0.9)
                vy = random.uniform(-2.1, -1.0)
                life = random.uniform(0.85, 1.4)
                size = random.uniform(8.0, 13.5)
                col = random.choice(heart_palette)
            elif kind == "star":
                ang = random.uniform(0, math.tau)
                spd = random.uniform(1.2, 3.2)
                vx, vy = math.cos(ang) * spd, math.sin(ang) * spd - 0.8
                life = random.uniform(0.6, 1.15)
                size = random.uniform(6.5, 12.5)
                col = random.choice(star_palette)
            elif kind == "zzz":
                vx = random.uniform(0.1, 0.45)
                vy = random.uniform(-1.0, -0.65)
                life = random.uniform(1.3, 1.9)
                size = random.uniform(9.5, 14.0)
                col = "#7095E8"
            elif kind == "spark":
                vx = random.uniform(-1.2, 1.2)
                vy = random.uniform(-1.8, -0.5)
                life = random.uniform(0.5, 1.0)
                size = random.uniform(4.5, 8.5)
                col = "#64D2FF"
            else:  # bubble
                vx = random.uniform(-0.4, 0.4)
                vy = random.uniform(-1.4, -0.75)
                life = random.uniform(1.1, 1.8)
                size = random.uniform(5.0, 10.5)
                col = "#85CEFF"

            self.parts.append({
                "kind": kind,
                "x": cx + random.uniform(-spread_x, spread_x),
                "y": oy + random.uniform(-16, 16),
                "vx": vx,
                "vy": vy,
                "size": size,
                "life": life,
                "max": life,
                "rot": random.uniform(0, 360),
                "vrot": random.uniform(-220, 220),
                "seed": random.uniform(0, 10),
                "color": col,
            })

    # ================= 独立气泡控制 =================
    def say(self, text, ms=3400):
        self.bubble_token += 1
        tok = self.bubble_token
        self.bubble_until = time.time() + ms / 1000.0
        self.bubble.show_message(text)
        self.bubble.anchor_to_pet(self)
        QTimer.singleShot(ms, lambda: self._hide_bubble(tok))

    def _hide_bubble(self, tok):
        if tok == self.bubble_token:
            self.bubble.hide()

    # ================= 分区判定与丰富互动 =================
    def _hit_zone(self, local_pos):
        u = (local_pos.x() - self.pad_x) / float(max(1, self.pet_w))
        v = (local_pos.y() - self.pad_top) / float(max(1, self.pet_h))
        if self.facing < 0:
            u = 1.0 - u
        if u < -0.05 or u > 1.08 or v < -0.04 or v > 1.05:
            return None
        # 尾巴区域（右侧伸出的大鲸鱼尾）
        if u > 0.66 and 0.40 <= v <= 0.72:
            return "tail"
        # 头顶摸头区
        if v < 0.30:
            return "head"
        # 脸颊区
        if 0.30 <= v < 0.47 and 0.14 <= u <= 0.76:
            return "cheek"
        return "body"

    def touch(self):
        self.last_action = time.time()
        if self.sleeping:
            self._wake()

    def _add_bond(self, mood=0, affection=0, satiety=0):
        self.bond["mood"] = max(0, min(100, self.bond["mood"] + mood))
        self.bond["affection"] += affection
        self.bond["satiety"] = max(0, min(10, self.bond["satiety"] + satiety))

    def _register_click(self):
        now = time.time()
        self.click_times = [t for t in self.click_times if now - t < 1.35] + [now]
        if len(self.click_times) >= 3:
            self.click_times = []
            self.burst = ("celebrate", now + 3.4)
            self.trigger_hop(-10.5)
            self.tail_boost = 1.6
            self.spawn("confetti", 32, origin="head")
            self.spawn("star", 10, origin="center")
            self.spawn("heart", 8, origin="head")
            self.sfx.play("celebrate")
            self.say(random.choice(LINES["celebrate"]), 3400)
            self._add_bond(mood=10, affection=3)
            return True
        return False

    def pat(self):
        self.touch()
        if self._register_click():
            return
        self.act("pat", 2400)
        self.trigger_squash(1.10, 0.90)
        self.tail_boost = 1.1
        self.spawn("heart", 5, origin="head")
        self.sfx.play("pat")
        self._add_bond(mood=5, affection=1)
        self.say(random.choice(LINES["pat"]), 2600)

    def poke_cheek(self):
        self.touch()
        if self._register_click():
            return
        self.act("cheek", 2200)
        self.trigger_squash(1.16, 0.86)
        self.spawn("bubble", 4, origin="head")
        self.spawn("heart", 3, origin="head")
        self.sfx.play("pop")
        self._add_bond(mood=4, affection=1)
        self.say(random.choice(LINES["cheek"]), 2600)

    def pinch_tail(self):
        self.touch()
        self.act("tail_shock", 1800)
        self.trigger_hop(-11.0)
        self.tail_boost = 2.2
        self.spawn("star", 8, origin="tail")
        self.sfx.play("tail")
        self._add_bond(mood=2, affection=1)
        self.say(random.choice(LINES["tail"]), 2800)

    def feed(self, custom_line=None):
        self.touch()
        self.act("eat", 3200)
        self.trigger_squash(1.08, 0.92)
        self.tail_boost = 1.2
        self.sfx.play("eat")
        if custom_line:
            self._add_bond(mood=8, affection=2, satiety=1)
            self.spawn("star", 8, origin="head")
            self.spawn("heart", 5, origin="head")
            self.say(custom_line, 3600)
        elif self.bond["satiety"] >= 6:
            self.say(random.choice(LINES["full"]), 3000)
        else:
            self._add_bond(mood=7, affection=1, satiety=1)
            self.spawn("heart", 5, origin="head")
            self.spawn("star", 4, origin="center")
            self.say(random.choice(LINES["feed"]), 2800)

    def tickle(self):
        self.touch()
        if self._register_click():
            return
        self.act("tickle", 2600)
        self.trigger_hop(-7.5)
        self.tail_boost = 1.4
        self.spawn("star", 7, origin="center")
        self.sfx.play("pop")
        self._add_bond(mood=6, affection=1)
        self.say(random.choice(LINES["tickle"]), 2600)

    def praise(self):
        self.touch()
        self.burst = ("joy", time.time() + 3.2)
        self.trigger_hop(-9.5)
        self.tail_boost = 1.6
        self.spawn("heart", 10, origin="head")
        self.spawn("confetti", 22, origin="head")
        self.sfx.play("celebrate")
        self._add_bond(mood=10, affection=2)
        self.say(random.choice(LINES["praise"]), 3200)

    def demo_pose(self, kind):
        self.touch()
        self.expr_override = ""
        self.expr_override_until = 0.0
        self.choreo.stop()
        self.twirl_active = False
        self.walk_target = None
        line_map = {k: line for k, _, _, line in ACTION_CATALOG}
        if kind == "spin":
            self.act("joy", 2100)
            self.trigger_spin()
            self.say(line_map.get("spin", "原地优雅转圈圈～看我的小裙摆！✨💃"), 2400)
        else:
            self.choreo.start(kind)
            self.state = "choreo"
            self.say(line_map.get(kind, "看我的专属表演！✨"), 3200)

    def demo_expression(self, expr_id):
        """主动切换并展示 10 种丰富的 3D 小表情 + 头顶动漫情绪徽章！"""
        if expr_id == "sleep":
            self.expr_override = ""
            self.expr_override_until = 0.0
            self._sleep()
            return
        self.touch()
        self.choreo.stop()
        if expr_id == "normal":
            self.expr_override = ""
            self.expr_override_until = 0.0
            self.state = "idle"
            self.trigger_squash(1.06, 0.94)
            self.say("恢复元气满满的日常笑脸啦～ 😊✨", 2400)
            self._push_state_to_web(force=True)
            return
        meta = {k: (part, sfx, line) for k, _, part, sfx, line in EXPRESSION_CATALOG}
        part, sfx_name, line = meta.get(expr_id, ("star", "sparkle", "看我的小表情！✨"))
        self.expr_override = expr_id
        self.expr_override_until = time.time() + 5.0
        self.tail_boost = 1.5 if expr_id in ("love", "happy", "yummy") else 0.9
        self.trigger_hop(-6.5) if expr_id in ("happy", "love", "surprised", "yummy") else self.trigger_squash(1.10, 0.90)
        self.spawn(part, 8, origin="head")
        self.sfx.play(sfx_name)
        self.say(line, 4200)
        self._push_state_to_web(force=True)

    def _start_walk(self):
        g = QDesktopWidget().availableGeometry()
        min_x = g.left() - self.pad_x + 20
        max_x = g.right() - self.width() + self.pad_x - 20
        if max_x <= min_x:
            return
        self.walk_target = random.randint(min_x, max_x)
        self.state = "walk"
        if random.random() < 0.45:
            self.say(random.choice(LINES["walk"]), 2600)

    def _idle_act(self):
        roll = random.random()
        if roll < 0.55:
            self.say(random.choice(LINES["idle"]), 3800)
            self.spawn("bubble", 3, origin="head")
            self.tail_boost = 0.8
        elif roll < 0.80:
            self.trigger_hop(-7.5)
            self.spawn("star", 4, origin="feet")
        else:
            self.tail_boost = 1.2
            self.spawn("star", 4, origin="head")

    def toggle_sleep(self):
        if self.sleeping:
            self._wake()
        else:
            self._sleep()

    def _sleep(self):
        self.sleeping = True
        self.walk_target = None
        self.state = "sleep"
        self.sfx.play("sleep")
        self.spawn("zzz", 2, origin="head")
        self.say(random.choice(LINES["sleep"]), 3200)
        self.next_dream = time.time() + 20

    def _wake(self):
        self.sleeping = False
        self.last_action = time.time()
        self.act("wake", 1800)
        self.trigger_hop(-8.5)
        self.sfx.play("pop")
        self.say(random.choice(LINES["wake"]), 2600)

    # ================= 拖放桌面文件投喂 =================
    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()
            self.touch()
            self.state = "feed_hover"
            self.trigger_squash(1.06, 0.94)
            self.say("哇！要喂我吃文件吗？张嘴——啊呜 🍊✨", 2500)
        else:
            e.ignore()

    def dragLeaveEvent(self, _e):
        if self.state == "feed_hover":
            self.state = "idle"

    def dropEvent(self, e):
        urls = e.mimeData().urls()
        if not urls:
            self.state = "idle"
            return
        e.acceptProposedAction()
        path = urls[0].toLocalFile()
        name = os.path.basename(path) or "神秘小零食"
        ext = os.path.splitext(name)[1].lower()
        # 如果直接拖入 .vrm / .glb / .gltf 专业 3D 模型文件，瞬间一键导入并变身！
        if ext in (".vrm", ".glb", ".gltf") and os.path.exists(path):
            import shutil
            os.makedirs(MODELS_DIR, exist_ok=True)
            mid = f"drop3d_{int(time.time())}"
            fname = f"{mid}{ext}"
            shutil.copy2(path, os.path.join(MODELS_DIR, fname))
            disp = os.path.splitext(name)[0][:14]
            customs = load_custom_models()
            customs.insert(0, {
                "id": mid,
                "name": disp,
                "tag": ext.upper().lstrip(".") + " 专属模型",
                "file": fname,
                "desc": f"拖拽导入 3D 模型 ({name})",
                "line": f"哇！专属 3D「{disp}」变身成功！如朝向不对，滚轮转正后右键设为默认正面哦 ✨🐳",
            })
            save_custom_models(customs)
            self.state = "idle"
            self.apply_model(mid)
            return

        short = name if len(name) <= 18 else (name[:15] + "…")
        if ext in (".py", ".js", ".ts", ".java", ".go", ".cpp", ".c", ".json", ".html"):
            line = f"咔嚓咔嚓吃掉《{short}》！代码味脆脆的，算力 +100 💻✨"
        elif ext in (".png", ".jpg", ".jpeg", ".gif", ".webp"):
            line = f"哇～把《{short}》嚼嚼嚼吃掉啦，好漂亮的味道 🎨✨"
        elif ext in (".pdf", ".doc", ".docx", ".md", ".txt", ".pptx", ".xlsx"):
            line = f"一口吞掉《{short}》！知识库暴涨，我变聪明啦 📖🍊"
        else:
            line = f"啊呜～把《{short}》吃干抹净啦！（放心原文件完好无损哦）✨"
        self.feed(custom_line=line)

    # ================= 鼠标交互（拖拽弹簧 / 甩飞 / 分区点击 / 长按摸头） =================
    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            zone = self._hit_zone(e.pos())
            if zone is None:
                e.ignore()
                return
            self.drag_pos = e.globalPos() - self.frameGeometry().topLeft()
            self._press_pos = e.globalPos()
            self._press_time = time.time()
            self._press_zone = zone
            self._moved = False
            self._holding_pat = False
            self._last_hold_heart = 0.0
            self.samples = [(time.time(), e.globalPos().x(), e.globalPos().y())]
            self.walk_target = None
            self.choreo.stop()
            if self.sleeping:
                self._wake()
            e.accept()

    def mouseMoveEvent(self, e):
        if self.drag_pos is not None and (e.buttons() & Qt.LeftButton):
            dist = (e.globalPos() - self._press_pos).manhattanLength()
            if not self._moved and dist > 7:
                self._moved = True
                self._holding_pat = False
                self.state = "drag"
                self.trigger_squash(0.90, 1.12)
                self.sfx.play("grab")
                if random.random() < 0.7:
                    self.say(random.choice(LINES["grab"]), 2200)
            if self._moved:
                old_x = self.x()
                self.move(e.globalPos() - self.drag_pos)
                if self.chat_panel is not None and self.chat_panel.isVisible():
                    self.chat_panel.follow_pet(self)
                dx = self.x() - old_x
                # 虚拟弹簧角速度冲量：拖得越快，身体像被拎住领口一样自然荡秋千！
                self.swing_vel += max(-280.0, min(280.0, -dx * 16.0))
                now = time.time()
                self.samples.append((now, e.globalPos().x(), e.globalPos().y()))
                self.samples = [s for s in self.samples if now - s[0] < 0.12]
            e.accept()
        else:
            zone = self._hit_zone(e.pos())
            if zone == "head":
                self.setCursor(Qt.OpenHandCursor)
            elif zone is not None:
                self.setCursor(Qt.PointingHandCursor)
            else:
                self.setCursor(Qt.ArrowCursor)

    def mouseDoubleClickEvent(self, e):
        if e.button() == Qt.LeftButton and self._hit_zone(e.pos()) is not None:
            self.open_chat()
            e.accept()

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton and self.drag_pos is not None:
            moved = self._moved
            was_hold = self._holding_pat
            zone = self._press_zone
            self.drag_pos = None
            self._holding_pat = False
            self._moved = False

            if was_hold:
                self.state = "idle"
                return
            if not moved:
                if zone == "head":
                    self.pat()
                elif zone == "cheek":
                    self.poke_cheek()
                elif zone == "tail":
                    self.pinch_tail()
                else:
                    self.tickle()
                return

            self.touch()
            vx = vy = 0.0
            if len(self.samples) >= 2:
                t0, x0, y0 = self.samples[0]
                t1, x1, y1 = self.samples[-1]
                dt_s = max(0.025, t1 - t0)
                vx = (x1 - x0) / dt_s / 60.0
                vy = (y1 - y0) / dt_s / 60.0
            speed = math.hypot(vx, vy)
            if speed > 6.5:
                self.vx = max(-32.0, min(32.0, vx))
                self.vy = max(-30.0, min(30.0, vy))
                self.state = "throw"
                self.say(random.choice(LINES["throw"]), 2200)
                self.spawn("star", 6, origin="center")
            else:
                self.state = "idle"
                self.trigger_squash(1.14, 0.86)
                self.sfx.play("bounce")
                self.say(random.choice(LINES["drop"]), 2400)

    def wheelEvent(self, e):
        """滚轮 360° 自由旋转欣赏 3D 建模各个角度！"""
        delta = e.angleDelta().y()
        if delta != 0:
            self.user_yaw = (self.user_yaw + (18.0 if delta > 0 else -18.0)) % 360.0
            self.touch()
            e.accept()

    def reset_yaw(self):
        self.user_yaw = 0.0
        self.trigger_squash(1.06, 0.94)
        self.say("转回正面看着主人啦～ 👀✨", 2000)

    def calibrate_front_yaw(self):
        """将当前滚轮转到的角度永久保存为该 3D 模型的默认正面（完美适配混元/Tripo 任意导出朝向）。"""
        self.base_yaw = (self.base_yaw + self.user_yaw) % 360.0
        self.user_yaw = 0.0
        set_model_yaw_offset(self.model_id, self.base_yaw)
        self._push_state_to_web(force=True)
        self.trigger_squash(1.08, 0.92)
        self.spawn("star", 8, origin="head")
        self.sfx.play("sparkle")
        self.say("记住啦！以后都用这个角度正对着主人哦 📌✨", 2800)

    def contextMenuEvent(self, e):
        self._build_menu().exec_(e.globalPos())

    # ================= 菜单 / 聊天联动 / 余额查询 / 置顶 =================
    def _build_menu(self):
        menu = QMenu()
        menu.setStyleSheet("""
            QMenu {
                background: #ffffff; border: 1px solid #bfe0f5; border-radius: 10px;
                padding: 5px; font-family: 'Microsoft YaHei'; font-size: 13px; color: #243b55;
            }
            QMenu::item { padding: 6px 20px 6px 14px; border-radius: 6px; }
            QMenu::item:selected { background: #e3f4ff; color: #1967a3; }
            QMenu::separator { height: 1px; background: #e3f0f9; margin: 4px 8px; }
        """)
        menu.addAction(QAction("💬 和她聊天 (双击 / Alt+Q)", self, triggered=self.open_chat))
        menu.addAction(QAction("👗 换装与 3D 头饰衣橱（6套时装+5款头饰）", self, triggered=self.open_wardrobe))

        outfit_menu = menu.addMenu("👗 快捷换装（小鲸鱼 3D）")
        for o in WHALE_OUTFITS:
            oid = o["id"]
            outfit_menu.addAction(QAction(
                f"{'✓ ' if oid == self.outfit_id else ''}{o['name']}", self,
                triggered=lambda _=False, x=oid: self.apply_outfit(x),
            ))

        acc_menu = menu.addMenu("🎀 快捷戴 3D 头饰")
        for a in WHALE_ACCESSORIES:
            aid = a["id"]
            acc_menu.addAction(QAction(
                f"{'✓ ' if aid == self.accessory_id else ''}{a['name']}", self,
                triggered=lambda _=False, x=aid: self.apply_accessory(x),
            ))

        menu.addAction(QAction("🧊 3D 模型库（切换 / 导入 .vrm .glb）", self, triggered=self.open_model_hub))

        fit_menu = menu.addMenu("🧩 快捷切换 3D 人物模型")
        for item in get_available_models():
            mid = item["id"]
            act = QAction(f"{'✓ ' if mid == self.model_id else ''}{item['name']}", self,
                          triggered=lambda _=False, x=mid: self.apply_model(x))
            fit_menu.addAction(act)

        menu.addAction(QAction("💰 查看 DeepSeek 余额", self, triggered=self.check_balance_bubble))
        menu.addSeparator()
        menu.addAction(QAction("🖐 摸摸头（脸红）", self, triggered=self.pat))
        menu.addAction(QAction("🍊 投喂欧润吉", self, triggered=lambda: self.feed()))
        menu.addAction(QAction("💕 夸夸她（撒花庆祝）", self, triggered=self.praise))
        menu.addAction(QAction("😆 挠痒痒", self, triggered=self.tickle))
        menu.addAction(QAction("🐳 偷偷捏尾巴", self, triggered=self.pinch_tail))

        pose_menu = menu.addMenu("🎭 动作与姿态展示（13种）")
        for kind, label, _, _ in ACTION_CATALOG:
            pose_menu.addAction(QAction(label, self, triggered=lambda _=False, k=kind: self.demo_pose(k)))

        expr_menu = menu.addMenu("😊 小表情展示（10种）")
        for eid, label, _, _, _ in EXPRESSION_CATALOG:
            expr_menu.addAction(QAction(label, self, triggered=lambda _=False, x=eid: self.demo_expression(x)))

        menu.addAction(QAction("💤 睡觉 / 叫醒", self, triggered=self.toggle_sleep))
        menu.addAction(QAction("📊 养成好感度", self, triggered=self.show_bond))
        menu.addSeparator()

        sfx_act = QAction("🔊 交互音效", self, checkable=True)
        sfx_act.setChecked(self.sfx.enabled)
        sfx_act.triggered.connect(self.toggle_sound)
        menu.addAction(sfx_act)

        menu.addAction(QAction("📌 将当前朝向设为默认正面", self, triggered=self.calibrate_front_yaw))
        menu.addAction(QAction("🔄 3D 视角归正（滚轮可360°旋转）", self, triggered=self.reset_yaw))
        menu.addAction(QAction("👀 召回屏幕右下角", self, triggered=self.reset_position))
        menu.addAction(QAction("⚙️ 设置", self, triggered=self.open_settings))
        menu.addSeparator()
        menu.addAction(QAction("🙈 隐藏到托盘", self, triggered=self._hide_all))
        menu.addAction(QAction("❌ 退出桌宠", self, triggered=self._quit))
        return menu

    def toggle_sound(self, checked):
        self.sfx.enabled = bool(checked)
        self.cfg["sound_enabled"] = self.sfx.enabled
        save_cfg(self.cfg)
        if self.sfx.enabled:
            self.sfx.play("sparkle")
            self.say("交互音效已开启！叮咚～ 🔊✨", 2200)
        else:
            self.say("已静音陪伴模式～ 🔇", 2200)

    def check_balance_bubble(self):
        self.touch()
        self.act("work", 3500)
        self.say("正在帮主人查 DeepSeek 账户余额… 💰", 3000)
        self._bal_sig = BalanceSignals()
        self._bal_sig.result.connect(self._on_bubble_balance)
        threading.Thread(target=fetch_deepseek_balance, args=(dict(self.cfg), self._bal_sig), daemon=True).start()

    def _on_bubble_balance(self, text, ok):
        if ok:
            self.burst = ("joy", time.time() + 2.5)
            self.spawn("star", 6, origin="head")
            self.sfx.play("sparkle")
            self.say(f"DeepSeek {text} 💰✨", 4500)
        else:
            self.say(f"查余额遇到小问题：{text} 🥺", 4000)

    def _hide_all(self):
        self.bubble.hide()
        if self.chat_panel is not None:
            self.chat_panel.tts.stop()
            self.chat_panel.hide()
        self.hide()

    def show_pet(self):
        self.show()
        self.raise_()
        self.touch()
        self.trigger_hop(-7.0)

    def reset_position(self):
        self._position_bottom_right()
        self.show_pet()
        self.say("咻——闪现回右下角啦！✨", 2400)

    def _tray_activated(self, reason):
        if reason == QSystemTrayIcon.DoubleClick:
            self.show_pet()

    def show_bond(self):
        b = self.bond
        self.spawn("heart", 5, origin="head")
        self.sfx.play("sparkle")
        self.say(
            "好感度 %d 💕 · 心情 %d%% · 饱食 %d/10 🍊" % (b["affection"], int(b["mood"]), b["satiety"]),
            4200,
        )

    def _quit(self):
        save_bond(self.bond)
        self.bubble.hide()
        if self.chat_panel is not None:
            self.chat_panel.tts.stop()
            self.chat_panel.close()
        self._unregister_global_hotkey()
        QApplication.instance().quit()

    def _position_bottom_right(self):
        g = QDesktopWidget().availableGeometry()
        x = g.right() - self.width() + self.pad_x - 24
        y = g.bottom() - self.height() + self.pad_bot - 12
        self.move(x, y)

    def _keep_top(self):
        if not self.isVisible():
            return
        try:
            import ctypes
            from ctypes import wintypes
            u = ctypes.windll.user32
            u.SetWindowPos.argtypes = [
                wintypes.HWND, wintypes.HWND,
                ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.UINT,
            ]
            u.SetWindowPos(
                wintypes.HWND(int(self.winId())), wintypes.HWND(-1),
                0, 0, 0, 0, 0x0001 | 0x0002 | 0x0010,
            )
            if self.bubble.isVisible():
                u.SetWindowPos(
                    wintypes.HWND(int(self.bubble.winId())), wintypes.HWND(-1),
                    0, 0, 0, 0, 0x0001 | 0x0002 | 0x0010,
                )
        except Exception:
            pass

    def _ensure_chat_panel(self):
        if self.chat_panel is None:
            self.chat_panel = DeluxeChatPanel(
                cfg=self.cfg,
                server=self.asset_server,
                load_memory_fn=load_chat_memory,
                save_memory_fn=save_chat_memory,
                trim_memory_fn=trim_memory,
                build_context_fn=build_chat_context,
                call_deepseek_fn=call_deepseek,
                fetch_balance_fn=fetch_deepseek_balance,
                stream_signals_cls=StreamSignals,
                balance_signals_cls=BalanceSignals,
                save_cfg_fn=save_cfg,
            )
            self.chat_panel.thinking_changed.connect(self._on_ai_thinking)
            self.chat_panel.reply_succeeded.connect(self._on_ai_replied)
            self.chat_panel.reply_failed.connect(self._on_ai_failed)
            self.chat_panel.emotion_detected.connect(self._on_ai_emotion)
            self.chat_panel.pet_action_requested.connect(self._on_chat_command)
        return self.chat_panel

    def open_chat(self):
        self.touch()
        panel = self._ensure_chat_panel()
        first_open = not panel.isVisible()
        panel.show()
        if first_open:
            panel._manual_moved = False
            panel.anchor_to_pet(self, force=True)
        panel.raise_()
        panel.activateWindow()
        panel.inp.setFocus()
        self.say("海洋气泡聊天室展开啦～随时听主人吩咐！💬✨", 2600)

    def toggle_chat(self):
        if self.chat_panel is not None and self.chat_panel.isVisible():
            self.chat_panel.hide()
        else:
            if not self.isVisible():
                self.show_pet()
            self.open_chat()

    def _on_ai_thinking(self, thinking):
        self.ai_thinking = thinking
        if thinking:
            self.touch()
            self.expr_override = "think"
            self.expr_override_until = time.time() + 18.0
            self.spawn("spark", 8, origin="center")
            self.say(random.choice(LINES["work_start"]), 4000)
            self._push_state_to_web(force=True)
        elif self.expr_override == "think":
            self.expr_override = ""
            self.expr_override_until = 0.0

    def _on_ai_emotion(self, mood):
        """AI 情绪自动联动 3D 小鲸鱼表情、头顶 3D 徽章与粒子特效。"""
        if mood == "sleep":
            self._sleep()
            return
        self.expr_override = mood if mood != "normal" else ""
        self.expr_override_until = time.time() + 5.5
        part_map = {
            "love": "heart", "shy": "heart", "happy": "star",
            "yummy": "spark", "pout": "star", "surprised": "bubble",
            "dizzy": "star", "think": "spark",
        }
        self.spawn(part_map.get(mood, "star"), 7, origin="head")
        self.tail_boost = 1.6 if mood in ("love", "happy", "yummy") else 1.0
        self._push_state_to_web(force=True)

    def _on_chat_command(self, kind, arg):
        """用户在对话框里通过自然语言直接操控 3D 小鲸鱼换装/戴头饰/做动作。"""
        if kind == "outfit":
            self.apply_outfit(arg)
        elif kind == "accessory":
            self.apply_accessory(arg)
        elif kind == "pose":
            if arg == "wave":
                self.touch()
                self.act("welcome", 2600)
                self.trigger_hop(-6.0)
                self.spawn("star", 6, origin="head")
                self.say("嗨嗨主人～我在这里挥手手呢！👋🐳", 2600)
            else:
                self.demo_pose(arg)
        elif kind == "feed":
            self.feed()
        elif kind == "pat":
            self.pat()
        elif kind == "sleep":
            if arg == "on":
                self._sleep()
            else:
                self._wake()
        elif kind == "expr":
            self.demo_expression(arg)

    def _on_ai_replied(self, reply):
        self.ai_thinking = False
        if not self.sleeping:
            self.burst = ("celebrate", time.time() + 2.4)
            self.trigger_hop(-8.0)
            self.spawn("confetti", 14, origin="head")
            self.spawn("star", 6, origin="head")
            self.sfx.play("celebrate")
            preview = re.sub(r"```[\s\S]*?```", "[代码]", reply).replace("\n", " ").strip()
            if len(preview) > 28:
                preview = preview[:26] + "…"
            self.say(preview if preview else random.choice(LINES["work_done"]), 4200)
        self._add_bond(mood=6, affection=2)

    def _on_ai_failed(self):
        self.ai_thinking = False
        if self.expr_override == "think":
            self.expr_override = ""
            self.expr_override_until = 0.0
        self.say(random.choice(LINES["work_error"]), 3600)

    def _register_global_hotkey(self):
        """注册 Windows 全局快捷键 Alt+Q，随时随地一键唤起/收起小鲸鱼对话框。"""
        self._hotkey_filter = None
        try:
            import ctypes
            from ctypes import wintypes

            MOD_ALT = 0x0001
            VK_Q = 0x51
            HOTKEY_ID = 0x5748  # 'WH'
            WM_HOTKEY = 0x0312

            if ctypes.windll.user32.RegisterHotKey(None, HOTKEY_ID, MOD_ALT, VK_Q):
                pet_ref = self

                class _HotkeyFilter(QAbstractNativeEventFilter):
                    def nativeEventFilter(self, event_type, message):
                        if event_type in (b"windows_generic_MSG", "windows_generic_MSG"):
                            msg = wintypes.MSG.from_address(int(message))
                            if msg.message == WM_HOTKEY and msg.wParam == HOTKEY_ID:
                                QTimer.singleShot(0, pet_ref.toggle_chat)
                                return True, 0
                        return False, 0

                self._hotkey_filter = _HotkeyFilter()
                QApplication.instance().installNativeEventFilter(self._hotkey_filter)
        except Exception:
            self._hotkey_filter = None

    def _unregister_global_hotkey(self):
        try:
            import ctypes
            if getattr(self, "_hotkey_filter", None) is not None:
                QApplication.instance().removeNativeEventFilter(self._hotkey_filter)
                self._hotkey_filter = None
            ctypes.windll.user32.UnregisterHotKey(None, 0x5748)
        except Exception:
            pass

    def open_settings(self):
        if self.settings is None or not self.settings.isVisible():
            self.settings = SettingsPanel(self.cfg)
            self.settings.settings_saved.connect(self._on_settings_saved)
        self.settings.show()
        self.settings.raise_()
        self.settings.activateWindow()

    def _on_settings_saved(self):
        self.sfx.enabled = bool(self.cfg.get("sound_enabled", True))
        if self.chat_panel is not None:
            self.chat_panel.refresh_balance()


if __name__ == "__main__":
    QApplication.setAttribute(Qt.AA_ShareOpenGLContexts, True)
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    from PyQt5.QtNetwork import QLocalServer, QLocalSocket

    _probe = QLocalSocket()
    _probe.connectToServer("ocean_loli_pet_single")
    if _probe.waitForConnected(300):
        sys.exit(0)
    _guard = QLocalServer()
    _guard.listen("ocean_loli_pet_single")

    cfg = load_cfg()
    pet = Pet(cfg)
    pet.show()
    pet._register_global_hotkey()
    sys.exit(app.exec_())
