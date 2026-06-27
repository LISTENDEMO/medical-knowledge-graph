from pathlib import Path
import sys

from playwright.sync_api import sync_playwright


BASE_URL = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:4173"
SCREENSHOT = Path(__file__).resolve().parent / "mobile-layout.png"


with sync_playwright() as playwright:
    browser = playwright.chromium.launch(headless=True)
    page = browser.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=1)
    page.goto(BASE_URL, wait_until="networkidle")

    viewport_width = page.evaluate("window.innerWidth")
    document_width = page.evaluate("document.documentElement.scrollWidth")
    assert document_width <= viewport_width, (
        f"页面横向溢出: document={document_width}, viewport={viewport_width}"
    )

    history_button = page.get_by_role("button", name="打开历史会话")
    graph_button = page.get_by_role("button", name="打开图谱面板")
    assert history_button.is_visible(), "手机端缺少历史入口"
    assert graph_button.is_visible(), "手机端缺少图谱入口"

    history_button.click()
    history_drawer = page.locator("#conversation-history")
    assert "mobile-open" in (history_drawer.get_attribute("class") or "")
    page.get_by_role("button", name="关闭历史会话").click()
    assert "mobile-open" not in (history_drawer.get_attribute("class") or "")

    graph_button.click()
    graph_drawer = page.locator("#graph-inspector")
    assert "mobile-open" in (graph_drawer.get_attribute("class") or "")
    page.get_by_role("button", name="关闭图谱面板").click()
    assert "mobile-open" not in (graph_drawer.get_attribute("class") or "")

    assert page.locator(".prompt-grid button").first.is_visible()
    assert page.get_by_label("输入问题").is_visible()
    page.wait_for_timeout(300)
    page.screenshot(path=str(SCREENSHOT), full_page=True)
    browser.close()
