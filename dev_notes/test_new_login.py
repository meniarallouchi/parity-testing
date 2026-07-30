import argparse
import time

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.edge.options import Options
from selenium.webdriver.edge.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.microsoft import EdgeChromiumDriverManager


pierce_script= """
function pierceQuery(selector,root){
    root= root||document;
    let found= root.querySelector(selector);
    if(found) return found;
    let all= root.querySelectorAll('*');
    for(const el of all){
        if(el.shadowRoot){
            let result= pierceQuery(selector,el.shadowRoot);
            if(result) return result;
        }
    }
    return null;
}
return pierceQuery(arguments[0]);
"""


def login(driver,url,username,password):
#username/password/button are behind a shadow root (widget login) so we search through
#shadow boundaries with pierce_script instead of using normal find_element calls

    print(f"opening {url}")
    driver.get(url)

    wait= WebDriverWait(driver,15)

    wait.until(lambda d: d.execute_script(pierce_script,"#username") is not None)

    username_field= driver.execute_script(pierce_script,"#username")
    username_field.clear()
    username_field.send_keys(username)

    password_field= driver.execute_script(pierce_script,"#password")
    password_field.clear()
    password_field.send_keys(password)

    login_button= driver.execute_script(pierce_script,"foryou-button.shrs-button-login button[type='submit']")
    wait.until(lambda d: login_button.get_attribute("disabled") is None)
    login_button.click()

    time.sleep(3)

    return driver.execute_script(pierce_script,"#username") is None


def main():
    parser= argparse.ArgumentParser(description="test automatic login on the new  site")
    parser.add_argument("--url",required=True)
    parser.add_argument("--username",required=True)
    parser.add_argument("--password",required=True)
    args= parser.parse_args()

    options= Options()
    options.add_argument("--window-size=1920,1080")

    service= Service(EdgeChromiumDriverManager().install())
    driver= webdriver.Edge(service=service,options=options)

    try:
        success= login(driver,args.url,args.username,args.password)
        if success:
            print("login successful")
        else:
            print("login failed")

        input("\npress enter in the terminal to close the browser")

    finally:
        driver.quit()


if __name__ == "__main__":
    main()
