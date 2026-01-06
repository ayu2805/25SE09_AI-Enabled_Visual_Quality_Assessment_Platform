import argparse
from appium import webdriver
from appium.options.android import UiAutomator2Options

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

driver.save_screenshot('screenshot.png')

driver.quit()