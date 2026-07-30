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


def open_menu(driver):
#clicks the burger button to reveal main menu list

    wait= WebDriverWait(driver,10)
    burger= wait.until(EC.element_to_be_clickable((By.ID,"burgerMenuButton")))
    burger.click()
    time.sleep(1)


def find_top_item_by_name(driver,name):

    items= driver.find_elements(By.CSS_SELECTOR,"#mainMenuList > li")
    for item in items:
        try:
            span= item.find_element(By.TAG_NAME,"span")
            if span.get_attribute("textContent").strip()==name:
                return item
        except Exception:
            continue
    return None


def get_name_and_link(li_element):
#submenu items: name is in button>span. leaf items: name is in a.link-with-icon>span

    try:
        button= li_element.find_element(By.XPATH,"./button")
        span= button.find_element(By.TAG_NAME,"span")
        return span.get_attribute("textContent").strip(),None
    except Exception:
        pass

    try:
        a_el= li_element.find_element(By.XPATH,"./a[contains(@class,'link-with-icon')]")
        span= a_el.find_element(By.TAG_NAME,"span")
        return span.get_attribute("textContent").strip(),None
    except Exception:
        pass

    return li_element.get_attribute("textContent").strip(),None


def get_children(driver,li_element):

    class_attr= li_element.get_attribute("class") or ""
    if "submenu" not in class_attr:
        return []

    try:
        button= li_element.find_element(By.XPATH,"./button")
        if button.get_attribute("aria-expanded")=="false":
            button.click()
            time.sleep(0.3)
    except Exception:
        return []

    try:
        child_ul= li_element.find_element(By.XPATH,"./ul")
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

    target= find_top_item_by_name(driver,"Gestion administrative/Paie")
    if target is None:
        return [],[],{"domains": 0,"tools": 0,"submenu_items": 0,"subsubmenu_items": 0}

    top_items= get_children(driver,target)

    domains= [item for item in top_items if item["children"]]
    tools= [item for item in top_items if not item["children"]]

    all_rows=[]
    submenu_count= 0
    subsubmenu_count= 0

    for d in domains:
        submenu_count+= len(d["children"])
        for item in d["children"]:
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
    parser= argparse.ArgumentParser(description="discover the gestion administrative/paie tree on the new site")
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

        print("note: only scraping Gestion administrative/Paie, not the other top level items\n")

        open_menu(driver)

        target= find_top_item_by_name(driver,"Gestion administrative/Paie")
        if target is None:
            print("could not find Gestion administrative/Paie in the top level menu")
            return

        top_items= get_children(driver,target)

        domains= [item for item in top_items if item["children"]]
        tools= [item for item in top_items if not item["children"]]

        all_rows=[]
        submenu_count= 0
        subsubmenu_count= 0

        for d in domains:
            submenu_count+= len(d["children"])
            for item in d["children"]:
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
        print(f"{'domain':<25}{'submenu':<35}{'sub-submenu':<35}")
        for row in all_rows:
            print(f"{row[0]:<25}{row[1]:<35}{row[2]:<35}")

        print(f"\n{'tools':<30}")
        for t in tools:
            print(f"{t['name']:<30}")

        input("\npress enter in the terminal to close the browser")

    finally:
        driver.quit()


if __name__ == "__main__":
    main()
