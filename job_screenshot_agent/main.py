import pandas as pd
import asyncio
import os
import logging
from playwright.async_api import async_playwright
import smtplib
from email.message import EmailMessage

# ---------------- CONFIG ----------------
EXCEL_FILE = "option1_job_links.xlsx"
SCREENSHOT_DIR = "/home/mohd/Pictures/Screenshots"
LOG_FILE = "logs.txt"

#
# Please Add your email and password to test, I have removed mine for security purpose
#

EMAIL_SENDER = "your_sender_email@gmail.com"
EMAIL_PASSWORD = "password"  # Gmail App Password
EMAIL_RECEIVER = "receiver_email@gmail.com"

# ----------------------------------------

# Setup logging
logging.basicConfig(
    filename=LOG_FILE,
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

# Ensure screenshot folder exists
os.makedirs(SCREENSHOT_DIR, exist_ok=True)


# ---------------- READ EXCEL ----------------
def read_urls():
    df = pd.read_excel(EXCEL_FILE)
    return df["URL"].dropna().tolist()


# ---------------- SCREENSHOT FUNCTION ----------------
async def capture_screenshots(urls):
    success_files = []
    failures = []

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()

        for i, url in enumerate(urls):
            try:
                logging.info(f"Opening URL: {url}")

                await page.goto(url, timeout=30000)

                file_path = f"{SCREENSHOT_DIR}/screenshot_{i}.png"
                await page.screenshot(path=file_path, full_page=True)

                success_files.append(file_path)
                logging.info(f"Success: {url}")

            except Exception as e:
                error_msg = str(e)
                failures.append((url, error_msg))
                logging.error(f"Failed: {url} | Error: {error_msg}")

        await browser.close()

    return success_files, failures


# ---------------- EMAIL FUNCTION ----------------
def send_email(attachments, failures):
    msg = EmailMessage()
    msg["Subject"] = "Job Screenshot Report"
    msg["From"] = EMAIL_SENDER
    msg["To"] = EMAIL_RECEIVER

    body = "Screenshots attached.\n\n"

    if failures:
        body += "Failed URLs:\n"
        for url, err in failures:
            body += f"- {url} | Error: {err}\n"
    else:
        body += "All URLs processed successfully."

    msg.set_content(body)

    # Attach screenshots
    for file in attachments:
        with open(file, "rb") as f:
            msg.add_attachment(
                f.read(),
                maintype="image",
                subtype="png",
                filename=os.path.basename(file)
            )

    # Send email
    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
        smtp.login(EMAIL_SENDER, EMAIL_PASSWORD)
        smtp.send_message(msg)


# ---------------- MAIN ----------------
async def main():
    urls = read_urls()

    print(f"Found {len(urls)} URLs")

    screenshots, failures = await capture_screenshots(urls)

    print(f"Success: {len(screenshots)}, Failed: {len(failures)}")

    send_email(screenshots, failures)

    print("Email sent!")


if __name__ == "__main__":
    try:
        loop = asyncio.get_running_loop()
        # Running inside Jupyter
        loop.create_task(main())
    except RuntimeError:
        # Running as normal Python script
        asyncio.run(main())