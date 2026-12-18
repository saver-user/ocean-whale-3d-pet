# -*- coding: utf-8 -*-
"""60fps 专属编舞与前后景舞台特效引擎（ActionChoreographer）
为「动作与姿态展示」中的 12 个重做及新增动作提供：
- 三段式起承转合物理曲线（蓄力 -> 高潮表演 -> 弹性收尾）
- 人物后景层（舞台光环/云朵/海浪/聚光灯/小乌云）与前景层（全息代码/橙汁水花/蒸汽云/大彩虹泡/爱心波/动漫符号）
- 节奏同步的音效与粒子触发回调，且兼容原版及全部换装造型！
"""
import math
import random
from PyQt5.QtCore import QPointF, QRectF, Qt
from PyQt5.QtGui import (
    QColor, QFont, QLinearGradient, QPainterPath, QPen, QPolygonF,
    QRadialGradient,
)

# 动作展示目录元数据（顺序即右键菜单顺序）
ACTION_CATALOG = [
    ("happy", "✌️ 开心三连欢呼舞", 2.45, "耶！！开心得要蹦三尺高啦～ ✌️🎉"),
    ("shy", "😳 害羞扭扭冒蒸汽", 2.80, "呜哇…一直盯着人家看，头顶都要冒白烟啦！😳💨"),
    ("work", "💻 全息极客敲代码", 3.40, "全息终端展开！DeepSeek 算力全开哒哒哒～ 💻⚡"),
    ("eat", "🍊 狂炫欧润吉干饭", 3.00, "啊呜嚼嚼嚼～爆汁大橘子幸福到转圈圈！🍊♪"),
    ("grab", "💫 悬空慌张大摆荡", 2.55, "呜哇哇！谁把我拎到半空啦！脚沾不到地了！！💫💦"),
    ("sleep", "💤 软绵云朵入梦乡", 3.20, "飘到小云朵上抱紧大尾巴…梦见超级大橘子… ☁️💤"),
    ("spin", "🌀 360° 原地优雅转圈", 1.25, "原地优雅转圈圈～看我的小裙摆！✨💃"),
    ("hop", "⬆️ 超级弹簧三段跳", 2.05, "一跳！二跳！超级大跳——duang！🌟"),
    ("dance", "🎵 海洋小偶像热舞", 3.40, "音乐响起！跟上节拍左右摇摆～ 🎵✨"),
    ("bubble_blow", "🫧 吹出彩虹超级大泡", 3.00, "呼——吹出一颗超级大的彩虹泡泡！🫧🌈"),
    ("surf", "🌊 踏浪花酷炫冲刺", 2.85, "海浪来啦！看我脚踏浪花潇洒漂移～ 🌊🏄"),
    ("heart_beam", "💓 发射元气爱心光波", 2.55, "接招吧主人！超级元气爱心暴击——biu！💓✨"),
    ("pout", "😠 傲娇鼓腮重重跺脚", 2.65, "哼！跺脚脚！再不哄我就不理你啦！💢😤"),
]


def _draw_heart(p, cx, cy, s, color, outline=None):
    p.save()
    p.translate(cx, cy)
    p.setBrush(color)
    p.setPen(outline if outline is not None else Qt.NoPen)
    p.drawEllipse(QPointF(-s * 0.32, -s * 0.25), s * 0.36, s * 0.36)
    p.drawEllipse(QPointF(s * 0.32, -s * 0.25), s * 0.36, s * 0.36)
    p.drawPolygon(QPolygonF([
        QPointF(-s * 0.65, -s * 0.05),
        QPointF(s * 0.65, -s * 0.05),
        QPointF(0, s * 0.78),
    ]))
    p.restore()


def _draw_spark_star(p, cx, cy, s, color, rot=0.0):
    p.save()
    p.translate(cx, cy)
    p.rotate(rot)
    p.setPen(Qt.NoPen)
    p.setBrush(color)
    path = QPainterPath()
    path.moveTo(0, -s)
    path.quadTo(s * 0.2, -s * 0.2, s, 0)
    path.quadTo(s * 0.2, s * 0.2, 0, s)
    path.quadTo(-s * 0.2, s * 0.2, -s, 0)
    path.quadTo(-s * 0.2, -s * 0.2, 0, -s)
    p.drawPath(path)
    p.restore()


class ActionChoreographer:
    """管理正在播放的专属编舞动作，每帧输出角色变换修正并渲染专属前后景舞台特效。"""

    def __init__(self, pet):
        self.pet = pet
        self.active = None       # 动作名（不含 spin，spin 由 Pet 专属 Y 轴转圈驱动）
        self.t = 0.0
        self.dur = 2.5
        self._fired = set()      # 节拍一次性事件去重标记
        self._surf_anchor_x = None

    def is_running(self):
        return self.active is not None

    def start(self, kind, dur=None):
        self.active = kind
        self.t = 0.0
        self._fired.clear()
        self._surf_anchor_x = self.pet.x()
        if dur is not None:
            self.dur = dur
        else:
            self.dur = 2.6
            for k, _, d, _ in ACTION_CATALOG:
                if k == kind:
                    self.dur = d
                    break

    def stop(self):
        self.active = None
        self.t = 0.0
        self._fired.clear()

    def _once(self, tag):
        if tag in self._fired:
            return False
        self._fired.add(tag)
        return True

    def desired_pose_and_mood(self):
        """返回编舞期间推荐的 (pose_name, mood_expr)。"""
        k = self.active
        t = self.t
        if k == "happy":
            return "happy", "happy"
        if k == "shy":
            return "shy", "shy"
        if k == "work":
            return ("happy", "happy") if t > self.dur - 0.55 else ("work", "work")
        if k == "eat":
            return ("happy", "happy") if t > self.dur - 0.45 else ("eat", "eat")
        if k == "grab":
            return ("shy", "shy") if t > self.dur - 0.40 else ("grab", "grab")
        if k == "sleep":
            return "sleep", "sleep"
        if k == "hop":
            return "happy", "happy"
        if k == "dance":
            return ("happy", "happy") if int(t * 2.0) % 2 == 0 else ("idle", "happy")
        if k == "bubble_blow":
            return ("happy", "happy") if t > 2.15 else ("idle", "normal")
        if k == "surf":
            return "happy", "happy"
        if k == "heart_beam":
            return ("happy", "happy") if t > 0.42 else ("shy", "shy")
        if k == "pout":
            return ("grab", "grab") if t < 1.85 else ("shy", "shy")
        return None, None

    def update(self, dt):
        """推进编舞时间轴并触发节拍粒子、音效和冲浪位移。"""
        if not self.active:
            return
        self.t += dt
        k = self.active
        t = self.t
        pet = self.pet

        if k == "happy":
            # 三连雀跃：0.15s 左跳、0.85s 右跳、1.55s 超大跳
            if t >= 0.15 and self._once("h1"):
                pet.sfx.play("pop")
                pet.spawn("star", 6, origin="feet")
            if t >= 0.85 and self._once("h2"):
                pet.sfx.play("pop")
                pet.spawn("heart", 6, origin="head")
            if t >= 1.55 and self._once("h3"):
                pet.sfx.play("celebrate")
                pet.spawn("confetti", 28, origin="head")
                pet.spawn("star", 10, origin="center")
        elif k == "shy":
            if t >= 0.25 and self._once("s1"):
                pet.sfx.play("pat")
                pet.spawn("heart", 5, origin="head")
            if t >= 1.15 and self._once("s2"):
                pet.sfx.play("pat")
                pet.spawn("heart", 5, origin="head")
            if t >= 2.05 and self._once("s3"):
                pet.spawn("heart", 6, origin="head")
        elif k == "work":
            if t < self.dur - 0.55 and random.random() < 0.28:
                pet.spawn("spark", 1, origin="center")
            if t >= 0.20 and self._once("w1"):
                pet.sfx.play("sparkle")
            if t >= self.dur - 0.55 and self._once("w_done"):
                pet.sfx.play("celebrate")
                pet.spawn("confetti", 18, origin="head")
                pet.spawn("star", 8, origin="center")
        elif k == "eat":
            for idx, tm in enumerate((0.25, 0.95, 1.65)):
                if t >= tm and self._once(f"e{idx}"):
                    pet.sfx.play("eat")
                    pet.spawn("star", 4, origin="head")
            if t >= 2.50 and self._once("e_done"):
                pet.sfx.play("sparkle")
                pet.spawn("heart", 7, origin="head")
        elif k == "grab":
            if t >= 0.05 and self._once("g1"):
                pet.sfx.play("grab")
                pet.spawn("star", 5, origin="head")
            if t >= 2.15 and self._once("g_land"):
                pet.sfx.play("bounce")
                pet.trigger_squash(1.22, 0.78)
                pet.spawn("star", 8, origin="feet")
        elif k == "sleep":
            if t >= 0.10 and self._once("sl1"):
                pet.sfx.play("sleep")
            if int(t * 1.4) != int((t - dt) * 1.4):
                pet.spawn("zzz", 1, origin="head")
        elif k == "hop":
            # 三段弹簧跳：0.12s 小跳, 0.62s 中跳, 1.25s 超级大跳
            if t >= 0.12 and self._once("jp1"):
                pet.sfx.play("pop")
                pet.spawn("star", 4, origin="feet")
            if t >= 0.62 and self._once("jp2"):
                pet.sfx.play("pop")
                pet.spawn("star", 6, origin="feet")
            if t >= 1.25 and self._once("jp3"):
                pet.sfx.play("celebrate")
                pet.spawn("confetti", 20, origin="feet")
            if t >= 1.86 and self._once("jp_land"):
                pet.sfx.play("bounce")
                pet.spawn("star", 8, origin="feet")
        elif k == "dance":
            beat = int(t / 0.42)
            if beat >= 0 and self._once(f"d_{beat}"):
                if beat % 2 == 0:
                    pet.sfx.play("pop")
                else:
                    pet.sfx.play("sparkle")
                pet.spawn("star" if beat % 2 == 0 else "heart", 3, origin="head")
        elif k == "bubble_blow":
            if t >= 0.55 and self._once("bb1"):
                pet.sfx.play("pat")
            if t >= 2.15 and self._once("bb_pop"):
                pet.sfx.play("pop")
                pet.spawn("bubble", 12, origin="head")
                pet.spawn("star", 10, origin="head")
                pet.trigger_squash(1.12, 0.88)
        elif k == "surf":
            if t >= 0.10 and self._once("sf1"):
                pet.sfx.play("sparkle")
            # 轻盈左右踏浪小幅位移后优雅滑回原位
            if self._surf_anchor_x is not None:
                u = min(1.0, t / self.dur)
                offset_x = math.sin(u * math.tau) * 68.0
                # 自动朝向滑行方向
                vel_x = math.cos(u * math.tau)
                pet.facing = 1 if vel_x >= 0 else -1
                from PyQt5.QtWidgets import QDesktopWidget
                g = QDesktopWidget().availableGeometry()
                nx = int(round(self._surf_anchor_x + offset_x))
                nx = max(g.left() - pet.pad_x + 12, min(g.right() - pet.width() + pet.pad_x - 12, nx))
                pet.move(nx, pet.y())
            if random.random() < 0.35:
                pet.spawn("bubble", 1, origin="feet")
            if t >= self.dur * 0.5 and self._once("sf_turn"):
                pet.sfx.play("pop")
                pet.spawn("star", 6, origin="feet")
        elif k == "heart_beam":
            if t >= 0.42 and self._once("hb1"):
                pet.sfx.play("celebrate")
                pet.spawn("heart", 14, origin="head")
                pet.spawn("star", 8, origin="center")
            if t >= 1.10 and self._once("hb2"):
                pet.sfx.play("pat")
                pet.spawn("heart", 10, origin="head")
        elif k == "pout":
            for idx, tm in enumerate((0.25, 0.78, 1.32)):
                if t >= tm and self._once(f"pt_{idx}"):
                    pet.sfx.play("bounce")
                    pet.trigger_squash(1.16, 0.84)
                    pet.spawn("star", 4, origin="feet")

        if self.t >= self.dur:
            finished = self.active
            self.stop()
            if finished == "sleep":
                pet.sleeping = True
                pet.state = "sleep"

    def compute_transform(self):
        """返回当前帧的角色局部编舞偏移与形变：(dx, dy, angle_deg, sx, sy)。"""
        k = self.active
        t = self.t
        if not k:
            return 0.0, 0.0, 0.0, 1.0, 1.0

        dx = dy = ang = 0.0
        sx = sy = 1.0

        if k == "happy":
            # 三段欢呼大跳（左跃、右跃、居中超高跃）
            if t < 0.15:
                p = t / 0.15
                sx, sy = 1.0 + 0.12 * p, 1.0 - 0.12 * p
            elif t < 0.80:
                u = (t - 0.15) / 0.65
                arc = math.sin(u * math.pi)
                dy = -34.0 * arc
                dx = -16.0 * arc
                ang = -11.0 * arc
                sx, sy = 1.0 - 0.06 * arc, 1.0 + 0.08 * arc
            elif t < 1.48:
                u = (t - 0.80) / 0.68
                arc = math.sin(u * math.pi)
                dy = -36.0 * arc
                dx = 16.0 * arc
                ang = 11.0 * arc
                sx, sy = 1.0 - 0.06 * arc, 1.0 + 0.08 * arc
            elif t < 2.25:
                u = (t - 1.48) / 0.77
                arc = math.sin(u * math.pi)
                dy = -44.0 * arc
                ang = 8.0 * math.sin(u * math.tau)
                sx, sy = 1.0 - 0.09 * arc, 1.0 + 0.12 * arc
            else:
                u = (t - 2.25) / 0.20
                sq = math.sin(u * math.pi)
                sx, sy = 1.0 + 0.16 * sq, 1.0 - 0.14 * sq

        elif k == "shy":
            # 扭捏左右摇摆 + 害羞微缩肩
            env = math.sin(min(1.0, t / self.dur) * math.pi)
            wiggle = math.sin(t * 7.2)
            ang = 7.5 * wiggle * env
            dx = 6.0 * wiggle * env
            dy = 4.0 * abs(wiggle) * env
            sx = 1.0 + 0.04 * abs(wiggle) * env
            sy = 1.0 - 0.05 * env

        elif k == "work":
            if t < self.dur - 0.55:
                env = min(1.0, t / 0.35)
                # 专注浮空 + 指尖高频敲键盘微颤
                dy = (-16.0 + 4.5 * math.sin(t * 4.0)) * env + 1.4 * math.sin(t * 28.0)
                ang = 2.0 * math.sin(t * 5.0)
                sx = 1.0 + 0.015 * math.sin(t * 28.0)
            else:
                u = (t - (self.dur - 0.55)) / 0.55
                arc = math.sin(u * math.pi)
                dy = -26.0 * arc
                sx, sy = 1.0 - 0.05 * arc, 1.0 + 0.07 * arc

        elif k == "eat":
            # 咬一口 -> 鼓腮 Q 弹咀嚼 -> 开心摇脑袋
            if t < 2.45:
                chew = abs(math.sin(t * 11.5))
                sway = math.sin(t * 5.2)
                sx = 1.0 + 0.075 * chew
                sy = 1.0 - 0.055 * chew
                ang = 6.5 * sway
                dy = -5.0 * chew
            else:
                # 吃饱满足小仰头打嗝
                u = (t - 2.45) / 0.55
                arc = math.sin(u * math.pi)
                dy = -10.0 * arc
                sx, sy = 1.0 + 0.08 * arc, 1.0 + 0.05 * arc

        elif k == "grab":
            # 0..0.28s 猛地拎起 -> 0.28..2.05s 悬空慌张大摆荡乱蹬 -> 2.05..2.22s 自由落体落地
            if t < 0.25:
                u = t / 0.25
                dy = -44.0 * math.sin(u * math.pi * 0.5)
                sx, sy = 1.0 - 0.10 * u, 1.0 + 0.12 * u
            elif t < 2.05:
                u = t - 0.25
                dy = -44.0 + 5.0 * math.sin(u * 14.0)
                ang = 17.5 * math.sin(u * 9.5) * math.exp(-u * 0.15)
                dx = 10.0 * math.sin(u * 9.5)
                sx = 0.92 + 0.04 * math.sin(u * 18.0)
                sy = 1.08 - 0.04 * math.sin(u * 18.0)
            elif t < 2.22:
                u = (t - 2.05) / 0.17
                dy = -44.0 * (1.0 - u * u)
                ang = 4.0 * (1.0 - u)
            else:
                u = (t - 2.22) / 0.33
                sq = math.sin(u * math.pi) * (1.0 - u * 0.5)
                sx, sy = 1.0 + 0.18 * sq, 1.0 - 0.16 * sq

        elif k == "sleep":
            # 缓缓飘上云朵轻轻左右摇篮摇晃
            env = min(1.0, t / 0.7)
            dy = (-14.0 + 6.0 * math.sin(t * 2.2)) * env
            ang = 4.5 * math.sin(t * 1.8) * env
            sx = 1.0 + 0.025 * math.sin(t * 2.2)
            sy = 1.0 - 0.02 * math.sin(t * 2.2)

        elif k == "hop":
            # 超级弹簧三段跳（低 -> 中 -> 超高！）
            if t < 0.12:
                k0 = t / 0.12
                sx, sy = 1.0 + 0.14 * k0, 1.0 - 0.14 * k0
            elif t < 0.56:
                u = (t - 0.12) / 0.44
                arc = math.sin(u * math.pi)
                dy = -26.0 * arc
                sx, sy = 1.0 - 0.07 * arc, 1.0 + 0.09 * arc
            elif t < 0.64:
                sx, sy = 1.16, 0.84
            elif t < 1.14:
                u = (t - 0.64) / 0.50
                arc = math.sin(u * math.pi)
                dy = -46.0 * arc
                ang = -6.0 * math.sin(u * math.pi)
                sx, sy = 1.0 - 0.09 * arc, 1.0 + 0.11 * arc
            elif t < 1.25:
                k2 = (t - 1.14) / 0.11
                sx, sy = 1.0 + 0.20 * math.sin(k2 * math.pi * 0.5), 1.0 - 0.20 * math.sin(k2 * math.pi * 0.5)
            elif t < 1.86:
                u = (t - 1.25) / 0.61
                arc = math.sin(u * math.pi)
                dy = -54.0 * arc
                ang = 10.0 * math.sin(u * math.tau)
                sx, sy = 1.0 - 0.11 * arc, 1.0 + 0.14 * arc
            else:
                u = (t - 1.86) / 0.19
                sq = math.sin(u * math.pi)
                sx, sy = 1.0 + 0.22 * sq, 1.0 - 0.20 * sq

        elif k == "dance":
            # 120BPM 欢快踩拍偶像舞：每拍下压弹起 + 左右大幅俏皮摇摆
            env = math.sin(min(1.0, t / self.dur) * math.pi)
            beat_p = (t / 0.42) % 1.0
            bounce = abs(math.sin(beat_p * math.pi))
            sway = math.sin(t * math.pi / 0.42)
            dy = -16.0 * bounce * max(0.3, env)
            dx = 12.0 * sway * max(0.3, env)
            ang = 11.5 * sway * max(0.3, env)
            sx = 1.0 + 0.07 * (1.0 - bounce) - 0.04 * bounce
            sy = 1.0 - 0.07 * (1.0 - bounce) + 0.06 * bounce

        elif k == "bubble_blow":
            if t < 0.50:
                # 深吸一口气鼓胀起来
                u = t / 0.50
                sx = 1.0 + 0.10 * math.sin(u * math.pi * 0.5)
                sy = 1.0 + 0.07 * math.sin(u * math.pi * 0.5)
                ang = -4.0 * u
            elif t < 2.15:
                # 撅嘴用力吹气微前倾
                u = (t - 0.50) / 1.65
                ang = 6.5 * math.sin(min(1.0, u * 2.5) * math.pi * 0.5)
                sx = 1.05 - 0.06 * u + 0.02 * math.sin(t * 14.0)
                sy = 0.97 + 0.05 * u
            else:
                # 泡泡炸裂开心小跳
                u = (t - 2.15) / 0.85
                arc = math.sin(min(1.0, u * 1.4) * math.pi)
                dy = -24.0 * arc
                ang = 5.0 * math.sin(u * math.tau)

        elif k == "surf":
            # 踩在海浪波峰上帅气倾斜起伏冲刺
            u = min(1.0, t / self.dur)
            env = math.sin(u * math.pi)
            wave = math.sin(t * 8.5)
            dy = (-18.0 + 7.0 * wave) * env
            ang = (13.0 * (1 if math.cos(u * math.tau) >= 0 else -1) + 4.5 * wave) * env
            sx = 1.0 + 0.03 * wave
            sy = 1.0 - 0.03 * wave

        elif k == "heart_beam":
            if t < 0.40:
                # 向后蓄能小仰
                u = t / 0.40
                ang = -10.0 * u
                sx, sy = 1.0 + 0.10 * u, 1.0 - 0.10 * u
            elif t < 0.72:
                # 发射瞬间前冲弹射！
                u = (t - 0.40) / 0.32
                k1 = math.sin(u * math.pi)
                ang = 12.0 * k1
                dy = -22.0 * k1
                sx, sy = 1.0 - 0.09 * k1, 1.0 + 0.12 * k1
            else:
                u = (t - 0.72) / (self.dur - 0.72)
                ang = 5.0 * math.sin(u * math.tau * 2.0) * (1.0 - u)
                dy = -8.0 * abs(math.sin(u * math.pi * 2.0)) * (1.0 - u)

        elif k == "pout":
            # 气呼呼鼓胀 + 三次重重跺脚 + 傲娇扭头
            if t < 1.85:
                sx, sy = 1.07, 0.96
                stomp = 0.0
                for tm in (0.25, 0.78, 1.32):
                    if 0.0 <= t - tm < 0.32:
                        stomp = math.sin(((t - tm) / 0.32) * math.pi)
                dy = -16.0 * stomp
                ang = 9.0 * math.sin(t * 16.0) * (0.4 + 0.6 * stomp)
                dx = 4.0 * math.sin(t * 28.0) * stomp
            else:
                # 傲娇微微侧身背过头
                u = (t - 1.85) / 0.80
                env = math.sin(u * math.pi)
                ang = -9.0 * env
                sx = 1.0 - 0.12 * env

        return dx, dy, ang, sx, sy


    def compute_3d_pose(self, state, global_t, twirl_active=False, twirl_t=0.0,
                        look_x=0.0, look_y=0.0, swing_angle=0.0,
                        squash_x=1.0, squash_y=1.0, hop_y=0.0,
                        facing=1, user_yaw=0.0, tail_boost=0.0):
        """输出 18 根真 3D 骨骼字典 + (expr, prop)，零 2D 抠图、360° 真立体四肢联动！
        3D 角度约定（右手系）：
          - 左臂 (-X)：la_rz < 0 向外上方举起，la_rx < 0 向前抬起；lfa_rx < 0 肘部向前弯曲
          - 右臂 (+X)：ra_rz > 0 向外上方举起，ra_rx < 0 向前抬起；rfa_rx < 0 肘部向前弯曲
          - 左右腿：ll_rx/rl_rx < 0 向前抬腿，lk_rx/rk_rx > 0 膝盖向后自然弯曲！
        """
        breath = math.sin(global_t * (1.8 if state == "sleep" else 3.2))
        p = {
            "root_x": 0.0,
            "root_y": 0.03 * breath - hop_y * 0.0042,
            "root_yaw": float(user_yaw),
            "root_pitch": 0.0,
            "root_roll": -swing_angle * 0.75,
            "sx": squash_x * (1.0 - 0.012 * breath),
            "sy": squash_y * (1.0 + 0.015 * breath),
            "torso_rx": 0.0, "torso_ry": 0.0, "torso_rz": 0.0,
            "head_rx": -look_y * 10.0,
            "head_ry": look_x * 22.0,
            "head_rz": -look_x * 6.0 + 2.2 * math.sin(global_t * 1.7),
            "head_dy": 0.008 * breath,
            "fin_ang": 5.5 * math.sin(global_t * 3.4 - 0.4),
            "la_rx": 0.0, "la_ry": 0.0, "la_rz": -4.0 * breath,
            "lfa_rx": -10.0, "lfa_rz": 0.0,
            "ra_rx": 0.0, "ra_ry": 0.0, "ra_rz": 4.0 * breath,
            "rfa_rx": -10.0, "rfa_rz": 0.0,
            "ll_rx": 0.0, "ll_rz": -3.0, "lk_rx": 0.0,
            "rl_rx": 0.0, "rl_rz": 3.0, "rk_rx": 0.0,
            "tail_speed": 4.4 + tail_boost * 8.0,
            "tail_amp": 12.0 + tail_boost * 11.0,
        }
        expr = "normal"
        prop = None

        # ---- 1. 真 3D 360° 原地优雅转圈（正面 → 真实侧面 → 真实背面大蝴蝶结+大尾巴 → 正面！） ----
        if twirl_active:
            tt = twirl_t
            expr = "happy"
            if tt < 0.14:
                k0 = tt / 0.14
                p["sx"] *= 1.0 + 0.10 * k0
                p["sy"] *= 1.0 - 0.10 * k0
                p["ll_rx"] = -14.0 * k0
                p["lk_rx"] = 28.0 * k0
                p["rl_rx"] = -14.0 * k0
                p["rk_rx"] = 28.0 * k0
            elif tt <= 1.06:
                u = (tt - 0.14) / 0.92
                ease = u * u * (3.0 - 2.0 * u)
                env = math.sin(u * math.pi)
                p["root_yaw"] = user_yaw + ease * 360.0
                p["root_y"] = 0.18 * env
                p["root_roll"] = 6.0 * math.sin(ease * math.tau)
                # 芭蕾舒展双臂 + 优雅点脚屈膝
                p["la_rz"] = -72.0 * env
                p["ra_rz"] = 72.0 * env
                p["lfa_rx"] = -20.0 * env
                p["rfa_rx"] = -20.0 * env
                p["rl_rx"] = -26.0 * env
                p["rk_rx"] = 58.0 * env
                p["tail_speed"] = 9.0
                p["tail_amp"] = 18.0
            else:
                p["la_rz"] = -105.0
                p["ra_rz"] = 105.0
            return p, expr, prop

        # ---- 2. 12 大专属 3D 动作编舞 ----
        if self.active:
            k = self.active
            t = self.t
            u = min(1.0, t / max(0.01, self.dur))
            env = math.sin(u * math.pi)
            p["root_roll"] = 0.0

            if k == "happy":
                expr = "happy"
                dx, dy, ang, sx, sy = self.compute_transform()
                p["root_x"] = dx * 0.005
                p["root_y"] = -dy * 0.0052
                p["root_roll"] = -ang * 0.85
                p["root_yaw"] = user_yaw + 18.0 * math.sin(t * 4.5) * env
                p["sx"] *= sx
                p["sy"] *= sy
                wave = math.sin(t * 14.0)
                p["la_rz"] = -112.0 - 16.0 * wave
                p["ra_rz"] = 112.0 + 16.0 * wave
                p["lfa_rx"] = -22.0
                p["rfa_rx"] = -22.0
                kick = abs(math.sin(t * 6.5))
                p["ll_rx"] = -22.0 * kick
                p["lk_rx"] = 44.0 * kick
                p["rl_rx"] = 14.0 * kick
                p["rk_rx"] = 36.0 * kick
                p["head_rz"] = 10.0 * math.sin(t * 7.5)
                p["tail_speed"] = 10.0
                p["tail_amp"] = 20.0
                return p, expr, prop

            if k == "shy":
                expr = "shy"
                wig = math.sin(t * 6.8)
                p["root_yaw"] = user_yaw + 16.0 * wig * env
                p["root_roll"] = -6.0 * wig * env
                p["torso_ry"] = 10.0 * wig * env
                p["head_rz"] = 11.0 * env + 4.0 * wig
                p["head_rx"] = 10.0 * env
                # 害羞双手抬至脸颊两侧托腮/捂脸！
                p["la_rx"] = -62.0 * env
                p["ra_rx"] = -62.0 * env
                p["la_rz"] = 22.0 * env
                p["ra_rz"] = -22.0 * env
                p["lfa_rx"] = -78.0 * env
                p["rfa_rx"] = -78.0 * env
                p["ll_rz"] = 10.0 * env
                p["rl_rz"] = -10.0 * env
                return p, expr, prop

            if k == "work":
                if t < self.dur - 0.55:
                    expr = "work"
                    prop = "laptop"
                    p["root_y"] = 0.12 + 0.03 * math.sin(t * 4.0)
                    p["root_yaw"] = user_yaw + 14.0 * math.sin(t * 1.4)
                    # 双手自然抱在 3D 笔记本键盘上哒哒哒打字！
                    tap = math.sin(t * 26.0)
                    p["la_rx"] = -52.0 + 7.0 * tap
                    p["ra_rx"] = -52.0 - 7.0 * tap
                    p["la_rz"] = 22.0
                    p["ra_rz"] = -22.0
                    p["lfa_rx"] = -38.0 - 10.0 * tap
                    p["rfa_rx"] = -38.0 + 10.0 * tap
                    p["head_rx"] = 12.0 + 3.0 * abs(math.sin(t * 13.0))
                    # 浮空悠闲屈膝晃腿
                    p["ll_rx"] = -26.0 + 8.0 * math.sin(t * 4.5)
                    p["lk_rx"] = 58.0
                    p["rl_rx"] = -26.0 - 8.0 * math.sin(t * 4.5)
                    p["rk_rx"] = 58.0
                else:
                    expr = "happy"
                    p["root_y"] = 0.14 * math.sin(((t - (self.dur - 0.55)) / 0.55) * math.pi)
                    p["la_rz"] = -118.0
                    p["ra_rz"] = 118.0
                return p, expr, prop

            if k == "eat":
                if t < 2.45:
                    expr = "shy" if int(t * 3.0) % 2 == 0 else "happy"
                    prop = "orange"
                    chew = abs(math.sin(t * 11.5))
                    p["sx"] *= 1.0 + 0.05 * chew
                    p["sy"] *= 1.0 - 0.04 * chew
                    p["head_rz"] = 9.0 * math.sin(t * 5.2)
                    # 双手捧起 3D 大橘子送到嘴边啃！
                    p["la_rx"] = -66.0 - 8.0 * chew
                    p["ra_rx"] = -66.0 - 8.0 * chew
                    p["la_rz"] = 26.0
                    p["ra_rz"] = -26.0
                    p["lfa_rx"] = -52.0
                    p["rfa_rx"] = -52.0
                    p["ll_rx"] = 12.0 * math.sin(t * 7.5)
                    p["rl_rx"] = -12.0 * math.sin(t * 7.5)
                else:
                    expr = "happy"
                    p["la_rz"] = -80.0
                    p["ra_rz"] = 80.0
                return p, expr, prop

            if k == "grab":
                if t < 2.08:
                    expr = "grab"
                    u_g = min(1.0, t / 0.25)
                    p["root_y"] = 0.26 * u_g + 0.025 * math.sin(t * 14.0)
                    p["root_roll"] = -16.0 * math.sin(t * 9.0)
                    p["root_yaw"] = user_yaw + 22.0 * math.sin(t * 6.0)
                    flail = math.sin(t * 20.0)
                    kick = math.sin(t * 24.0)
                    p["la_rz"] = -110.0 + 24.0 * flail
                    p["ra_rz"] = 110.0 + 24.0 * flail
                    p["la_rx"] = -25.0 * flail
                    p["ra_rx"] = 25.0 * flail
                    # 双腿半空拼命交替屈膝乱蹬！
                    p["ll_rx"] = -38.0 * kick
                    p["lk_rx"] = 50.0 + 28.0 * max(0.0, kick)
                    p["rl_rx"] = 38.0 * kick
                    p["rk_rx"] = 50.0 + 28.0 * max(0.0, -kick)
                    p["head_rz"] = 12.0 * math.sin(t * 14.0)
                    p["tail_speed"] = 14.0
                    p["tail_amp"] = 24.0
                else:
                    expr = "shy"
                    p["sx"] *= 1.12
                    p["sy"] *= 0.88
                return p, expr, prop

            if k == "sleep":
                expr = "sleep"
                prop = "cloud"
                e_s = min(1.0, t / 0.6)
                p["root_y"] = (0.10 + 0.03 * math.sin(t * 2.2)) * e_s
                p["root_roll"] = 5.0 * math.sin(t * 1.8) * e_s
                p["head_rz"] = 16.0 * e_s
                p["head_rx"] = 10.0 * e_s
                # 盘腿/屈膝舒舒服服坐在云朵上打盹
                p["ll_rx"] = -45.0 * e_s
                p["lk_rx"] = 78.0 * e_s
                p["rl_rx"] = -45.0 * e_s
                p["rk_rx"] = 78.0 * e_s
                p["la_rx"] = -25.0 * e_s
                p["ra_rx"] = -25.0 * e_s
                p["tail_speed"] = 2.0
                p["tail_amp"] = 7.0
                return p, expr, prop

            if k == "hop":
                expr = "happy"
                _, dy, ang, sx, sy = self.compute_transform()
                p["root_y"] = -dy * 0.0055
                p["root_roll"] = -ang * 0.8
                p["sx"] *= sx
                p["sy"] *= sy
                air = min(1.0, max(0.0, -dy / 45.0))
                p["la_rz"] = -125.0 * air
                p["ra_rz"] = 125.0 * air
                p["ll_rx"] = -32.0 * air
                p["lk_rx"] = 64.0 * air
                p["rl_rx"] = -22.0 * air
                p["rk_rx"] = 52.0 * air
                return p, expr, prop

            if k == "dance":
                expr = "happy"
                phase = t * math.pi / 0.42
                alt = math.sin(phase)
                pump = abs(math.sin(phase))
                p["root_y"] = 0.085 * pump * max(0.3, env)
                p["root_yaw"] = user_yaw + 26.0 * alt * max(0.3, env)
                p["root_roll"] = -9.0 * alt * max(0.3, env)
                p["torso_ry"] = 14.0 * alt
                p["head_rz"] = 14.0 * alt
                p["head_ry"] = -14.0 * alt
                # 120BPM 左右交替高举打 Call + 交替抬膝踏步！
                p["la_rz"] = (-118.0 if alt >= 0 else -18.0) - 16.0 * math.sin(phase * 2.0)
                p["ra_rz"] = (118.0 if alt < 0 else 18.0) + 16.0 * math.sin(phase * 2.0)
                p["lfa_rx"] = -35.0 if alt >= 0 else -50.0
                p["rfa_rx"] = -35.0 if alt < 0 else -50.0
                p["ll_rx"] = -38.0 * max(0.0, alt)
                p["lk_rx"] = 68.0 * max(0.0, alt)
                p["rl_rx"] = -38.0 * max(0.0, -alt)
                p["rk_rx"] = 68.0 * max(0.0, -alt)
                p["tail_speed"] = 9.5
                p["tail_amp"] = 20.0
                return p, expr, prop

            if k == "bubble_blow":
                if t < 0.50:
                    expr = "normal"
                    k0 = t / 0.50
                    p["sx"] *= 1.0 + 0.08 * k0
                    p["sy"] *= 1.0 + 0.05 * k0
                    p["la_rx"] = -35.0 * k0
                    p["ra_rx"] = -35.0 * k0
                elif t < 2.15:
                    expr = "grab"
                    p["root_pitch"] = 8.0
                    p["la_rx"] = -48.0
                    p["ra_rx"] = -48.0
                    p["lfa_rx"] = -35.0
                    p["rfa_rx"] = -35.0
                else:
                    expr = "happy"
                    p["root_y"] = 0.12 * math.sin(min(1.0, (t - 2.15) / 0.6) * math.pi)
                    p["la_rz"] = -115.0
                    p["ra_rz"] = 115.0
                return p, expr, prop

            if k == "surf":
                expr = "happy"
                wave = math.sin(t * 8.5)
                dir_s = 1.0 if math.cos(u * math.tau) >= 0 else -1.0
                p["root_yaw"] = user_yaw + dir_s * 42.0 * env
                p["root_y"] = (0.10 + 0.035 * wave) * env
                p["root_roll"] = -12.0 * dir_s * env
                p["la_rz"] = -78.0 + 14.0 * wave
                p["ra_rz"] = 78.0 + 14.0 * wave
                p["ll_rx"] = -20.0
                p["lk_rx"] = 34.0
                p["rl_rx"] = 16.0
                p["rk_rx"] = 28.0
                p["tail_speed"] = 10.0
                p["tail_amp"] = 18.0
                return p, expr, prop

            if k == "heart_beam":
                if t < 0.40:
                    expr = "shy"
                    k0 = t / 0.40
                    p["root_pitch"] = -10.0 * k0
                    p["la_rx"] = -55.0 * k0
                    p["ra_rx"] = -55.0 * k0
                    p["la_rz"] = 24.0 * k0
                    p["ra_rz"] = -24.0 * k0
                    p["lfa_rx"] = -70.0 * k0
                    p["rfa_rx"] = -70.0 * k0
                else:
                    expr = "happy"
                    k1 = min(1.0, (t - 0.40) / 0.25)
                    p["root_pitch"] = 10.0 * k1 * (1.0 - (u - 0.15) * 0.7)
                    p["root_y"] = 0.10 * math.sin(min(1.0, (t - 0.40) / 0.5) * math.pi)
                    p["la_rx"] = -75.0 * k1
                    p["ra_rx"] = -75.0 * k1
                    p["la_rz"] = -38.0 * k1
                    p["ra_rz"] = 38.0 * k1
                    p["rl_rx"] = 28.0 * k1
                    p["rk_rx"] = 58.0 * k1
                return p, expr, prop

            if k == "pout":
                expr = "pout"
                if t < 1.85:
                    # 叉腰气鼓鼓 + 高抬膝重重跺脚三次！
                    p["la_rz"] = 16.0
                    p["ra_rz"] = -16.0
                    p["lfa_rx"] = -65.0
                    p["rfa_rx"] = -65.0
                    p["head_rz"] = 7.0 * math.sin(t * 14.0)
                    for idx, tm in enumerate((0.25, 0.78, 1.32)):
                        if 0.0 <= t - tm < 0.34:
                            lift = math.sin(((t - tm) / 0.34) * math.pi)
                            if idx % 2 == 0:
                                p["ll_rx"] = -52.0 * lift
                                p["lk_rx"] = 78.0 * lift
                            else:
                                p["rl_rx"] = -52.0 * lift
                                p["rk_rx"] = 78.0 * lift
                else:
                    # 傲娇真 3D 转身背过脸去！
                    e2 = math.sin(((t - 1.85) / 0.80) * math.pi)
                    p["root_yaw"] = user_yaw - 62.0 * e2
                    p["head_ry"] = -24.0 * e2
                    p["la_rx"] = -32.0 * e2
                    p["ra_rx"] = -32.0 * e2
                    p["lfa_rx"] = -65.0 * e2
                    p["rfa_rx"] = -65.0 * e2
                return p, expr, prop

        # ---- 3. 日常交互与自主状态真 3D 动作 ----
        if state == "walk":
            stride = math.sin(global_t * 9.5)
            p["root_yaw"] = user_yaw + (42.0 if facing >= 0 else -42.0)
            p["root_y"] = abs(stride) * 0.045
            p["ll_rx"] = -34.0 * stride
            p["lk_rx"] = 45.0 * max(0.0, stride) + 12.0 * max(0.0, -stride)
            p["rl_rx"] = 34.0 * stride
            p["rk_rx"] = 45.0 * max(0.0, -stride) + 12.0 * max(0.0, stride)
            p["la_rx"] = 30.0 * stride
            p["ra_rx"] = -30.0 * stride
            p["lfa_rx"] = -22.0
            p["rfa_rx"] = -22.0
            p["head_ry"] = -16.0 if facing >= 0 else 16.0
        elif state in ("drag", "throw"):
            expr = "grab"
            flail = math.sin(global_t * 18.0)
            kick = math.sin(global_t * 22.0)
            p["root_yaw"] = user_yaw + 18.0 * math.sin(global_t * 6.0)
            p["la_rz"] = -105.0 + 22.0 * flail
            p["ra_rz"] = 105.0 + 22.0 * flail
            p["ll_rx"] = -35.0 * kick
            p["lk_rx"] = 46.0 + 26.0 * max(0.0, kick)
            p["rl_rx"] = 35.0 * kick
            p["rk_rx"] = 46.0 + 26.0 * max(0.0, -kick)
            p["tail_speed"] = 13.0
            p["tail_amp"] = 22.0
        elif state == "tail_shock":
            expr = "grab"
            p["la_rz"] = -118.0
            p["ra_rz"] = 118.0
            p["ll_rx"] = -24.0
            p["lk_rx"] = 46.0
            p["rl_rx"] = -24.0
            p["rk_rx"] = 46.0
            p["tail_speed"] = 16.0
            p["tail_amp"] = 26.0
        elif state in ("pat", "pat_hold", "cheek"):
            expr = "shy"
            sw = math.sin(global_t * 5.5)
            p["head_rz"] = 10.0 + 4.0 * sw
            p["head_rx"] = 8.0
            p["la_rx"] = -45.0
            p["ra_rx"] = -45.0
            p["la_rz"] = 16.0
            p["ra_rz"] = -16.0
            p["lfa_rx"] = -58.0
            p["rfa_rx"] = -58.0
        elif state in ("celebrate", "joy", "welcome", "tickle"):
            expr = "happy"
            w = math.sin(global_t * 12.0)
            p["root_y"] = abs(w) * 0.08
            p["la_rz"] = -110.0 - 15.0 * w
            p["ra_rz"] = 110.0 + 15.0 * w
            p["ll_rx"] = -18.0 * abs(w)
            p["lk_rx"] = 36.0 * abs(w)
        elif state in ("eat", "feed_hover"):
            expr = "happy"
            prop = "orange"
            chew = abs(math.sin(global_t * 11.0))
            p["la_rx"] = -65.0 - 6.0 * chew
            p["ra_rx"] = -65.0 - 6.0 * chew
            p["la_rz"] = 25.0
            p["ra_rz"] = -25.0
            p["lfa_rx"] = -50.0
            p["rfa_rx"] = -50.0
        elif state == "sleep":
            expr = "sleep"
            prop = "cloud"
            p["root_y"] = 0.08 + 0.025 * math.sin(global_t * 2.0)
            p["head_rz"] = 15.0
            p["head_rx"] = 10.0
            p["ll_rx"] = -42.0
            p["lk_rx"] = 74.0
            p["rl_rx"] = -42.0
            p["rk_rx"] = 74.0
            p["tail_speed"] = 2.0
            p["tail_amp"] = 7.0
        elif state in ("work", "think"):
            expr = "work"
            prop = "laptop"
            tap = math.sin(global_t * 24.0) if state == "work" else math.sin(global_t * 3.0)
            p["la_rx"] = -52.0 + 6.0 * tap
            p["ra_rx"] = -52.0 - 6.0 * tap
            p["la_rz"] = 22.0
            p["ra_rz"] = -22.0
            p["lfa_rx"] = -36.0 - 8.0 * tap
            p["rfa_rx"] = -36.0 + 8.0 * tap
            p["head_rx"] = 10.0

        return p, expr, prop

    def draw_back(self, p):
        """在角色后方绘制专属舞台光效、云朵、聚光灯、海浪或情绪光晕。"""
        k = self.active
        if not k:
            return
        pet = self.pet
        t = self.t
        u = min(1.0, t / max(0.01, self.dur))
        env = math.sin(u * math.pi)
        cx = pet.pad_x + pet.pet_w * 0.5
        cy = pet.pad_top + pet.pet_h * 0.52
        foot_y = pet.pad_top + pet.pet_h * 0.96
        w, h = pet.pet_w, pet.pet_h

        p.save()
        if k == "happy":
            # 脚底金色庆祝扩散光环 + 背后暖阳放射柔光
            rg = QRadialGradient(cx, cy, w * 0.75)
            rg.setColorAt(0.0, QColor(255, 224, 120, int(115 * env)))
            rg.setColorAt(0.6, QColor(255, 175, 200, int(52 * env)))
            rg.setColorAt(1.0, QColor(255, 200, 120, 0))
            p.setPen(Qt.NoPen)
            p.setBrush(rg)
            p.drawEllipse(QPointF(cx, cy), w * 0.72, h * 0.48)
            pulse = (t * 1.6) % 1.0
            p.setPen(QPen(QColor(255, 205, 85, int(200 * (1.0 - pulse) * env)), 2.5))
            p.setBrush(Qt.NoBrush)
            p.drawEllipse(QPointF(cx, foot_y), w * (0.28 + 0.42 * pulse), w * (0.07 + 0.11 * pulse))

        elif k == "shy":
            # 粉红恋爱少女心柔光晕
            rg = QRadialGradient(cx, cy * 0.85, w * 0.68)
            rg.setColorAt(0.0, QColor(255, 152, 188, int(120 * env)))
            rg.setColorAt(0.65, QColor(255, 185, 210, int(48 * env)))
            rg.setColorAt(1.0, QColor(255, 185, 210, 0))
            p.setPen(Qt.NoPen)
            p.setBrush(rg)
            p.drawEllipse(QPointF(cx, cy * 0.88), w * 0.65, h * 0.42)

        elif k == "work":
            # 双层交叉旋转 3D 科技全息蓝光环
            rg = QRadialGradient(cx, cy, w * 0.72)
            rg.setColorAt(0.0, QColor(80, 195, 255, int(120 * env)))
            rg.setColorAt(0.6, QColor(115, 215, 255, int(48 * env)))
            rg.setColorAt(1.0, QColor(115, 215, 255, 0))
            p.setPen(Qt.NoPen)
            p.setBrush(rg)
            p.drawEllipse(QPointF(cx, cy), w * 0.72, h * 0.48)
            for rot_spd, rx_m, ry_m, col in (
                (55.0, 0.62, 0.34, QColor(95, 205, 255, int(185 * env))),
                (-42.0, 0.56, 0.42, QColor(150, 228, 255, int(145 * env))),
            ):
                p.save()
                p.translate(cx, cy)
                p.rotate(t * rot_spd)
                p.setPen(QPen(col, 2.2, Qt.DashLine))
                p.setBrush(Qt.NoBrush)
                p.drawEllipse(QPointF(0, 0), w * rx_m, h * ry_m)
                p.restore()

        elif k == "eat":
            # 美味幸福暖橙光晕 + 旋转小花光芒
            rg = QRadialGradient(cx, cy, w * 0.68)
            rg.setColorAt(0.0, QColor(255, 206, 108, int(115 * env)))
            rg.setColorAt(1.0, QColor(255, 206, 108, 0))
            p.setPen(Qt.NoPen)
            p.setBrush(rg)
            p.drawEllipse(QPointF(cx, cy), w * 0.66, h * 0.44)

        elif k == "sleep":
            # 身下软绵绵无缝胖云朵（合并轮廓，无内部杂线！）
            cloud_y = foot_y - 4.0 + 5.0 * math.sin(t * 2.2)
            a_c = int(238 * min(1.0, t / 0.5))
            cloud = QPainterPath()
            for ox, oy, rx, ry in (
                (-0.28, 0.01, 0.21, 0.13),
                (-0.10, -0.05, 0.25, 0.17),
                (0.13, -0.04, 0.24, 0.16),
                (0.30, 0.02, 0.19, 0.12),
            ):
                sub = QPainterPath()
                sub.addEllipse(QPointF(cx + ox * w, cloud_y + oy * w), rx * w, ry * w)
                cloud = cloud.united(sub)
            cg = QLinearGradient(0, cloud_y - 0.20 * w, 0, cloud_y + 0.15 * w)
            cg.setColorAt(0.0, QColor(255, 255, 255, a_c))
            cg.setColorAt(1.0, QColor(225, 243, 255, a_c))
            p.setPen(QPen(QColor(160, 208, 246, a_c), 2.0))
            p.setBrush(cg)
            p.drawPath(cloud)

        elif k == "dance":
            # 舞台梦幻双色聚光灯束 + 脚底节奏闪烁彩环
            for sign, col in ((-1, QColor(115, 212, 255, int(68 * env))),
                              (1, QColor(255, 150, 202, int(68 * env)))):
                sway = math.sin(t * 4.2 + sign) * w * 0.18
                beam = QPolygonF([
                    QPointF(cx + sign * w * 0.42, pet.pad_top * 0.2),
                    QPointF(cx + sign * w * 0.54, pet.pad_top * 0.2),
                    QPointF(cx + sway + w * 0.34, foot_y + 8),
                    QPointF(cx + sway - w * 0.34, foot_y + 8),
                ])
                p.setPen(Qt.NoPen)
                p.setBrush(col)
                p.drawPolygon(beam)
            beat_p = (t / 0.42) % 1.0
            p.setPen(QPen(QColor(255, 145, 198, int(215 * (1.0 - beat_p) * env)), 2.8))
            p.setBrush(Qt.NoBrush)
            p.drawEllipse(QPointF(cx, foot_y), w * (0.34 + 0.30 * beat_p), w * (0.09 + 0.08 * beat_p))

        elif k == "hop":
            # 起跳脚底空气弹性环
            p.setPen(QPen(QColor(125, 205, 255, int(165 * env)), 2.2))
            p.setBrush(QColor(165, 226, 255, int(45 * env)))
            p.drawEllipse(QPointF(cx, foot_y), w * 0.42, w * 0.10)

        elif k == "surf":
            # 脚下立体翻卷的双层晶莹蓝白大海浪
            wy = foot_y - 2.0
            for layer_dy, c_top, c_bot, amp in (
                (-10.0, QColor(180, 238, 255, int(215 * env)), QColor(62, 168, 242, int(210 * env)), 16.0),
                (2.0, QColor(242, 252, 255, int(245 * env)), QColor(98, 204, 255, int(230 * env)), 12.0),
            ):
                wave_path = QPainterPath()
                wave_path.moveTo(cx - w * 0.72, wy + 24)
                for i in range(15):
                    fx = -0.72 + 1.44 * (i / 14.0)
                    px = cx + fx * w
                    crest = 18.0 * math.exp(-((fx * 2.1) ** 2))
                    py = wy + layer_dy - amp * math.sin(i * 0.85 + t * 11.0) * env - crest
                    wave_path.lineTo(px, py)
                wave_path.lineTo(cx + w * 0.72, wy + 24)
                wave_path.closeSubpath()
                wg = QLinearGradient(0, wy - 28, 0, wy + 24)
                wg.setColorAt(0.0, c_top)
                wg.setColorAt(1.0, c_bot)
                p.setBrush(wg)
                p.setPen(QPen(QColor(255, 255, 255, int(235 * env)), 2.2))
                p.drawPath(wave_path)

        elif k == "heart_beam":
            # 背后粉红蓄能光环
            rg = QRadialGradient(cx, cy, w * 0.72)
            rg.setColorAt(0.0, QColor(255, 130, 178, int(135 * env)))
            rg.setColorAt(1.0, QColor(255, 130, 178, 0))
            p.setPen(Qt.NoPen)
            p.setBrush(rg)
            p.drawEllipse(QPointF(cx, cy), w * 0.70, h * 0.46)

        elif k == "pout":
            # 头顶无缝合并的动漫小生气乌云
            cy_c = pet.pad_top - h * 0.02
            a_u = int(218 * env)
            dark_cloud = QPainterPath()
            for ox, oy, rx, ry in ((-0.15, 0.01, 0.13, 0.08), (0.0, -0.04, 0.16, 0.10), (0.16, 0.01, 0.13, 0.08)):
                sub = QPainterPath()
                sub.addEllipse(QPointF(cx + ox * w, cy_c + oy * w), rx * w, ry * w)
                dark_cloud = dark_cloud.united(sub)
            p.setPen(QPen(QColor(95, 106, 138, a_u), 1.6))
            p.setBrush(QColor(132, 142, 174, a_u))
            p.drawPath(dark_cloud)

        p.restore()

    def draw_front(self, p):
        """在角色前方绘制专属生动道具、动漫符号与前景特效。"""
        k = self.active
        if not k:
            return
        pet = self.pet
        t = self.t
        u = min(1.0, t / max(0.01, self.dur))
        env = math.sin(u * math.pi)
        cx = pet.pad_x + pet.pet_w * 0.5
        head_y = pet.pad_top + pet.pet_h * 0.10
        foot_y = pet.pad_top + pet.pet_h * 0.96
        w, h = pet.pet_w, pet.pet_h

        p.save()
        if k == "shy":
            # 头顶两侧「噗咻噗咻」动漫害羞白蒸汽云团！
            for idx in range(4):
                prog = (t * 1.15 + idx * 0.25) % 1.0
                side = -1 if idx % 2 == 0 else 1
                sx_p = cx + side * w * (0.24 + 0.18 * prog)
                sy_p = head_y + h * 0.03 - prog * h * 0.14
                r_p = w * (0.045 + 0.045 * prog)
                a_p = int(225 * (1.0 - prog) * env)
                p.setPen(QPen(QColor(255, 175, 200, int(a_p * 0.7)), 1.3))
                p.setBrush(QColor(255, 250, 252, a_p))
                p.drawEllipse(QPointF(sx_p, sy_p), r_p, r_p * 0.78)
                p.drawEllipse(QPointF(sx_p + side * r_p * 0.5, sy_p - r_p * 0.2), r_p * 0.65, r_p * 0.55)

        elif k == "work":
            # 前景飘升发光代码字符 + 完成时弹出绿色 ✓ DONE 徽章
            if t < self.dur - 0.55:
                f = QFont("Consolas", max(9, int(w * 0.048)), QFont.Bold)
                p.setFont(f)
                tokens = ("{ }", "01", "AI", "</>", ">>", "★")
                for idx, tok in enumerate(tokens):
                    prog = (t * 0.75 + idx * 0.17) % 1.0
                    tx = cx + math.sin(idx * 2.1 + t * 2.0) * w * 0.48
                    ty = pet.pad_top + h * (0.76 - 0.58 * prog)
                    a_t = int(220 * math.sin(prog * math.pi) * env)
                    p.setPen(QColor(46, 156, 238, a_t))
                    p.drawText(QPointF(tx, ty), tok)
            else:
                # 完成瞬间弹出 ✓ DONE! 全息小徽章
                u2 = (t - (self.dur - 0.55)) / 0.55
                a_b = int(245 * math.sin(min(1.0, u2) * math.pi))
                bx, by = cx, head_y - 12.0 - 14.0 * u2
                p.setBrush(QColor(82, 214, 152, a_b))
                p.setPen(QPen(QColor(255, 255, 255, a_b), 2.0))
                p.drawRoundedRect(QRectF(bx - 42, by - 14, 84, 28), 12, 12)
                p.setPen(QColor(255, 255, 255, a_b))
                p.setFont(QFont("Microsoft YaHei", 10, QFont.Bold))
                p.drawText(QRectF(bx - 42, by - 14, 84, 28), Qt.AlignCenter, "✓ DONE!")

        elif k == "eat":
            # 嘴边飞溅晶莹橙汁水花 + 幸福漂浮音符 ♪
            for idx in range(5):
                prog = (t * 1.6 + idx * 0.20) % 1.0
                ang_j = -math.pi * (0.15 + 0.70 * (idx / 4.0))
                jx = cx + math.cos(ang_j) * w * (0.12 + 0.30 * prog)
                jy = pet.pad_top + h * 0.44 + math.sin(ang_j) * h * (0.06 + 0.14 * prog) + 22.0 * (prog ** 2)
                a_j = int(230 * (1.0 - prog) * env)
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(255, 168, 45, a_j))
                p.drawEllipse(QPointF(jx, jy), 4.2 * (1.0 - prog * 0.4), 4.2 * (1.0 - prog * 0.4))
            p.setFont(QFont("Microsoft YaHei", max(12, int(w * 0.065)), QFont.Bold))
            for idx, sym in enumerate(("♪", "♫")):
                prog = (t * 0.9 + idx * 0.5) % 1.0
                nx = cx + (-1 if idx == 0 else 1) * w * 0.36
                ny = head_y + h * 0.12 - prog * h * 0.16
                p.setPen(QColor(255, 148, 72, int(230 * math.sin(prog * math.pi) * env)))
                p.drawText(QPointF(nx, ny), sym)

        elif k == "grab":
            # 头顶提拉小光束 + 惊讶大感叹号 "!?"
            if t < 2.05:
                a_g = int(220 * min(1.0, t / 0.2))
                p.setPen(QPen(QColor(135, 206, 255, a_g), 2.2, Qt.DashLine))
                p.drawLine(QPointF(cx, pet.pad_top * 0.1), QPointF(cx, head_y - 26.0))
                p.setFont(QFont("Microsoft YaHei", max(14, int(w * 0.085)), QFont.Bold))
                p.setPen(QColor(255, 108, 128, a_g))
                p.drawText(QPointF(cx + w * 0.30, head_y + math.sin(t * 18.0) * 4.0), "!?")

        elif k == "sleep":
            # 头顶右上角半透明粉蓝梦境大泡泡（里面漂浮一颗迷你大橘子🍊！）
            prog = min(1.0, t / 0.9)
            bx = cx + w * 0.34
            by = head_y - h * 0.02 + math.sin(t * 2.4) * 5.0
            br = w * 0.16 * prog
            a_d = int(235 * prog)
            # 两颗小引导气泡
            p.setBrush(QColor(255, 255, 255, int(a_d * 0.85)))
            p.setPen(QPen(QColor(155, 208, 250, a_d), 1.5))
            p.drawEllipse(QPointF(bx - br * 1.15, by + br * 1.25), br * 0.20, br * 0.20)
            p.drawEllipse(QPointF(bx - br * 0.82, by + br * 0.82), br * 0.32, br * 0.32)
            # 主梦境气泡
            p.drawEllipse(QPointF(bx, by), br, br * 0.90)
            # 梦里的迷你大橘子！
            if br > 10:
                or_r = br * 0.46
                p.setBrush(QColor(255, 162, 52, a_d))
                p.setPen(QPen(QColor(218, 114, 24, a_d), 1.2))
                p.drawEllipse(QPointF(bx, by + 2), or_r, or_r * 0.88)
                p.setBrush(QColor(96, 200, 102, a_d))
                p.setPen(Qt.NoPen)
                p.drawEllipse(QPointF(bx + or_r * 0.2, by - or_r * 0.82), or_r * 0.36, or_r * 0.18)

        elif k == "dance":
            # 彩色跳跃音符环绕飞舞
            p.setFont(QFont("Microsoft YaHei", max(13, int(w * 0.07)), QFont.Bold))
            notes = (("♪", "#FF6B9D"), ("♫", "#56CCF2"), ("♬", "#FFD166"), ("♪", "#B388FF"))
            for idx, (sym, col) in enumerate(notes):
                prog = (t * 0.85 + idx * 0.25) % 1.0
                nx = cx + math.cos(idx * 1.6 + t * 3.0) * w * 0.50
                ny = pet.pad_top + h * (0.72 - 0.62 * prog)
                c = QColor(col)
                c.setAlpha(int(235 * math.sin(prog * math.pi) * env))
                p.setPen(c)
                p.drawText(QPointF(nx, ny), sym)

        elif k == "bubble_blow":
            # 0.50..2.15s 从嘴边缓缓吹大一颗超梦幻虹彩巨泡！2.15s 啵一声炸裂成璀璨水环！
            if 0.48 <= t < 2.15:
                bu = (t - 0.48) / 1.67
                rad = w * (0.04 + 0.25 * math.sin(bu * math.pi * 0.5))
                bx = cx + pet.facing * w * (0.12 + 0.24 * bu) + math.sin(t * 5.0) * 5.0
                by = pet.pad_top + h * (0.42 - 0.32 * bu)
                rg = QRadialGradient(bx - rad * 0.25, by - rad * 0.25, rad * 1.2)
                rg.setColorAt(0.0, QColor(255, 255, 255, 165))
                rg.setColorAt(0.45, QColor(150, 225, 255, 78))
                rg.setColorAt(0.80, QColor(255, 185, 232, 95))
                rg.setColorAt(1.0, QColor(130, 210, 255, 195))
                p.setBrush(rg)
                p.setPen(QPen(QColor(180, 235, 255, 225), 2.0))
                p.drawEllipse(QPointF(bx, by), rad, rad * (0.96 + 0.04 * math.sin(t * 10.0)))
                # 亮白大高光月牙
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(255, 255, 255, 220))
                p.drawEllipse(QPointF(bx - rad * 0.34, by - rad * 0.34), rad * 0.24, rad * 0.14)
            elif 2.15 <= t <= 2.65:
                pu = (t - 2.15) / 0.50
                bx = cx + pet.facing * w * 0.36
                by = pet.pad_top + h * 0.10
                p.setPen(QPen(QColor(150, 226, 255, int(235 * (1.0 - pu))), 2.8))
                p.setBrush(Qt.NoBrush)
                p.drawEllipse(QPointF(bx, by), w * (0.26 + 0.24 * pu), w * (0.26 + 0.24 * pu))

        elif k == "surf":
            # 浪尖飞溅亮白水花微粒
            for idx in range(6):
                prog = (t * 2.0 + idx * 0.16) % 1.0
                sx_w = cx + (-1 if idx % 2 == 0 else 1) * w * (0.20 + 0.38 * prog)
                sy_w = foot_y - 8.0 - 26.0 * math.sin(prog * math.pi)
                a_w = int(230 * (1.0 - prog) * env)
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(235, 250, 255, a_w))
                p.drawEllipse(QPointF(sx_w, sy_w), 5.0 * (1.0 - prog * 0.4), 5.0 * (1.0 - prog * 0.4))

        elif k == "heart_beam":
            # 发射三道饱满发光立体粉红爱心冲击波！
            if t >= 0.40:
                bu = (t - 0.40) / max(0.01, self.dur - 0.40)
                for idx in range(3):
                    wave_u = bu * 1.45 - idx * 0.22
                    if 0.0 < wave_u < 1.0:
                        hx = cx + pet.facing * w * (0.12 + 0.56 * wave_u)
                        hy = pet.pad_top + h * (0.44 - 0.14 * wave_u)
                        hs = w * (0.10 + 0.21 * wave_u)
                        a_h = int(245 * (1.0 - wave_u))
                        c_fill = QColor(255, 118, 164, int(a_h * 0.55))
                        c_edge = QPen(QColor(255, 72, 132, a_h), 3.0)
                        _draw_heart(p, hx, hy, hs, c_fill, c_edge)
                        _draw_spark_star(p, hx + hs * 0.72, hy - hs * 0.42, 9.0 * (1.0 - wave_u * 0.4),
                                         QColor(255, 232, 132, a_h), rot=t * 180.0)

        elif k == "pout":
            # 头顶经典动漫红色井字生气符号 💢 + 跺脚烟尘
            if t < 2.2:
                pulse = 1.0 + 0.18 * math.sin(t * 16.0)
                ax = cx + w * 0.28
                ay = head_y + h * 0.02
                s = w * 0.055 * pulse
                p.setPen(QPen(QColor(255, 78, 96, int(235 * env)), max(2.4, w * 0.012)))
                for dx_s, dy_s in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
                    path = QPainterPath()
                    path.moveTo(ax + dx_s * s * 0.95, ay + dy_s * s * 0.28)
                    path.quadTo(ax + dx_s * s * 0.28, ay + dy_s * s * 0.28,
                                ax + dx_s * s * 0.28, ay + dy_s * s * 0.95)
                    p.drawPath(path)
                # 每次跺脚脚底小尘烟
                for tm in (0.25, 0.78, 1.32):
                    if 0.0 <= t - tm < 0.40:
                        du = (t - tm) / 0.40
                        a_d = int(200 * (1.0 - du))
                        p.setPen(Qt.NoPen)
                        p.setBrush(QColor(215, 226, 240, a_d))
                        for side in (-1, 1):
                            p.drawEllipse(QPointF(cx + side * w * (0.18 + 0.24 * du), foot_y - 4 - 8 * du),
                                          10.0 * (1.0 - du * 0.3), 7.0 * (1.0 - du * 0.3))

        p.restore()
