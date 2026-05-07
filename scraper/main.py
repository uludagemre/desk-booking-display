import os
import time
import logging
import traceback
from datetime import datetime

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from azure.identity import DefaultAzureCredential
from azure.keyvault.secrets import SecretClient
from azure.data.tables import TableServiceClient, UpdateMode
from opencensus.ext.azure.log_exporter import AzureLogHandler

KEYVAULT_URL = os.environ["KEYVAULT_URL"]
TABLE_CONNECTION_STRING = os.environ["TABLE_CONNECTION_STRING"]
APPINSIGHTS_CONNECTION_STRING = os.environ["APPINSIGHTS_CONNECTION_STRING"]
BOOKING_TOOL_URL = os.environ["BOOKING_TOOL_URL"]
POLL_INTERVAL_SECONDS = int(os.environ.get("POLL_INTERVAL_SECONDS", "30"))

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
logger.addHandler(AzureLogHandler(connection_string=APPINSIGHTS_CONNECTION_STRING))


def get_credentials():
    credential = DefaultAzureCredential()
    client = SecretClient(vault_url=KEYVAULT_URL, credential=credential)
    username = client.get_secret("booking-username").value
    password = client.get_secret("booking-password").value
    return username, password


def build_driver():
    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1920,1080")
    return webdriver.Chrome(options=options)


def login(driver, username, password):
    driver.get(BOOKING_TOOL_URL)
    wait = WebDriverWait(driver, 15)

    # TODO: update selectors to match your booking tool's login form
    wait.until(EC.presence_of_element_located((By.ID, "username"))).send_keys(username)
    driver.find_element(By.ID, "password").send_keys(password)
    driver.find_element(By.CSS_SELECTOR, "button[type=submit]").click()
    wait.until(EC.url_changes(BOOKING_TOOL_URL))
    logger.info("Login successful")


def scrape_desk_status(driver) -> dict[str, str]:
    """
    Returns a dict of desk_id -> "free" | "booked".
    TODO: update selectors to match your booking tool's floor map DOM.
    """
    wait = WebDriverWait(driver, 15)
    wait.until(EC.presence_of_all_elements_located((By.CSS_SELECTOR, "[data-desk-id]")))

    desks = {}
    for el in driver.find_elements(By.CSS_SELECTOR, "[data-desk-id]"):
        desk_id = el.get_attribute("data-desk-id")
        status = "booked" if "booked" in el.get_attribute("class") else "free"
        desks[desk_id] = status
    return desks


def save_status(table_client, desks: dict[str, str]):
    for desk_id, status in desks.items():
        table_client.upsert_entity(
            mode=UpdateMode.REPLACE,
            entity={
                "PartitionKey": "desk",
                "RowKey": desk_id,
                "status": status,
                "updated_at": datetime.utcnow().isoformat(),
            },
        )


def take_screenshot(driver, reason: str):
    path = f"/tmp/error_{reason}_{int(time.time())}.png"
    driver.save_screenshot(path)
    logger.error("Screenshot saved to %s", path)


def run():
    username, password = get_credentials()
    table_service = TableServiceClient.from_connection_string(TABLE_CONNECTION_STRING)
    table_client = table_service.get_table_client("DeskStatus")

    driver = build_driver()
    try:
        login(driver, username, password)
        session_start = time.time()

        while True:
            # Re-login every 2 hours to avoid session expiry
            if time.time() - session_start > 7200:
                driver.quit()
                driver = build_driver()
                login(driver, username, password)
                session_start = time.time()

            try:
                desks = scrape_desk_status(driver)
                save_status(table_client, desks)
                logger.info("Updated %d desks", len(desks))
            except Exception:
                take_screenshot(driver, "scrape_failure")
                logger.error("Scrape failed:\n%s", traceback.format_exc())

            time.sleep(POLL_INTERVAL_SECONDS)
    finally:
        driver.quit()


if __name__ == "__main__":
    run()
