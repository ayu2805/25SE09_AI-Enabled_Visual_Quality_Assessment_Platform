from appium import webdriver
from appium.options.android import UiAutomator2Options

options = UiAutomator2Options()
options.platform_name = 'Android'
options.automation_name = 'UiAutomator2'
options.device_name = 'Android Device'
options.app_package = 'com.android.settings'
options.app_activity = '.Settings'
options.no_reset = True

driver = webdriver.Remote('http://localhost:4723', options=options)

driver.save_screenshot('screenshot.png')

driver.quit()