import argparse
import time

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.edge.options import Options
from selenium.webdriver.edge.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.microsoft import EdgeChromiumDriverManager


def login(driver,url,username,password):
#same logic as login_test.py

    print(f"opening {url}")
    driver.get(url)

    wait= WebDriverWait(driver,3)

    username_field= wait.until(EC.presence_of_element_located((By.ID,"loginid")))
    username_field.clear()
    username_field.send_keys(username)

    password_field= driver.find_element(By.ID,"password")
    password_field.clear()
    password_field.send_keys(password)

    login_button= driver.find_element(By.CSS_SELECTOR,".hrportal-self-submit-center")
    login_button.click()

    time.sleep(3)

    return len(driver.find_elements(By.ID,"loginid"))==0


def open_menu(driver):
#clicks the menu button to reveal the top level items

    wait= WebDriverWait(driver,3)
    menu_toggle= wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR,".hrsp_root_label")))
    menu_toggle.click()
    time.sleep(1)


def get_domain_items(driver):

    domain_items= driver.find_elements(By.CSS_SELECTOR,"li.hrsp_domain")
    results=[]
    for item in domain_items:
        try:
            name_el= item.find_element(By.CSS_SELECTOR,"div.hrsp_partText")
            name= name_el.get_attribute("textContent").strip()
        except Exception:
            name= "(could not read name)"

        try:
            link_el= item.find_element(By.CSS_SELECTOR,"a.hrsp_partHome")
            link= link_el.get_attribute("href")
        except Exception:
            link= "(no link found)"

        results.append({"name": name,"link": link,"type": "domain"})

    return results


def get_tool_items(driver):
#reads the gray tool items

    tool_items= driver.find_elements(By.CSS_SELECTOR,"li.hrsp_tool")
    results=[]
    for item in tool_items:
        try:
            link_el= item.find_element(By.CSS_SELECTOR,"a.hrsp_partText")
            name= link_el.get_attribute("textContent").strip()
            link= link_el.get_attribute("href")
        except Exception:
            name= "(could not read name)"
            link= "(no link found)"

        results.append({"name": name,"link": link,"type": "tool"})

    return results


def get_top_level_items(driver):
#combines domain items and tool items into one list

    domains= get_domain_items(driver)
    tools= get_tool_items(driver)
    print(f"found {len(domains)} domain items and {len(tools)} tool items\n")
    return domains+tools


def main():
    parser= argparse.ArgumentParser(description="discover top-level menu items after login")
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
        if not success:
            print("login failed")
            return

        print("login successful\n")

        open_menu(driver)
        items= get_top_level_items(driver)

        print("=== top level menu items found ===")
        for i in items:
            print(f"- [{i['type']}] {i['name']}  ->  {i['link']}")

        input("\npress enter in the terminal to close the browser")

    finally:
        driver.quit()


if __name__ == "__main__":
    main()
