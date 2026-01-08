import os
import time
import hashlib
import argparse
from appium import webdriver
from appium.options.android import UiAutomator2Options
from selenium.webdriver.support.ui import WebDriverWait

parser = argparse.ArgumentParser(description='Appium setup for Android automation.')
parser.add_argument('app_package', type=str, help='The app package name.')
parser.add_argument('app_activity', type=str, help='The app activity name.')
args = parser.parse_args()

APP_PACKAGE = args.app_package
APP_ACTIVITY = args.app_activity
SCREENSHOT_FOLDER = 'screenshots'

if not os.path.exists(SCREENSHOT_FOLDER):
    os.makedirs(SCREENSHOT_FOLDER)

options = UiAutomator2Options()
options.platform_name = 'Android'
options.automation_name = 'UiAutomator2'
options.device_name = 'Android Device'
options.app_package = APP_PACKAGE
options.app_activity = APP_ACTIVITY
options.no_reset = True
options.new_command_timeout = 3600

driver = webdriver.Remote('http://localhost:4723', options=options)

seen_hashes = set()

try:
    WebDriverWait(driver, 60).until(lambda d: d.current_package == APP_PACKAGE)
    print("Monitoring started. Ctrl + C to exit.")

    while True:
        try:
            current_package = driver.current_package
            
            if current_package != APP_PACKAGE:
                time.sleep(1)
                continue

            current_source = driver.page_source
            current_hash = hashlib.md5(current_source.encode('utf-8')).hexdigest()

            if current_hash not in seen_hashes:
                timestamp = time.strftime("%Y%m%d-%H%M%S")
                filename = f"screenshot_{timestamp}.png"
                filepath = os.path.join(SCREENSHOT_FOLDER, filename)
                
                driver.save_screenshot(filepath)
                seen_hashes.add(current_hash)
            
            time.sleep(1)

        except Exception:
            break

except KeyboardInterrupt:
    print("\nStopping...")

finally:
    driver.quit()