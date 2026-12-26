"""
HTPC trackpad web view entity, served by the HTPC Agent.

:copyright: (c) 2026 by Meir Miyara.
:license: MPL-2.0, see LICENSE for more details.
"""

from ucapi import webview
from ucapi_framework import WebViewEntity

from uc_intg_htpc.config import HTCPConfig
from uc_intg_htpc.const import AGENT_PORT

TRACKPAD_BUTTONS = {
    webview.Button.DPAD_UP: ("key", webview.ButtonKey.ARROW_UP),
    webview.Button.DPAD_DOWN: ("key", webview.ButtonKey.ARROW_DOWN),
    webview.Button.DPAD_LEFT: ("key", webview.ButtonKey.ARROW_LEFT),
    webview.Button.DPAD_RIGHT: ("key", webview.ButtonKey.ARROW_RIGHT),
    webview.Button.DPAD_MIDDLE: ("key", webview.ButtonKey.ENTER),
    webview.Button.BACK: ("key", webview.ButtonKey.ESCAPE),
    webview.Button.CHANNEL_UP: ("key", webview.ButtonKey.CHANNEL_UP),
    webview.Button.CHANNEL_DOWN: ("key", webview.ButtonKey.CHANNEL_DOWN),
    webview.Button.PLAY: ("key", webview.ButtonKey.MEDIA_PLAY_PAUSE),
    webview.Button.NEXT: ("key", webview.ButtonKey.MEDIA_TRACK_NEXT),
    webview.Button.PREV: ("key", webview.ButtonKey.MEDIA_TRACK_PREVIOUS),
    webview.Button.VOLUME_UP: ("pass", None),
    webview.Button.VOLUME_DOWN: ("pass", None),
    webview.Button.MUTE: ("pass", None),
}


def _button_actions() -> dict:
    actions = {}
    for button, (action, key) in TRACKPAD_BUTTONS.items():
        actions[str(button)] = {"action": action} if key is None else {"action": action, "key": str(key)}
    return actions


def create_webviews(cfg: HTCPConfig, _device) -> list[WebViewEntity]:
    if not cfg.enable_trackpad:
        return []

    options = {
        webview.Options.URL: f"http://{cfg.host}:{AGENT_PORT}/trackpad",
        webview.Options.BACKGROUND_COLOR: "#0B0D12",
        webview.Options.SHOW_NAVIGATION: False,
        webview.Options.DEVICE_API: False,
        webview.Options.BUTTONS: _button_actions(),
    }
    if cfg.trackpad_key:
        options[webview.Options.AUTH] = {
            "type": webview.AuthType.BEARER,
            "token": cfg.trackpad_key,
        }

    return [
        WebViewEntity(
            f"webview.{cfg.identifier}.trackpad",
            f"{cfg.name} Trackpad",
            options,
            icon="uc:mouse",
        )
    ]
