# -*- coding: utf-8 -*-
"""专业 3D 模型库管理（.vrm / .glb）+ 原版小鲸鱼 3D 生成向导 + 本地轻量资产 HTTP 服务。"""
import http.server
import json
import os
import shutil
import socketserver
import subprocess
import threading
import time
import urllib.parse

from PyQt5.QtCore import Qt, QUrl, pyqtSignal
from PyQt5.QtGui import QDesktopServices
from PyQt5.QtWidgets import (
    QFileDialog, QFrame, QGridLayout, QHBoxLayout, QInputDialog, QLabel,
    QMessageBox, QPushButton, QScrollArea, QVBoxLayout, QWidget,
)

BASE = os.path.dirname(os.path.abspath(__file__))
WEB_DIR = os.path.join(BASE, "web")
MODELS_DIR = os.path.join(BASE, "assets", "models")
ORIG_ART = os.path.join(BASE, "assets", "小萝莉_透明.png")
CUSTOM_MODELS_JSON = os.path.join(MODELS_DIR, "custom_models.json")
MODEL_PREFS_JSON = os.path.join(MODELS_DIR, "model_prefs.json")

WHALE_OUTFITS = [
    {"id": "classic", "tex": "classic",      "name": "🌊 原版海洋洋装",     "swatch": "#8ea2f5", "desc": "原汁原味蓝紫海洋洋装 + 薄荷鲸鱼角与大尾巴",            "line": "换回最经典的海洋蓝裙子啦！海的味道～ 🌊✨"},
    {"id": "maid",    "tex": "ice_princess", "name": "🎀 蓝白蕾丝女仆装",   "swatch": "#7cc8ff", "desc": "真实 3D 白色蕾丝女仆围裙 + 双蓝蝴蝶结 + 荷叶蕾丝发箍", "line": "女仆小鲸鱼报道！主人今天想先吃欧润吉还是先聊天呀 🎀✨"},
    {"id": "sailor",  "tex": "midnight",     "name": "⚓ 海洋水手服 JK",    "swatch": "#385ba8", "desc": "真实 3D 藏青双白杠水手披肩领 + 胸前领结 + 迷你水手帽", "line": "换上海洋水手服 JK！今天也要元气满满扬帆起航 ⚓🌊"},
    {"id": "wizard",  "tex": "midnight",     "name": "🔮 星空小魔女装",     "swatch": "#4359b8", "desc": "真实 3D 俏皮尖顶魔女帽 + 金星领扣 + 立体深蓝星空披风", "line": "小鲸鱼魔法少女变身！给主人的工作施加好运魔法 🔮✨"},
    {"id": "winter",  "tex": "ice_princess", "name": "❄️ 冰雪毛绒冬日斗篷", "swatch": "#9ce0ff", "desc": "真实 3D 雪白毛绒披肩斗篷 + 双毛球系带 + 冰蓝暖暖围巾", "line": "披上暖乎乎的雪白毛绒斗篷啦，冬天也要陪主人哦 ❄️🧣"},
    {"id": "sakura",  "tex": "sakura",       "name": "🌸 樱花偶像打歌服",   "swatch": "#ff9ec4", "desc": "樱花粉裙 + 真实 3D 巨型腰后飘带大蝴蝶结 + 珍珠樱花胸花", "line": "樱花偶像打歌服登场！转个圈看看背后的大蝴蝶结吧 🌸💕"},
]

WHALE_ACCESSORIES = [
    {"id": "pink_bow",   "name": "🎀 原版粉红大蝴蝶结", "desc": "戴在双鲸鱼角正中间，100% 还原原画蝴蝶结！", "line": "戴上原版同款粉红大蝴蝶结啦！超可爱对不对 🎀✨"},
    {"id": "crown",      "name": "👑 海洋黄金小皇冠",   "desc": "镶嵌海蓝宝石的立体 3D 小皇冠",             "line": "戴上黄金小皇冠，今天起叫我鲸鱼小公主！👑✨"},
    {"id": "halo",       "name": "👼 冰蓝发光天使光环", "desc": "头顶悬浮微晃的发光冰蓝天使光环",           "line": "头顶冒出天使光环啦～乖巧陪主人上班 👼💫"},
    {"id": "sunglasses", "name": "🕶️ 海洋酷炫墨镜",     "desc": "冰蓝边框立体墨镜，冲浪跳舞超拉风",         "line": "墨镜一戴，谁都不爱！走起冲浪去～ 🕶️🌊"},
    {"id": "none",       "name": "✨ 清爽无额外头饰",   "desc": "保持原生态双蓝鲸鱼角清爽造型",             "line": "摘下头饰轻装上阵啦～ 🐳"},
]


def get_outfit_by_id(oid):
    for o in WHALE_OUTFITS:
        if o["id"] == oid:
            return o
    return WHALE_OUTFITS[0]


def get_accessory_by_id(aid):
    for a in WHALE_ACCESSORIES:
        if a["id"] == aid:
            return a
    return WHALE_ACCESSORIES[0]


BUILTIN_MODELS = [
    {
        "id": "vroid_a",
        "name": "元气学院少女 A",
        "tag": "VRoid 官方 VRM",
        "file": "AvatarSample_A.vrm",
        "desc": "完整 55 骨骼 + 头发/裙摆物理飘动 + 丰富表情口型",
        "line": "换上元气少女 A 造型啦！试试滚轮 360° 转着看我吧 ✨",
    },
    {
        "id": "vroid_b",
        "name": "紫发双马尾少女 B",
        "tag": "VRoid 官方 VRM",
        "file": "AvatarSample_B.vrm",
        "desc": "长发双马尾飘逸 + MToon 二次元着色 + 物理摇曳",
        "line": "紫发双马尾造型切换成功！转圈时头发会飘起来哦～ 💫",
    },
    {
        "id": "vroid_c",
        "name": "酷甜时尚造型 C",
        "tag": "VRoid 官方 VRM",
        "file": "AvatarSample_C.vrm",
        "desc": "机能潮流穿搭 + 全身骨骼动作兼容 + 眨眼盯屏",
        "line": "酷甜时尚造型登场！来一场桌面偶像热舞吧 🎵✨",
    },
]


def load_model_prefs():
    if not os.path.exists(MODEL_PREFS_JSON):
        return {}
    try:
        with open(MODEL_PREFS_JSON, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def get_model_yaw_offset(model_id):
    prefs = load_model_prefs()
    entry = prefs.get(model_id, {})
    try:
        return float(entry.get("yaw_offset", 0.0))
    except Exception:
        return 0.0


def set_model_yaw_offset(model_id, deg):
    os.makedirs(MODELS_DIR, exist_ok=True)
    prefs = load_model_prefs()
    entry = prefs.get(model_id, {})
    entry["yaw_offset"] = round(float(deg) % 360.0, 2)
    prefs[model_id] = entry
    with open(MODEL_PREFS_JSON, "w", encoding="utf-8") as f:
        json.dump(prefs, f, ensure_ascii=False, indent=2)


def open_orig_art_folder():
    """在资源管理器中直接打开并选中原版海洋小萝莉透明立绘，方便上传生成 3D。"""
    if os.path.exists(ORIG_ART):
        subprocess.Popen(["explorer", f"/select,{ORIG_ART}"])
    else:
        subprocess.Popen(["explorer", os.path.join(BASE, "assets")])


def load_custom_models():
    if not os.path.exists(CUSTOM_MODELS_JSON):
        return []
    try:
        with open(CUSTOM_MODELS_JSON, encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, list):
            return []
        return [m for m in data if isinstance(m, dict) and os.path.exists(os.path.join(MODELS_DIR, m.get("file", "")))]
    except Exception:
        return []


def save_custom_models(items):
    os.makedirs(MODELS_DIR, exist_ok=True)
    with open(CUSTOM_MODELS_JSON, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=2)


def get_available_models():
    out = []
    # 自定义导入的专属 3D 模型（如原版小鲸鱼少女 .glb）排在最前面！
    for m in load_custom_models():
        if os.path.exists(os.path.join(MODELS_DIR, m["file"])):
            out.append(dict(m, builtin=False))
    for m in BUILTIN_MODELS:
        if os.path.exists(os.path.join(MODELS_DIR, m["file"])):
            out.append(dict(m, builtin=True))
    return out


def get_model_by_id(mid):
    avail = get_available_models()
    for m in avail:
        if m["id"] == mid:
            return m
    return avail[0] if avail else dict(BUILTIN_MODELS[0], builtin=True)


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def translate_path(self, path):
        clean = urllib.parse.unquote(path.split("?", 1)[0])
        if clean.startswith("/models/"):
            rel = clean[len("/models/"):].lstrip("/\\")
            return os.path.join(MODELS_DIR, rel)
        if clean.startswith("/assets/"):
            rel = clean[len("/assets/"):].lstrip("/\\")
            return os.path.join(BASE, "assets", rel)
        rel = clean.lstrip("/\\")
        return os.path.join(WEB_DIR, rel)

    def end_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def log_message(self, format, *args):
        pass


class _ThreadingServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


class LocalAssetServer:
    """仅监听 127.0.0.1 随机空闲端口，为本地 WebGL 视口提供高速离线 VRM/GLB 服务。"""

    def __init__(self):
        self.server = _ThreadingServer(("127.0.0.1", 0), _QuietHandler)
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def viewer_url(self, model_file, outfit_id="classic", acc_id="pink_bow"):
        o = get_outfit_by_id(outfit_id)
        tex_id = o.get("tex", o["id"])
        q_m = urllib.parse.quote(f"/models/{model_file}")
        q_o = urllib.parse.quote(f"/models/whale_outfits/{tex_id}.jpg")
        q_oid = urllib.parse.quote(o["id"])
        q_a = urllib.parse.quote(acc_id or "none")
        return f"http://127.0.0.1:{self.port}/viewer.html?model={q_m}&outfit={q_o}&outfit_id={q_oid}&acc={q_a}"

    def outfit_url(self, outfit_id):
        o = get_outfit_by_id(outfit_id)
        tex_id = o.get("tex", o["id"])
        return f"http://127.0.0.1:{self.port}/models/whale_outfits/{urllib.parse.quote(tex_id)}.jpg"

    def model_url(self, model_file):
        return f"http://127.0.0.1:{self.port}/models/{urllib.parse.quote(model_file)}"

    def chat_url(self, theme="ocean"):
        q_t = urllib.parse.quote(theme or "ocean")
        return f"http://127.0.0.1:{self.port}/chat.html?theme={q_t}"


class ModelHubPanel(QWidget):
    """专业 3D 模型库（.vrm / .glb 切换 + 原版小鲸鱼 3D 一键生成向导）。"""
    model_selected = pyqtSignal(str)

    def __init__(self, current_model_id="vroid_a", parent=None):
        super().__init__(parent)
        self.current_id = current_model_id
        self.setWindowTitle("🧊 专业 3D 模型库 · 原版小鲸鱼 3D 导入向导")
        self.setWindowFlags(Qt.Dialog | Qt.WindowStaysOnTopHint)
        self.resize(650, 620)
        self.setStyleSheet("""
            QWidget { background:#f3faff; font-family:'Microsoft YaHei'; color:#23394d; }
            QLabel#titleLbl { font-size:17px; font-weight:bold; color:#1c5d91; }
            QLabel#subLbl { font-size:12px; color:#5a7e9c; }
            QFrame#wizardBox {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #e5f5ff, stop:1 #f0f9ff);
                border:1.5px solid #9bd2fa; border-radius:12px;
            }
            QFrame#card {
                background:white; border:1.5px solid #d2e9fa; border-radius:14px;
            }
            QFrame#cardActive {
                background:#eef8ff; border:2px solid #4aaef0; border-radius:14px;
            }
            QLabel#tagLbl {
                background:#e5f4ff; color:#2b7ab8; border-radius:7px;
                padding:2px 8px; font-size:11px;
            }
            QPushButton#wearBtn {
                background:#5fb8f0; color:white; border:none; border-radius:10px;
                padding:7px 12px; font-size:12px; font-weight:bold;
            }
            QPushButton#wearBtn:hover { background:#3da1e3; }
            QPushButton#activeBtn {
                background:#66cfa2; color:white; border:none; border-radius:10px;
                padding:7px 12px; font-size:12px; font-weight:bold;
            }
            QPushButton#importBtn {
                background:#5fb8f0; color:white; border:none; border-radius:11px;
                padding:8px 14px; font-size:13px; font-weight:bold;
            }
            QPushButton#importBtn:hover { background:#3ea3e6; }
            QPushButton#stepBtn {
                background:white; color:#1e6ea8; border:1px solid #9fd4f8;
                border-radius:9px; padding:6px 11px; font-size:12px; font-weight:bold;
            }
            QPushButton#stepBtn:hover { background:#daf0ff; }
            QPushButton#delBtn {
                background:#fff0f3; color:#d95b7a; border:1px solid #f7ccd6;
                border-radius:8px; padding:5px 8px; font-size:11px;
            }
            QPushButton#delBtn:hover { background:#ffe0e7; }
            QScrollArea { border:none; background:transparent; }
        """)

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 14)
        root.setSpacing(10)

        head = QHBoxLayout()
        tb = QVBoxLayout()
        t = QLabel("🧊 专业 3D 模型库（支持 .vrm / .glb / 自动绑骨骨骼）")
        t.setObjectName("titleLbl")
        sub = QLabel("支持直接把 .glb / .vrm 拖到桌宠身上变身；滚轮可 360° 旋转，右键可「设为默认正面」")
        sub.setObjectName("subLbl")
        tb.addWidget(t)
        tb.addWidget(sub)
        head.addLayout(tb, 1)

        imp = QPushButton("➕ 导入 .glb / .vrm")
        imp.setObjectName("importBtn")
        imp.clicked.connect(self._on_import)
        head.addWidget(imp)
        root.addLayout(head)

        # ---- 🐳 3 步还原原版小鲸鱼少女专属 3D 模型向导 ----
        wiz = QFrame()
        wiz.setObjectName("wizardBox")
        wl = QVBoxLayout(wiz)
        wl.setContentsMargins(13, 10, 13, 10)
        wl.setSpacing(7)
        wt = QLabel("🐳 3 步把原版「海洋小鲸鱼少女」立绘变成 100% 还原的精细 3D 建模：")
        wt.setStyleSheet("font-size:13px; font-weight:bold; color:#15598c; background:transparent;")
        wl.addWidget(wt)

        wd = QLabel(
            "① 点下方按钮定位原版立绘 小萝莉_透明.png  →  "
            "② 上传到「腾讯混元3D」或「Tripo3D（推荐点 Auto-Rig 自动绑骨让四肢都会动！）」导出 .glb  →  "
            "③ 直接把 .glb 拖到桌宠身上或点右上角导入！"
        )
        wd.setWordWrap(True)
        wd.setStyleSheet("font-size:11.5px; color:#366182; background:transparent;")
        wl.addWidget(wd)

        btn_row = QHBoxLayout()
        b_art = QPushButton("📂 ① 定位原版小萝莉立绘")
        b_art.setObjectName("stepBtn")
        b_art.clicked.connect(open_orig_art_folder)
        btn_row.addWidget(b_art)

        b_hy = QPushButton("🌊 ② 打开腾讯混元 3D ↗")
        b_hy.setObjectName("stepBtn")
        b_hy.clicked.connect(lambda: QDesktopServices.openUrl(QUrl("https://3d.hunyuan.tencent.com")))
        btn_row.addWidget(b_hy)

        b_tr = QPushButton("🦴 ② 打开 Tripo3D（可自动绑骨）↗")
        b_tr.setObjectName("stepBtn")
        b_tr.clicked.connect(lambda: QDesktopServices.openUrl(QUrl("https://www.tripo3d.ai")))
        btn_row.addWidget(b_tr)

        b_vr = QPushButton("VRoid Hub ↗")
        b_vr.setObjectName("stepBtn")
        b_vr.clicked.connect(lambda: QDesktopServices.openUrl(QUrl("https://hub.vroid.com")))
        btn_row.addWidget(b_vr)
        wl.addLayout(btn_row)
        root.addWidget(wiz)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.grid_host = QWidget()
        self.grid = QGridLayout(self.grid_host)
        self.grid.setSpacing(12)
        self.scroll.setWidget(self.grid_host)
        root.addWidget(self.scroll, 1)

        self.refresh(current_model_id)

    def refresh(self, current_id=None):
        if current_id is not None:
            self.current_id = current_id
        while self.grid.count():
            it = self.grid.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        models = get_available_models()
        for idx, item in enumerate(models):
            self.grid.addWidget(self._build_card(item, item["id"] == self.current_id), idx // 2, idx % 2)

    def _build_card(self, item, is_active):
        frame = QFrame()
        frame.setObjectName("cardActive" if is_active else "card")
        lay = QVBoxLayout(frame)
        lay.setContentsMargins(14, 12, 14, 12)
        lay.setSpacing(6)

        top = QHBoxLayout()
        n = QLabel("✨ " + item["name"])
        n.setStyleSheet("font-size:14px; font-weight:bold; color:#1c476e; background:transparent;")
        tag = QLabel(item.get("tag", "3D 模型"))
        tag.setObjectName("tagLbl")
        top.addWidget(n, 1)
        top.addWidget(tag)
        lay.addLayout(top)

        desc = QLabel(item.get("desc", f"文件：{item['file']}"))
        desc.setWordWrap(True)
        desc.setStyleSheet("font-size:12px; color:#5a758c; background:transparent;")
        lay.addWidget(desc)

        btn_row = QHBoxLayout()
        mid = item["id"]
        wear = QPushButton("✨ 使用中" if is_active else "切换为该 3D 模型")
        wear.setObjectName("activeBtn" if is_active else "wearBtn")
        wear.clicked.connect(lambda _=False, x=mid: self._select(x))
        btn_row.addWidget(wear, 1)
        if not item.get("builtin", True):
            db = QPushButton("删除")
            db.setObjectName("delBtn")
            db.clicked.connect(lambda _=False, x=mid: self._delete(x))
            btn_row.addWidget(db)
        lay.addLayout(btn_row)
        return frame

    def _select(self, mid):
        self.current_id = mid
        self.model_selected.emit(mid)
        self.refresh(mid)

    def _on_import(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "选择本地 3D 模型文件（支持 .glb / .vrm / .gltf）", "",
            "3D 模型 (*.glb *.vrm *.gltf)",
        )
        if not path:
            return
        ext = os.path.splitext(path)[1].lower()
        default_name = os.path.splitext(os.path.basename(path))[0][:14]
        name, ok = QInputDialog.getText(self, "给新 3D 模型起个名字", "模型名称：", text=default_name)
        if not ok or not name.strip():
            return
        name = name.strip()
        mid = f"custom3d_{int(time.time())}"
        fname = f"{mid}{ext}"
        os.makedirs(MODELS_DIR, exist_ok=True)
        shutil.copy2(path, os.path.join(MODELS_DIR, fname))

        customs = load_custom_models()
        customs.insert(0, {
            "id": mid,
            "name": name,
            "tag": ext.upper().lstrip(".") + " 专属模型",
            "file": fname,
            "desc": f"自定义导入 3D 模型 ({os.path.basename(path)})",
            "line": f"专属 3D 模型「{name}」加载完成啦！滚轮可调朝向哦 ✨🧊",
        })
        save_custom_models(customs)
        self._select(mid)

    def _delete(self, mid):
        if QMessageBox.question(
            self, "删除自定义模型", "确定从模型库移除该模型吗？",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        ) != QMessageBox.Yes:
            return
        customs = load_custom_models()
        kept = []
        for item in customs:
            if item["id"] == mid:
                fp = os.path.join(MODELS_DIR, item["file"])
                if os.path.exists(fp):
                    try:
                        os.remove(fp)
                    except OSError:
                        pass
            else:
                kept.append(item)
        save_custom_models(kept)
        if self.current_id == mid:
            self._select("vroid_a")
        else:
            self.refresh()


class Wardrobe3DPanel(QWidget):
    """小鲸鱼专属 3D 换装衣橱（6 套 3D 时装 + 5 款立体 3D 头饰）。"""
    outfit_selected = pyqtSignal(str)
    accessory_selected = pyqtSignal(str)

    def __init__(self, current_outfit="classic", current_acc="pink_bow", parent=None):
        super().__init__(parent)
        self.current_outfit = current_outfit
        self.current_acc = current_acc
        self.setWindowTitle("👗 小鲸鱼 3D 换装与头饰衣橱")
        self.setWindowFlags(Qt.Dialog | Qt.WindowStaysOnTopHint)
        self.resize(620, 580)
        self.setStyleSheet("""
            QWidget { background:#f4fbff; font-family:'Microsoft YaHei'; color:#23394d; }
            QLabel#secLbl { font-size:15px; font-weight:bold; color:#1c5d91; margin-top:4px; }
            QFrame#card { background:white; border:1.5px solid #d2e9fa; border-radius:12px; }
            QFrame#cardActive { background:#ebf7ff; border:2px solid #4aaef0; border-radius:12px; }
            QPushButton#wearBtn {
                background:#5fb8f0; color:white; border:none; border-radius:9px;
                padding:6px 10px; font-size:12px; font-weight:bold;
            }
            QPushButton#wearBtn:hover { background:#3da1e3; }
            QPushButton#activeBtn {
                background:#66cfa2; color:white; border:none; border-radius:9px;
                padding:6px 10px; font-size:12px; font-weight:bold;
            }
            QScrollArea { border:none; background:transparent; }
        """)
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 14)
        root.setSpacing(10)

        t = QLabel("👗 海洋小鲸鱼 3D 换装与头饰衣橱")
        t.setStyleSheet("font-size:17px; font-weight:bold; color:#18588a;")
        root.addWidget(t)
        sub = QLabel("所有服装与立体头饰均实时渲染在原版 3D 小鲸鱼身上，随动作和 360° 旋转同步摆动！")
        sub.setStyleSheet("font-size:12px; color:#5a7e9c;")
        root.addWidget(sub)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.host = QWidget()
        self.lay = QVBoxLayout(self.host)
        self.lay.setSpacing(10)
        scroll.setWidget(self.host)
        root.addWidget(scroll, 1)

        self.refresh(current_outfit, current_acc)

    def refresh(self, outfit_id=None, acc_id=None):
        if outfit_id is not None:
            self.current_outfit = outfit_id
        if acc_id is not None:
            self.current_acc = acc_id
        while self.lay.count():
            it = self.lay.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
            elif it.layout():
                self._clear_layout(it.layout())

        l1 = QLabel("✨ 3D 主题时装（6 套）")
        l1.setObjectName("secLbl")
        self.lay.addWidget(l1)
        g1 = QGridLayout()
        g1.setSpacing(10)
        for i, o in enumerate(WHALE_OUTFITS):
            g1.addWidget(self._make_outfit_card(o, o["id"] == self.current_outfit), i // 2, i % 2)
        self.lay.addLayout(g1)

        l2 = QLabel("🎀 3D 立体穿戴头饰（5 款）")
        l2.setObjectName("secLbl")
        self.lay.addWidget(l2)
        g2 = QGridLayout()
        g2.setSpacing(10)
        for i, a in enumerate(WHALE_ACCESSORIES):
            g2.addWidget(self._make_acc_card(a, a["id"] == self.current_acc), i // 2, i % 2)
        self.lay.addLayout(g2)
        self.lay.addStretch(1)

    def _clear_layout(self, layout):
        while layout.count():
            it = layout.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
            elif it.layout():
                self._clear_layout(it.layout())

    def _make_outfit_card(self, o, active):
        f = QFrame()
        f.setObjectName("cardActive" if active else "card")
        vl = QVBoxLayout(f)
        vl.setContentsMargins(12, 10, 12, 10)
        vl.setSpacing(5)
        top = QHBoxLayout()
        sw = QLabel("●")
        sw.setStyleSheet(f"color:{o['swatch']}; font-size:16px; background:transparent;")
        nm = QLabel(o["name"])
        nm.setStyleSheet("font-size:13px; font-weight:bold; color:#1c476e; background:transparent;")
        top.addWidget(sw)
        top.addWidget(nm, 1)
        vl.addLayout(top)
        ds = QLabel(o["desc"])
        ds.setWordWrap(True)
        ds.setStyleSheet("font-size:11.5px; color:#5a758c; background:transparent;")
        vl.addWidget(ds)
        btn = QPushButton("✨ 穿着中" if active else "换上这套时装")
        btn.setObjectName("activeBtn" if active else "wearBtn")
        oid = o["id"]
        btn.clicked.connect(lambda _=False, x=oid: self._pick_outfit(x))
        vl.addWidget(btn)
        return f

    def _make_acc_card(self, a, active):
        f = QFrame()
        f.setObjectName("cardActive" if active else "card")
        vl = QVBoxLayout(f)
        vl.setContentsMargins(12, 10, 12, 10)
        vl.setSpacing(5)
        nm = QLabel(a["name"])
        nm.setStyleSheet("font-size:13px; font-weight:bold; color:#1c476e; background:transparent;")
        vl.addWidget(nm)
        ds = QLabel(a["desc"])
        ds.setWordWrap(True)
        ds.setStyleSheet("font-size:11.5px; color:#5a758c; background:transparent;")
        vl.addWidget(ds)
        btn = QPushButton("✨ 佩戴中" if active else "戴上这款头饰")
        btn.setObjectName("activeBtn" if active else "wearBtn")
        aid = a["id"]
        btn.clicked.connect(lambda _=False, x=aid: self._pick_acc(x))
        vl.addWidget(btn)
        return f

    def _pick_outfit(self, oid):
        self.current_outfit = oid
        self.outfit_selected.emit(oid)
        self.refresh(oid, self.current_acc)

    def _pick_acc(self, aid):
        self.current_acc = aid
        self.accessory_selected.emit(aid)
        self.refresh(self.current_outfit, aid)
