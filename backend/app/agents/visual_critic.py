import ipaddress
import logging
from urllib.parse import urlparse

logger = logging.getLogger(__name__)


def _is_blocked_url(url: str) -> bool:
    """Block local/private network and file:// URLs to prevent SSRF in headless browser."""
    parsed = urlparse(url)
    scheme = parsed.scheme.lower()
    if scheme in {"data", "about", "blob"}:
        return False
    if scheme not in {"http", "https"}:
        return True

    hostname = (parsed.hostname or "").lower()
    if not hostname or hostname in {"localhost", "127.0.0.1", "::1"}:
        return True

    try:
        ip = ipaddress.ip_address(hostname)
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
            return True
    except ValueError:
        pass

    return False


async def inspect_html_layout(html: str) -> list[str]:
    """
    Render generated HTML in headless Playwright (1280x720) with SSRF network blocking
    and return a list of layout/DOM/JS issues. Returns [] if Playwright is unavailable
    or no issues are found.
    """
    if not html or not html.strip():
        return ["Generated HTML is empty."]

    try:
        from playwright.async_api import async_playwright
    except ImportError:
        logger.warning("Playwright not installed; skipping visual critic.")
        return []

    issues: list[str] = []
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(viewport={"width": 1280, "height": 720})
            page = await context.new_page()

            async def _handle_route(route):
                if _is_blocked_url(route.request.url):
                    await route.abort()
                else:
                    await route.continue_()

            await page.route("**/*", _handle_route)
            page.on("pageerror", lambda err: issues.append(f"JS runtime error: {err}"))

            await page.set_content(html, wait_until="domcontentloaded", timeout=10000)

            dom_report = await page.evaluate(
                """() => {
                    const problems = [];
                    const bodyText = (document.body?.innerText || "").trim();
                    if (bodyText.length < 20) {
                        problems.push("Rendered document body has almost no visible text.");
                    }
                    const slides = document.querySelectorAll(".slide");
                    slides.forEach((slide, idx) => {
                        const sw = slide.scrollWidth;
                        const cw = slide.clientWidth;
                        const sh = slide.scrollHeight;
                        const ch = slide.clientHeight;
                        if (cw > 0 && sw > cw + 8) {
                            problems.push(`Slide ${idx + 1} has horizontal overflow (${sw}px > ${cw}px).`);
                        }
                        if (ch > 0 && sh > ch + 48) {
                            problems.push(`Slide ${idx + 1} has significant vertical overflow (${sh}px > ${ch}px).`);
                        }
                    });
                    return problems;
                }"""
            )
            issues.extend(dom_report)
            await browser.close()
    except Exception as exc:
        logger.warning("Playwright visual critic skipped due to runtime error: %s", exc)
        return []

    return issues
