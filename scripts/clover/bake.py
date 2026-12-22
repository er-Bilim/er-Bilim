"""Flattens SVG layers into raster pictures with headless Chrome (watercolour filters are slow to repaint, pixels are not)."""
import base64
import os
import shutil


class Baker:
    def __init__(self, scale=1.35, quality=.78):
        from playwright.sync_api import sync_playwright
        self.scale, self.quality = scale, quality
        self._pw = sync_playwright().start()
        exe = os.environ.get("CHROME") or shutil.which("google-chrome") or shutil.which("chromium") or shutil.which("chromium-browser")
        self._browser = self._pw.chromium.launch(**({"executable_path": exe} if exe else {}))

    def __call__(self, svg, w, h, transparent, scale=None):
        """SVG text -> data URI of a WebP picture (lossy, with alpha when transparent)."""
        page = self._browser.new_page(viewport={"width": w, "height": h}, device_scale_factor=scale or self.scale)
        page.set_content(f'<html><body style="margin:0;background:transparent">{svg}</body></html>')
        page.wait_for_timeout(200)
        png = base64.b64encode(page.screenshot(omit_background=transparent, type="png")).decode()
        uri = page.evaluate("""async ([src, q]) => {
            const im = new Image(); im.src = src; await im.decode();
            const c = document.createElement('canvas'); c.width = im.width; c.height = im.height;
            c.getContext('2d').drawImage(im, 0, 0);
            return c.toDataURL('image/webp', q); }""", [f"data:image/png;base64,{png}", self.quality])
        page.close()
        return uri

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
