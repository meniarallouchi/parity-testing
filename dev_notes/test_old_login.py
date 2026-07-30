import argparse
import sys
import time

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.edge.options import Options
from selenium.webdriver.edge.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.microsoft import EdgeChromiumDriverManager


def login(driver,url,username,password):
#returns true if it looks like login worked

    print(f"opening {url}")
    driver.get(url)

    wait= WebDriverWait(driver,3)     #wait up to 3 seconds for things to appear

    username_field= wait.until(EC.presence_of_element_located((By.ID,"loginid")))
    username_field.clear()
    username_field.send_keys(username)

    password_field= driver.find_element(By.ID,"password")
    password_field.clear()
    password_field.send_keys(password)

    login_button= driver.find_element(By.CSS_SELECTOR,".hrportal-self-submit-center")
    login_button.click()

    time.sleep(3)     #give the page a moment to load after login

    still_has_login_field= len(driver.find_elements(By.ID,"loginid"))>0      #simple check

    return not still_has_login_field


def main():
    parser= argparse.ArgumentParser(description="test automatic login on the old site.")
    parser.add_argument("--url", required=True,help="login page URL")
    parser.add_argument("--username", required=True,help="your username")
    parser.add_argument("--password", required=True,help="your password")
    args= parser.parse_args()

    options= Options()
    #not headless for testing
    options.add_argument("--window-size=1920,1080")

    service= Service(EdgeChromiumDriverManager().install())
    driver= webdriver.Edge(service=service, options=options)

    try:
        success= login(driver,args.url,args.username,args.password)
        if success:
            print("\nlogin looks successful")
        else:
            print("\nlogin failed")

        input("\npress enter in the terminal to close the browser")

    finally:
        driver.quit()


if __name__ == "__main__":
    main()
