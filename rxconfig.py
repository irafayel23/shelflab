import os

import reflex as rx

# Watch source files without restarting Reflex when SQLite updates inventory.
os.environ.setdefault("REFLEX_HOT_RELOAD_OVERRIDE_PATHS", "assets:shelfside:rxconfig.py")

config = rx.Config(
    app_name="shelfside",
    telemetry_enabled=False,
    show_built_with_reflex=False,
    default_color_mode="light",
    trusted_proxy_hops=1,
    plugins=[
        rx.plugins.RadixThemesPlugin(
            theme=rx.theme(appearance="light", accent_color="tomato", radius="medium"),
        ),
    ],
    disable_plugins=[rx.plugins.SitemapPlugin],
)
