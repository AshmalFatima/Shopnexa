import os
import re
import pytest

from pathlib import Path
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC


# --------------------------------------------------
# Configuration
# --------------------------------------------------

BASE_URL = os.getenv("SHOPNEXA_URL", "http://localhost")
TEST_EMAIL = os.getenv("SHOPNEXA_TEST_EMAIL")
TEST_PASSWORD = os.getenv("SHOPNEXA_TEST_PASSWORD")

SCREENSHOT_DIR = Path("test-results/screenshots")




# Store each test result so the fixture can capture failure screenshots.
@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    setattr(item, f"rep_{report.when}", report)


# --------------------------------------------------
# Browser setup and failure screenshots
# --------------------------------------------------

@pytest.fixture
def driver(request):
    options = webdriver.ChromeOptions()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1920,1080")

    remote_url = os.getenv("SELENIUM_REMOTE_URL")
    if remote_url:
        browser = webdriver.Remote(
            command_executor=remote_url,
            options=options
        )
    else:
        browser = webdriver.Chrome(options=options)
    browser.implicitly_wait(2)

    yield browser

    report = getattr(request.node, "rep_call", None)

    if report and report.failed:
        SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)

        filename = re.sub(r"[^a-zA-Z0-9_-]", "_", request.node.name)
        browser.save_screenshot(
            str(SCREENSHOT_DIR / f"{filename}.png")
        )

    browser.quit()


@pytest.fixture
def wait(driver):
    return WebDriverWait(driver, 10)


@pytest.fixture
def open_home(driver):
    driver.get(BASE_URL)
    return driver


def login(driver, wait):
    """Log in using the configured customer test account."""
    if not TEST_EMAIL or not TEST_PASSWORD:
        pytest.skip("Set SHOPNEXA_TEST_EMAIL and SHOPNEXA_TEST_PASSWORD first.")

    driver.get(f"{BASE_URL}/login")

    wait.until(
        EC.visibility_of_element_located((By.CSS_SELECTOR, 'input[type="email"]'))
    ).send_keys(TEST_EMAIL)

    driver.find_element(
        By.CSS_SELECTOR, 'input[type="password"]'
    ).send_keys(TEST_PASSWORD)

    driver.find_element(
        By.XPATH, "//button[contains(., 'Sign in')]"
    ).click()

    wait.until(lambda d: "/login" not in d.current_url)


# --------------------------------------------------
# LOGIN TEST CASES
# --------------------------------------------------

def test_login_page_loads(driver):
    driver.get(f"{BASE_URL}/login")
    assert "login" in driver.current_url.lower()


def test_login_required_fields(driver):
    driver.get(f"{BASE_URL}/login")

    email = driver.find_element(By.CSS_SELECTOR, 'input[type="email"]')
    password = driver.find_element(By.CSS_SELECTOR, 'input[type="password"]')

    assert email.get_attribute("required") is not None
    assert password.get_attribute("required") is not None


def test_login_invalid_credentials(driver, wait):
    driver.get(f"{BASE_URL}/login")

    driver.find_element(
        By.CSS_SELECTOR, 'input[type="email"]'
    ).send_keys("invalid-user@example.com")

    driver.find_element(
        By.CSS_SELECTOR, 'input[type="password"]'
    ).send_keys("WrongPassword123!")

    driver.find_element(
        By.XPATH, "//button[contains(., 'Sign in')]"
    ).click()

    wait.until(
        EC.visibility_of_element_located(
            (By.XPATH, "//*[contains(., 'Invalid') or contains(., 'failed') or contains(., 'incorrect')]")
        )
    )


def test_login_valid_customer(driver, wait):
    login(driver, wait)
    assert "/login" not in driver.current_url


# --------------------------------------------------
# PRODUCT TEST CASES
# --------------------------------------------------

def test_products_page_loads(driver):
    driver.get(BASE_URL)
    assert driver.current_url.startswith(BASE_URL)


def test_products_are_displayed(driver, wait):
    driver.get(BASE_URL)

    products = wait.until(
        EC.presence_of_all_elements_located(
            (By.CSS_SELECTOR, "article.product-card")
        )
    )

    assert len(products) > 0


def test_product_search(driver, wait):
    driver.get(BASE_URL)

    search = wait.until(
        EC.visibility_of_element_located(
            (By.CSS_SELECTOR, 'input[type="search"]')
        )
    )

    search.send_keys("MacBook")
    search.send_keys(Keys.ENTER)

    wait.until(
        lambda d: "MacBook" in d.find_element(
            By.TAG_NAME, "body"
        ).text
    )

    assert "MacBook" in driver.find_element(By.TAG_NAME, "body").text


def test_product_sort_options(driver):
    driver.get(BASE_URL)

    sort_controls = driver.find_elements(By.TAG_NAME, "select")

    assert len(sort_controls) > 0

    sort = Select(sort_controls[0])
    options = [option.text.lower() for option in sort.options]

    assert any("price" in option or "newest" in option for option in options)


# --------------------------------------------------
# CART TEST CASES
# --------------------------------------------------

def test_empty_cart_message(driver, wait):
    driver.get(f"{BASE_URL}/cart")

    wait.until(
        EC.visibility_of_element_located(
            (By.XPATH, "//*[contains(., 'Your cart is empty')]")
        )
    )


def test_add_product_to_cart(driver, wait):
    driver.get(BASE_URL)

    add_button = wait.until(
        EC.element_to_be_clickable(
            (By.XPATH, "//button[contains(., 'Add to cart')]")
        )
    )

    add_button.click()
    driver.get(f"{BASE_URL}/cart")

    wait.until(
        EC.visibility_of_element_located(
            (By.XPATH, "//*[contains(., 'Your cart')]")
        )
    )

    assert "Your cart is empty" not in driver.find_element(
        By.TAG_NAME, "body"
    ).text


def test_remove_product_from_cart(driver, wait):
    driver.get(BASE_URL)

    wait.until(
        EC.element_to_be_clickable(
            (By.XPATH, "//button[contains(., 'Add to cart')]")
        )
    ).click()

    driver.get(f"{BASE_URL}/cart")

    remove_button = wait.until(
        EC.element_to_be_clickable(
            (By.XPATH, "//button[contains(., 'Remove')]")
        )
    )

    remove_button.click()

    wait.until(
        EC.visibility_of_element_located(
            (By.XPATH, "//*[contains(., 'Your cart is empty')]")
        )
    )


# --------------------------------------------------
# CHECKOUT TEST CASES
# --------------------------------------------------

def test_guest_checkout_redirects_to_login(driver, wait):
    driver.get(f"{BASE_URL}/cart")

    checkout_buttons = driver.find_elements(
        By.XPATH,
        "//button[contains(., 'Sign in to check out')]"
    )

    if checkout_buttons:
        checkout_buttons[0].click()
    else:
        driver.get(f"{BASE_URL}/checkout")

    wait.until(lambda d: "/login" in d.current_url)

    assert "/login" in driver.current_url


def test_authenticated_checkout_summary(driver, wait):
    login(driver, wait)

    driver.get(BASE_URL)

    wait.until(
        EC.element_to_be_clickable(
            (By.XPATH, "//button[contains(., 'Add to cart')]")
        )
    ).click()

    driver.get(f"{BASE_URL}/checkout")

    wait.until(
        EC.visibility_of_element_located(
            (By.XPATH, "//*[contains(., 'Checkout')]")
        )
    )

    page_text = driver.find_element(By.TAG_NAME, "body").text

    assert "Checkout" in page_text
    assert "Razorpay test mode" in page_text
    assert "Place order and pay" in page_text

