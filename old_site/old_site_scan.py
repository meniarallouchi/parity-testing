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
#returns true if it looks like login worked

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

        results.append({"name": name,"link": link,"type": "domain","element": item})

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

        results.append({"name": name,"link": link,"type": "tool","element": item})

    return results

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

    #try hovering up to 5 times in case the page hasnt caught up yet
    for attempt in range(5):
        try:
            #scroll it into view first - this is almost certainly why the hover was failing
            driver.execute_script("arguments[0].scrollIntoView({block:'center'});",li_element)
            ActionChains(driver).move_to_element(li_element).perform()
            break
        except Exception:
            time.sleep(0.5)
    else:
        #only runs if all 5 attempts failed - flag it instead of failing silently
        print(f"warning: could not hover this item after 5 tries")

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

def get_all_rows(driver):
#same scanning logic as main() but returns the data instead of printing it

    open_menu(driver)

    domains= get_domain_items(driver)
    tools= get_tool_items(driver)

    all_rows=[]
    submenu_count= 0
    subsubmenu_count= 0

    for d in domains:
        children= get_children(driver,d["element"])
        submenu_count+= len(children)
        for item in children:
            if item["children"]:
                for child in item["children"]:
                    subsubmenu_count+= 1
                    all_rows.append((d["name"],item["name"],child["name"]))
            else:
                all_rows.append((d["name"],item["name"],""))

    tool_names= [t["name"] for t in tools]

    counts= {
        "domains": len(domains),
        "tools": len(tools),
        "submenu_items": submenu_count,
        "subsubmenu_items": subsubmenu_count,
    }

    return all_rows,tool_names,counts

def main():
    parser= argparse.ArgumentParser(description="full menu scan - login, domains, tools, submenus, sub-submenus")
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

        domains= get_domain_items(driver)
        tools= get_tool_items(driver)

        all_rows=[]
        submenu_count= 0
        subsubmenu_count= 0

        for d in domains:
            children= get_children(driver,d["element"])
            submenu_count+= len(children)
            for item in children:
                if item["children"]:
                    for child in item["children"]:
                        subsubmenu_count+= 1
                        all_rows.append((d["name"],item["name"],child["name"]))
                else:
                    all_rows.append((d["name"],item["name"],""))

        print("=== summary ===")
        print(f"domains: {len(domains)}")
        print(f"tools: {len(tools)}")
        print(f"submenu items: {submenu_count}")
        print(f"sub-submenu items: {subsubmenu_count}\n")
        print("=== menu items ===")

        print(f"{'domain':<30}{'submenu':<40}{'sub-submenu':<40}")
        for row in all_rows:
            print(f"{row[0]:<25}{row[1]:<35}{row[2]:<35}")
        print()

        print(f"\n{'tools':<30}")
        for t in tools:
            print(f"{t['name']:<30}")

        input("\npress enter in the terminal to close the browser")

    finally:
        driver.quit()

if __name__ == "__main__":
    main()
