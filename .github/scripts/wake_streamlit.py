import asyncio
import os

from playwright.async_api import TimeoutError as PlaywrightTimeoutError
from playwright.async_api import async_playwright


APP_READY_SELECTOR = '[data-testid="stAppViewContainer"]'
WAKE_PROMPT_TIMEOUT_MS = 30_000
APP_READY_TIMEOUT_MS = 300_000


async def app_is_ready(page):
    for frame in page.frames:
        if not frame.is_detached() and await frame.locator(
            APP_READY_SELECTOR
        ).is_visible():
            return True
    return False


async def wait_for_app(page, timeout_ms, timeout_message):
    deadline = asyncio.get_running_loop().time() + timeout_ms / 1_000
    while True:
        if await app_is_ready(page):
            return

        remaining_ms = int((deadline - asyncio.get_running_loop().time()) * 1_000)
        if remaining_ms <= 0:
            raise RuntimeError(timeout_message)
        await page.wait_for_timeout(min(1_000, remaining_ms))


async def main():
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch()
        try:
            page = await browser.new_page()
            response = await page.goto(
                os.environ["APP_URL"],
                wait_until="domcontentloaded",
                timeout=120_000,
            )
            if response is not None and response.status >= 400:
                raise RuntimeError(
                    f"App returned HTTP {response.status} while opening."
                )

            wake_button = page.get_by_role(
                "button", name="Yes, get this app back up!"
            )
            try:
                await wake_button.wait_for(
                    state="visible", timeout=WAKE_PROMPT_TIMEOUT_MS
                )
            except PlaywrightTimeoutError:
                await wait_for_app(
                    page,
                    WAKE_PROMPT_TIMEOUT_MS,
                    "Neither the Streamlit wake prompt nor the app view appeared.",
                )
                print("App is already running.")
            else:
                await wake_button.click()
                await wait_for_app(
                    page,
                    APP_READY_TIMEOUT_MS,
                    "Clicked the wake button, but the Streamlit app did not "
                    "become ready within five minutes.",
                )
                print("App woke up and is ready.")
        finally:
            await browser.close()


asyncio.run(main())
