"""VoxWink sidebar and operator lifecycle for Blender."""

import errno
import textwrap
from time import monotonic

import bpy
from bpy.app.handlers import persistent
from mathutils import Vector

from . import pip, session, targets

# Only retain a view while visiting Pip. No file or preference changes.
_visit = None


def _t(en, zh):
    return zh if bpy.app.translations.locale.startswith("zh") else en


def _open_pip(context):
    global _visit
    window = context.window
    if context.mode != "OBJECT":
        raise ValueError("Switch to Object Mode before opening Pip")
    if context.area.type != "VIEW_3D" or context.space_data.local_view:
        raise ValueError("Open a normal 3D Viewport outside Local View")
    active = pip.find(window.scene)
    if active:
        return active
    if _visit is not None:
        _leave()
    scene, obj = next(
        ((s, o) for s in bpy.data.scenes if (o := pip.find(s)) and s.library is None),
        (None, None),
    )
    if scene is None:
        scene, obj = pip.create()
    view = context.space_data
    rv = view.region_3d
    if not rv:
        raise ValueError("Use a single 3D view")
    sh = view.shading
    saved = [
        (owner, name, getattr(owner, name))
        for owner, names in (
            (
                sh,
                (
                    "type",
                    "light",
                    "studio_light",
                    "color_type",
                    "show_specular_highlight",
                    "show_cavity",
                    "cavity_type",
                    "cavity_ridge_factor",
                    "cavity_valley_factor",
                    "show_object_outline",
                    "background_type",
                ),
            ),
            (view.overlay, ("show_overlays",)),
            (view, ("show_gizmo",)),
            (
                rv,
                ("view_perspective", "view_distance", "view_rotation", "view_location"),
            ),
        )
        for name in names
    ]
    saved = [(o, n, v.copy() if hasattr(v, "copy") else v) for o, n, v in saved]
    _visit = window, window.scene, scene, saved
    window.scene = scene
    view.overlay.show_overlays = False
    view.show_gizmo = False
    sh.type = "SOLID"
    pip.style(sh)
    view.shading.background_type = "THEME"
    rv.view_perspective = "ORTHO"
    rv.view_rotation = Vector((-6, 30, -4.6)).to_track_quat("-Z", "Y")
    width = context.area.width
    sidebar = next((r.width for r in context.area.regions if r.type == "UI"), 0)
    height = max(1, context.area.height - 54)
    scale = max(width, height)
    distance = max(10.8 * scale / max(1, width - sidebar), 10.9 * scale / height)
    rv.view_distance = distance
    offset = max(0, sidebar - 48) * 0.68 * distance / scale
    rv.view_location = Vector((0, 0, 1)) + rv.view_rotation @ Vector((offset, 0, 0))
    return obj


def _leave():
    global _visit
    if not _visit:
        return
    window, original, preview, saved = _visit
    _visit = None
    try:
        if window.scene == preview and original.name in bpy.data.scenes:
            window.scene = original
    except ReferenceError:
        pass
    for owner, name, value in saved:
        try:
            setattr(owner, name, value)
        except (AttributeError, ReferenceError, RuntimeError, TypeError):
            pass


@persistent
def _forget_visit(*args):
    global _visit
    _visit = None
    session.error = ""


def _example(context):
    obj = context.active_object
    if obj and (obj.type == "ARMATURE" or (obj.type == "MESH" and obj.data.shape_keys)):
        return None
    return pip.find(context.window.scene)


def _bind(context):
    context.view_layer.update()
    fox = _example(context)
    if fox:
        return pip.Pip(fox)
    obj = context.active_object
    if obj and (not obj.select_get() or not obj.visible_get()):
        raise ValueError("Select a visible face mesh or armature")
    return targets.bind(obj)


class VOXWINK_OT_start(bpy.types.Operator):
    bl_idname = "voxwink.start"
    bl_label = "VoxWink"
    bl_description = "Start one expression preview. Stop restores the initial pose"

    mode: bpy.props.EnumProperty(
        default="DEMO",
        options={"SKIP_SAVE"},
        items=[
            ("PIP", "Try Pip", "Open a demo scene. No phone required"),
            (
                "DEMO",
                "Preview expressions",
                "Send synthetic gestures to the active target",
            ),
            (
                "LIVE",
                "Connect iPhone",
                "Receive iFacialMocap on your trusted local network",
            ),
        ],
    )

    @classmethod
    def poll(cls, context):
        return session.current is None

    @classmethod
    def description(cls, context, properties):
        return {
            "PIP": "Create or reopen the Pip scene with synthetic expressions (offline)",
            "LIVE": "Receive face data via UDP on a trusted LAN. No recording",
            "DEMO": "Animate the target with synthetic gestures without using the network",
        }.get(properties.mode, cls.bl_description)

    def execute(self, context):
        try:
            if self.mode == "PIP":
                _open_pip(context)
            target = _bind(context)
            phone = context.window_manager.voxwink_ip if self.mode == "LIVE" else None
            session.start(context, target, phone)
            return {"FINISHED"}
        except (ValueError, RuntimeError, OSError, ReferenceError) as exc:
            if self.mode == "PIP":
                _leave()
            message = str(exc)
            if isinstance(exc, OSError):
                message = (
                    "UDP 49983 busy. Close other face receivers."
                    if exc.errno in (errno.EADDRINUSE, errno.EACCES, 10048, 10013)
                    else "Check your LAN and the phone address."
                )
            session.error = message
            self.report({"WARNING"}, message)
            return {"CANCELLED"}


class VOXWINK_OT_stop(bpy.types.Operator):
    bl_idname = "voxwink.stop"
    bl_label = "Stop & restore"
    bl_description = (
        "Stop the stream and restore the pose, without saving or keyframing"
    )

    def execute(self, context):
        session.stop()
        return {"FINISHED"}


class VOXWINK_OT_back(bpy.types.Operator):
    bl_idname = "voxwink.back"
    bl_label = "Return to scene"
    bl_description = (
        "Stop Pip and restore the previous view. The demo scene remains in memory"
    )

    def execute(self, context):
        session.stop()
        _leave()
        return {"FINISHED"}


class VOXWINK_OT_calibrate(bpy.types.Operator):
    bl_idname = "voxwink.calibrate"
    bl_label = "Calibrate neutral"
    bl_description = (
        "Hold a relaxed expression with eyes open and lips together for one second"
    )

    @classmethod
    def poll(cls, context):
        return bool(session.current and session.current.source)

    def execute(self, context):
        session.current.source.calibrate()
        return {"FINISHED"}


def _button(col, mode, label, icon):
    row = col.row()
    row.scale_y = 1.35
    row.operator("voxwink.start", text=label, icon=icon).mode = mode


def _meters(layout, values):
    for label, key in (
        (_t("Blink L", "左眼"), "eyeBlinkLeft"),
        (_t("Blink R", "右眼"), "eyeBlinkRight"),
        (_t("Jaw", "开口"), "jawOpen"),
        (_t("Smile", "微笑"), "mouthSmileLeft"),
    ):
        value = values.get(key, 0)
        if key == "mouthSmileLeft":
            value = (value + values.get("mouthSmileRight", 0)) / 2
        layout.progress(factor=value, text=f"{label}   {value:.0%}")


def _active(layout, state):
    box = layout.box()
    target = state.target
    name = target.label
    if target.count:
        name += f"  ·  {target.count} " + (
            _t("keys", "个形态键")
            if name.startswith("ARKit")
            else _t("controls", "个控制器")
        )
    box.label(text=name, icon="OUTLINER_OB_MESH")
    stream = state.source
    if stream:
        captions = {
            "TRACKING": _t("Tracking", "跟踪中"),
            "HOLD": _t("Brief hold", "短暂保持"),
            "LOST": _t("Lost · retrying", "丢失 · 重试中"),
            "WAITING": _t("Waiting for phone", "等待手机"),
        }
        box.label(
            text=f"{captions[stream.status]}  ·  {stream.hz:.0f} pkt/s", icon="URL"
        )
        if stream.status in ("WAITING", "LOST"):
            box.label(
                text=_t("Check app, LAN & UDP 49983", "检查 App、局域网及 UDP 49983")
            )
        if stream.invalid:
            box.label(
                text=_t("Invalid packets: ", "异常包：") + str(stream.invalid),
                icon="ERROR",
            )
        if stream.calibrating:
            box.label(
                text=_t("Eyes open, lips together", "睁眼，放松闭嘴约一秒"), icon="TIME"
            )
        elif stream.calibrated:
            box.label(text=_t("Neutral set", "中性表情已校准"), icon="CHECKMARK")
        calibrate = box.row()
        calibrate.enabled = stream.status == "TRACKING" and not stream.calibrating
        calibrate.operator(
            "voxwink.calibrate",
            text=_t("Calibrate neutral", "校准中性表情"),
            icon="TRACKING",
        )
    else:
        box.label(
            text=_t("Offline demo", "离线演示") + "  ·  " + state.caption, icon="PLAY"
        )
    _meters(box, state.values)
    if target.label == "ChestnutMC" and not stream and monotonic() - state.start < 25:
        box.label(
            text=_t("First load: wait for shaders", "初次加载请等待材质编译"),
            icon="INFO",
        )
    stop = layout.row()
    stop.scale_y = 1.5
    stop.operator("voxwink.stop", text=_t("Stop & restore", "停止并还原"), icon="PAUSE")


class VOXWINK_PT_panel(bpy.types.Panel):
    bl_label = "VoxWink"
    bl_category = "VoxWink"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"

    def draw(self, context):
        col = self.layout.column(align=False)
        state = session.current
        if state:
            _active(col, state)
        else:
            if session.error:
                warning = col.box()
                warning.alert = True
                for line in textwrap.wrap(
                    session.error, max(18, int(context.region.width / 8))
                ):
                    warning.label(text=line)
            fox = _example(context)
            info = col.box()
            if fox:
                info.label(text="Pip", icon="OUTLINER_OB_MESH")
            elif context.active_object and context.active_object.type in (
                "MESH",
                "ARMATURE",
            ):
                info.label(text=context.active_object.name, icon="RESTRICT_SELECT_OFF")
            else:
                info.label(text=_t("Select a face mesh or rig", "请选择面部网格或骨架"))
            _button(
                info, "DEMO", _t("Preview expressions", "离线预览表情"), "SHAPEKEY_DATA"
            )
            live = col.box()
            live.label(text="iFacialMocap", icon="URL")
            if __package__ == "voxwink_preview" and not (
                getattr(bpy.app, "online_access_overriden", False)
                or getattr(bpy.app, "online_access_override", False)
            ):
                live.label(
                    text=_t("This Blender session only", "仅本次 Blender 会话"),
                    icon="INFO",
                )
                live.prop(
                    context.preferences.system,
                    "use_online_access",
                    text=_t("Allow online access", "允许 Blender 在线访问"),
                )
            elif not bpy.app.online_access:
                live.label(
                    text=_t("Preferences > System", "偏好设置 > 系统"), icon="INFO"
                )
                live.label(
                    text=_t("Enable Allow Online Access", "请启用「允许在线访问」")
                )
            live.prop(
                context.window_manager, "voxwink_ip", text=_t("Phone IP", "手机 IP")
            )
            connect = live.column()
            connect.enabled = bpy.app.online_access and bool(
                context.window_manager.voxwink_ip.strip()
            )
            _button(connect, "LIVE", _t("Connect iPhone", "连接 iPhone"), "LINKED")
            if not fox:
                col.separator()
                col.operator(
                    "voxwink.start",
                    text=_t("Add example scene: Pip", "添加可选示例场景：Pip"),
                    icon="SCENE_DATA",
                ).mode = "PIP"
        if _visit:
            col.operator(
                "voxwink.back",
                text=_t("Return to scene", "返回原场景"),
                icon="LOOP_BACK",
            )
        col.label(
            text=_t("Expressions only · no recording", "仅驱动表情 · 不录制"),
            icon="LOCKED",
        )


_CLASSES = (
    VOXWINK_OT_start,
    VOXWINK_OT_calibrate,
    VOXWINK_OT_stop,
    VOXWINK_OT_back,
    VOXWINK_PT_panel,
)


def register():
    for cls in _CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.WindowManager.voxwink_ip = bpy.props.StringProperty(
        name="iPhone IPv4",
        description="Private LAN address shown by iFacialMocap",
        options={"SKIP_SAVE"},
        maxlen=15,
    )
    for group in session.handlers():
        group.append(session.stop_before_change)
    bpy.app.handlers.load_pre.append(_forget_visit)


def unregister():
    session.stop()
    _leave()
    for group in session.handlers():
        group.remove(session.stop_before_change)
    bpy.app.handlers.load_pre.remove(_forget_visit)
    del bpy.types.WindowManager.voxwink_ip
    for cls in reversed(_CLASSES):
        bpy.utils.unregister_class(cls)
