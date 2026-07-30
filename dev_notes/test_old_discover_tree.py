import argparse
import time

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.edge.options import Options
from selenium.webdriver.edge.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.microsoft import EdgeChromiumDriverManager


def login(driver,url,username,password):
#same login as login_test.py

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


def get_name_and_link(li_element):
#every level uses the same pattern (div starting with hrsp_cont and containing .hrsp_partText)

    try:
        cont= li_element.find_element(By.CSS_SELECTOR,"div[class*='hrsp_cont']")
    except Exception:
        return "(unknown)",None

    try:
        text_el= cont.find_element(By.CSS_SELECTOR,".hrsp_partText")
        name= text_el.get_attribute("textContent").strip()
        link= text_el.get_attribute("href")
    except Exception:
        name,link= "(unknown)",None

    return name,link


def get_children(driver,li_element):

    ActionChains(driver).move_to_element(li_element).perform()
    time.sleep(0.4)

    try:
        child_ul= li_element.find_element(By.XPATH,"./ul[contains(@class,'hrsp_events')]")
    except Exception:
        return []

    child_lis= child_ul.find_elements(By.XPATH,"./li")
    results=[]
    for child_li in child_lis:
        name,link= get_name_and_link(child_li)
        children= get_children(driver,child_li)
        results.append({"name": name,"link": link,"children": children})

    return results


def print_tree(items,depth=0):

    for item in items:
        print("  "*depth+f"- {item['name']}"+(f"  ->  {item['link']}" if item['link'] else ""))
        print_tree(item["children"],depth+1)


def main():
    parser= argparse.ArgumentParser(description="test recursive menu discovery on one domain (paie)")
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

        domain_items= driver.find_elements(By.CSS_SELECTOR,"li.hrsp_domain")
        paie_li= None
        for item in domain_items:
            name,link= get_name_and_link(item)
            if name=="Paie":
                paie_li= item
                break

        if paie_li is None:
            print("could not find paie in the top level menu")
            return

        ActionChains(driver).move_to_element(paie_li).perform()
        time.sleep(1)

        children= get_children(driver,paie_li)
        print(f"\nfound {len(children)} direct children under paie\n")
        print("=== full tree under paie ===")
        print_tree(children)

        input("\npress enter in the terminal to close the browser")

    finally:
        driver.quit()


if __name__ == "__main__":
    main()
