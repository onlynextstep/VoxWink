"""VoxWink — local facial animation for Blender. No network on import."""


def register():
    from . import ui

    ui.register()


def unregister():
    from . import ui

    ui.unregister()
