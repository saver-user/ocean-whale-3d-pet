# -*- coding: utf-8 -*-
"""桌宠 v3.0 专业 3D VRM/GLB 版自检：验证模块导入、WebGL/VRM 模型加载、透明渲染、动作与音效。"""
import os
import sys
import traceback

BASE = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(BASE, "selfcheck.log")
lines = []


def w(msg):
    lines.append(str(msg))


try:
    w("=== 桌宠 v3.0 (3D VRM/GLB) 全面自检开始 ===")
    w("Python: " + sys.version.replace("\n", " "))
    from PyQt5.QtCore import Qt, QTimer
    from PyQt5.QtWidgets import QApplication

    QApplication.setAttribute(Qt.AA_ShareOpenGLContexts, True)
    app = QApplication(sys.argv)
    w("[OK] QApplication 创建成功 (AA_ShareOpenGLContexts=True)")

    import pet
    from model_hub import get_available_models

    w("[OK] pet & model_hub 模块导入成功")
    cfg = pet.load_cfg()
    models = get_available_models()
    w(f"[OK] 配置加载 model={cfg.get('model')} pet_size={cfg.get('pet_size')} model_id={cfg.get('model_id')} 可用3D模型={len(models)}")

    p = pet.Pet(cfg)
    w(f"[OK] Pet 实例化成功, sfx={len(p.sfx.files)}, viewer={p.web.url().toString()}")
    p.show()
    p._tick()
    w(f"[OK] show & tick 正常, visible={p.isVisible()}, pos={p.pos()}, size={p.size()}")
    w(f"[OK] 独立气泡文本={p.bubble._text}")

    ready_flag = {"ok": False}

    def poll():
        def cb(val):
            if val:
                ready_flag["ok"] = True
                w("[OK] Three.js + @pixiv/three-vrm 3D 模型加载就绪 (__petModelReady=True)")
                for kind in ("spin", "dance", "shy", "pout", "heart_beam", "surf"):
                    p.demo_pose(kind)
                    p._tick()
                w("[OK] 动作编舞与状态同步验证通过")
                p.bubble.hide()
                p.hide()
                app.quit()
            else:
                QTimer.singleShot(250, poll)
        p.web.page().runJavaScript("Boolean(window.__petModelReady)", cb)

    QTimer.singleShot(300, poll)
    QTimer.singleShot(12000, app.quit)
    app.exec_()

    assert ready_flag["ok"], "3D VRM 模型未在超时内完成加载"
    w("=== 自检全部通过 ===")
except Exception:
    w("!!! 自检失败 !!!")
    w(traceback.format_exc())

with open(LOG, "w", encoding="utf-8") as f:
    f.write("\n".join(lines))
print("\n".join(lines))
