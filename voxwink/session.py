"""One main-thread timer owns both input and target. Nothing is recorded."""

from time import monotonic

import bpy
from bpy.app.handlers import persistent

from . import demo
from .stream import LiveStream


class Session:
    def __init__(self, context, target, source):
        self.window = context.window
        self.scene = context.window.scene
        self.target = target
        self.source = source
        self.start = monotonic()
        self.values = {}
        self.caption = "Ready"
        self.last_draw = 0

    def update(self, now):
        if self.window.scene != self.scene:
            raise ValueError("Scene changed")
        if self.scene.objects.get(self.target.object.name) != self.target.object:
            raise ValueError("Target no longer in the scene")
        if self.source is None:
            self.caption, values = demo.sample(now - self.start)
        else:
            if not bpy.app.online_access:
                raise ValueError("Online access disabled")
            values = self.source.poll(now)
            self.caption = self.source.status
            if self.caption == "WAITING":
                return
        if self.values != values:
            self.target.apply(values)
            self.values = values


current = None
error = ""


def start(context, target, phone=None):
    global current, error
    if current:
        raise ValueError("Stop the active session first")
    if phone is not None and not bpy.app.online_access:
        raise ValueError("Enable Allow Online Access under Preferences > System")
    error = ""
    source = LiveStream(phone) if phone is not None else None
    try:
        current = Session(context, target, source)
        bpy.app.timers.register(_tick, first_interval=0)
    except Exception:
        current = None
        if source:
            source.close()
        raise


def stop(message="", *, ticking=False):
    global current, error
    session, current = current, None
    if not ticking and bpy.app.timers.is_registered(_tick):
        bpy.app.timers.unregister(_tick)
    error = message
    if session:
        if session.source:
            session.source.close()
        try:
            session.target.restore()
        except (ValueError, ReferenceError, RuntimeError):
            error = "Target changed. Check the original pose before saving."


def _tick():
    if current is None:
        return None
    now = monotonic()
    try:
        current.update(now)
        if now - current.last_draw >= 0.1:
            for area in current.window.screen.areas:
                if area.type == "VIEW_3D":
                    area.tag_redraw()
            current.last_draw = now
    except Exception as exc:
        stop(
            str(exc)
            if isinstance(exc, ValueError)
            else "Target or network unavailable. Reconnect.",
            ticking=True,
        )
        return None
    return 1 / 60


@persistent
def stop_before_change(*args):
    if current:
        stop()


def handlers():
    h = bpy.app.handlers
    return h.load_pre, h.save_pre, h.undo_pre, h.redo_pre, h.render_init
