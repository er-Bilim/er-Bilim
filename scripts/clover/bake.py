"""Flattens SVG layers into raster pictures with headless Chrome (watercolour filters are slow to repaint, pixels are not)."""
import base64
import os
import shutil


class Baker:
    def __init__(self, scale=1.5, quality=84):
        from playwright.sync_api import sync_playwright
        self.scale, self.quality = scale, quality
        self._pw = sync_playwright().start()
        exe = os.environ.get("CHROME") or shutil.which("google-chrome") or shutil.which("chromium") or shutil.which("chromium-browser")
        self._browser = self._pw.chromium.launch(**({"executable_path": exe} if exe else {}))

    def __call__(self, svg, w, h, transparent):
        page = self._browser.new_page(viewport={"width": w, "height": h}, device_scale_factor=self.scale)
        page.set_content(f'<html><body style="margin:0;background:transparent">{svg}</body></html>')
        page.wait_for_timeout(300)
        if transparent:
            data, mime = page.screenshot(omit_background=True, type="png"), "image/png"
        else:
            data, mime = page.screenshot(type="jpeg", quality=self.quality), "image/jpeg"
        page.close()
        return f"data:{mime};base64,{base64.b64encode(data).decode()}"

    def close(self):
        self._browser.close()
        self._pw.stop()


def baker():
    """A Baker, or None when Playwright/Chrome is not available (then the picture stays all vector and still)."""
    try:
        return Baker()
    except Exception as e:
        print(f"[bake] no browser, drawing a still picture: {e}")
        return None
