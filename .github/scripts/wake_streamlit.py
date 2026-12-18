import asyncio
import os

from playwright.async_api import TimeoutError as PlaywrightTimeoutError
from playwright.async_api import async_playwright


async def main():
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch()
        try:
            page = await browser.new_page()
            await page.goto(
                os.environ["APP_URL"],
                wait_until="domcontentloaded",
                timeout=120_000,
            )

            wake_button = page.get_by_role(
                "button", name="Yes, get this app back up!"
            )
            try:
                await wake_button.wait_for(state="visible", timeout=5_000)
            except PlaywrightTimeoutError:
                print("Wake prompt not shown; app may already be running.")
            else:
                await wake_button.click()
                await page.wait_for_timeout(90_000)
                print("Clicked the app wake button.")
        finally:
            await browser.close()


asyncio.run(main())
