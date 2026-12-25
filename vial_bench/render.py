"""Offscreen rendering, with a software pixel format when the GPU path is missing."""

from __future__ import annotations

import ctypes

import mujoco
import numpy as np


def make_renderer(model: mujoco.MjModel, height: int = 480, width: int = 640) -> mujoco.Renderer:
    try:
        return mujoco.Renderer(model, height=height, width=width)
    except Exception:
        _allow_software_cgl()
        return mujoco.Renderer(model, height=height, width=width)


def render_camera(model, data, camera: str = "bench", height: int = 480, width: int = 640) -> np.ndarray:
    renderer = make_renderer(model, height=height, width=width)
    try:
        renderer.update_scene(data, camera=camera)
        return renderer.render().copy()
    finally:
        renderer.close()


def _allow_software_cgl() -> None:
    """Retry CGL without requiring an accelerated pixel format."""
    try:
        from mujoco.cgl import GLContext
        from mujoco.cgl import cgl
    except Exception:
        return

    def __init__(self, max_width, max_height):
        del max_width, max_height
        attrib = cgl.CGLPixelFormatAttribute
        profile = cgl.CGLOpenGLProfile
        attrib_values = (
            attrib.CGLPFAOpenGLProfile, profile.CGLOGLPVersion_Legacy,
            attrib.CGLPFAColorSize, 24,
            attrib.CGLPFAAlphaSize, 8,
            attrib.CGLPFADepthSize, 24,
            attrib.CGLPFAStencilSize, 8,
            0,
        )
        attribs = (ctypes.c_int * len(attrib_values))(*attrib_values)
        self._pix = cgl.CGLPixelFormatObj()
        npix = cgl.GLint()
        cgl.CGLChoosePixelFormat(attribs, ctypes.byref(self._pix), ctypes.byref(npix))
        self._context = cgl.CGLContextObj()
        cgl.CGLCreateContext(self._pix, 0, ctypes.byref(self._context))

    GLContext.__init__ = __init__
