import argparse
import os
import time
from appium import webdriver
from appium.options.android import UiAutomator2Options
from selenium.webdriver.support.ui import WebDriverWait

SCREENSHOT_FOLDER = 'screenshots'

if not os.path.exists(SCREENSHOT_FOLDER):
    os.makedirs(SCREENSHOT_FOLDER)

parser = argparse.ArgumentParser(description='Appium setup for Android automation.')
parser.add_argument('--app_package', type=str, required=True, help='The app package name.')
parser.add_argument('--app_activity', type=str, required=True, help='The app activity name.')
args = parser.parse_args()

options = UiAutomator2Options()
options.platform_name = 'Android'
options.automation_name = 'UiAutomator2'
options.device_name = 'Android Device'
options.app_package = args.app_package
options.app_activity = args.app_activity
options.no_reset = True

driver = webdriver.Remote('http://localhost:4723', options=options)

APP_PACKAGE = args.app_package

try:
    WebDriverWait(driver, 60).until(lambda d: d.current_package == APP_PACKAGE)

    if driver.current_package == APP_PACKAGE:
        timestamp = time.strftime("%Y%m%d-%H%M%S")
        filename = f"screenshot_{timestamp}.png"
        filepath = os.path.join(SCREENSHOT_FOLDER, filename)
        driver.save_screenshot(filepath)

finally:
    driver.quit()