"""LoreLab Selenium tests (Section D). Six browser tests against the running 3-tier app.

Run (Windows Command Prompt):
    python -m pip install selenium
    set LORELAB_URL=http://localhost:30080        (Kubernetes)   or   http://localhost:8080   (Docker Compose)
    python test_lorelab_selenium.py

Each test also saves a screenshot in selenium/screenshots/ for the report.
Set HEADLESS=0 to watch the browser.
"""
import os
import time
import unittest
from pathlib import Path

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

BASE_URL = os.environ.get("LORELAB_URL", "http://localhost:8080").rstrip("/")
SHOTS = Path(__file__).with_name("screenshots")
STAMP = str(int(time.time()))


class LoreLabSeleniumTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        options = webdriver.ChromeOptions()
        if os.environ.get("HEADLESS", "1") != "0":
            options.add_argument("--headless=new")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--window-size=1366,900")
        if os.environ.get("CHROME_BIN"):
            options.binary_location = os.environ["CHROME_BIN"]
        cls.driver = webdriver.Chrome(options=options)
        cls.wait = WebDriverWait(cls.driver, 20)
        SHOTS.mkdir(exist_ok=True)

    @classmethod
    def tearDownClass(cls):
        cls.driver.quit()

    def click(self, by, value):
        """Scroll the element to the middle of the window first (the page uses smooth scrolling), then click it."""
        el = self.wait.until(EC.presence_of_element_located((by, value)))
        self.driver.execute_script("arguments[0].scrollIntoView({block: 'center', behavior: 'instant'});", el)
        self.wait.until(EC.element_to_be_clickable((by, value))).click()

    def shot(self, name):
        self.driver.save_screenshot(str(SHOTS / f"{name}.png"))

    def open_home(self):
        self.driver.get(BASE_URL + "/")
        self.wait.until(EC.title_contains("LoreLab"))

    def create_world(self, name):
        self.open_home()
        d = self.driver
        d.find_element(By.ID, "world-name").send_keys(name)
        d.find_element(By.ID, "world-description").send_keys("A moonlit realm created by the Selenium test.")
        self.click(By.ID, "create-world-button")
        self.wait.until(EC.text_to_be_present_in_element((By.ID, "world-title"), name))

    # 1. Verify the home page loads
    def test_1_homepage_loads(self):
        self.open_home()
        self.assertIn("Every universe", self.driver.page_source)
        self.assertTrue(self.driver.find_element(By.ID, "world-form").is_displayed())
        self.shot("1_homepage")

    # 2. Check frontend -> backend -> database (the status line comes from GET /api/health)
    def test_2_frontend_reaches_backend_and_database(self):
        self.open_home()
        self.wait.until(EC.text_to_be_present_in_element((By.ID, "api-status"), "DATABASE CONNECTED"))
        self.driver.get(BASE_URL + "/api/health")
        self.assertIn('"database":"connected"', self.driver.page_source.replace(" ", ""))
        self.shot("2_api_health")

    # 3. Validate form behaviour: an empty world form shows an error and creates nothing
    def test_3_empty_form_is_rejected(self):
        self.open_home()
        count_before = self.driver.find_element(By.ID, "world-count").text
        self.click(By.ID, "create-world-button")
        flash = self.wait.until(EC.visibility_of_element_located((By.ID, "flash-message")))
        self.assertIn("Please enter a world name and description", flash.text)
        self.assertIn("/", self.driver.current_url)
        self.assertEqual(self.driver.find_element(By.ID, "world-count").text, count_before)
        self.shot("3_form_validation")

    # 4. Create a world: the form saves it and opens its detail page
    def test_4_create_world(self):
        name = "Selenium Realm " + STAMP
        self.create_world(name)
        self.assertIn("world.html?id=", self.driver.current_url)
        self.assertIn("Your world has been created", self.driver.find_element(By.ID, "flash-area").text)
        self.shot("4_world_created")

    # 5. Add a character to a world
    def test_5_add_character(self):
        self.create_world("Character Realm " + STAMP)
        d = self.driver
        hero = "Test Guardian " + STAMP
        d.find_element(By.ID, "character-name").send_keys(hero)
        d.find_element(By.ID, "character-role").send_keys("Star Guardian")
        d.find_element(By.ID, "character-faction").send_keys("The Silver Order")
        d.find_element(By.ID, "character-ability").send_keys("Moonfire")
        d.find_element(By.ID, "character-description").send_keys("Created by Selenium.")
        self.click(By.ID, "add-character-button")
        self.wait.until(EC.text_to_be_present_in_element((By.ID, "character-list"), hero))
        self.assertEqual(d.find_element(By.ID, "character-count").text, "1 CHARACTERS")
        time.sleep(0.5)  # let the page finish scrolling to the new card
        self.shot("5_character_added")

    # 6. Navigation: the new world appears in the atlas, its card opens it, "All worlds" goes back
    def test_6_navigation(self):
        name = "Navigation Realm " + STAMP
        self.create_world(name)
        d = self.driver
        self.click(By.ID, "back-link")
        self.click(By.XPATH, f"//a[contains(@class,'world-card')][.//h3[text()='{name}']]")
        self.wait.until(EC.text_to_be_present_in_element((By.ID, "world-title"), name))
        self.shot("6_navigation")


if __name__ == "__main__":
    print(f"Testing LoreLab at {BASE_URL}")
    unittest.main(verbosity=2)
