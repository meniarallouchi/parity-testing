import argparse
import difflib
import os
from datetime import datetime

from selenium import webdriver
from selenium.webdriver.edge.options import Options
from selenium.webdriver.edge.service import Service
from webdriver_manager.microsoft import EdgeChromiumDriverManager

from old_site.old_site_scan import login as login_old,get_all_rows as get_all_rows_old
from new_site.new_site_scan import login as login_new,get_all_rows as get_all_rows_new


output_lines=[]

def log(text=""):
#prints like normal AND remembers the line so we can save it to a txt file at the end

    print(text)
    output_lines.append(text)


def build_tree(rows):
#turns a flat list of (domain,submenu,subsubmenu) tuples into a nested dict
#domain -> submenu -> list of subsubmenus

    tree={}
    for domain,submenu,subsubmenu in rows:
        tree.setdefault(domain,{})
        tree[domain].setdefault(submenu,[])
        if subsubmenu:
            tree[domain][submenu].append(subsubmenu)
    return tree


def fuzzy_match(name,candidates,threshold=0.6):
#finds the closest matching name in candidates (handles renames like "BI & Reporting" -> "Reporting")
#returns None if nothing is close enough

    matches= difflib.get_close_matches(name,candidates,n=1,cutoff=threshold)
    return matches[0] if matches else None


def compare_trees(old_tree,new_tree):
#walks the old tree AND the new tree, so we catch both:
#- things the old site has that the new site is missing
#- things the new site has that dont exist in the old site at all

    rows=[]
    old_domains= list(old_tree.keys())
    new_domains= list(new_tree.keys())

    matched_new_domains= set()
    matched_new_submenus= set()
    matched_new_subsubmenus= set()

    for domain in old_domains:
        matched_domain= fuzzy_match(domain,new_domains)

        if matched_domain is None:
            rows.append((domain,"","","missing domain in new site"))
            continue

        matched_new_domains.add(matched_domain)

        old_submenus= list(old_tree[domain].keys())
        new_submenus= list(new_tree[matched_domain].keys())

        for submenu in old_submenus:
            matched_submenu= fuzzy_match(submenu,new_submenus)

            if matched_submenu is None:
                rows.append((domain,submenu,"","missing submenu in new site"))
                continue

            matched_new_submenus.add((matched_domain,matched_submenu))

            old_subsubmenus= old_tree[domain][submenu]
            new_subsubmenus= new_tree[matched_domain][matched_submenu]

            if not old_subsubmenus:
                rows.append((domain,submenu,"","ok"))
                continue

            for subsubmenu in old_subsubmenus:
                found= fuzzy_match(subsubmenu,new_subsubmenus)
                if found:
                    matched_new_subsubmenus.add((matched_domain,matched_submenu,found))
                    status= "ok"
                else:
                    status= "missing sub-submenu in new site"
                rows.append((domain,submenu,subsubmenu,status))

    #second pass: anything in the new tree that was never matched above is new-site-only
    for domain2 in new_domains:
        if domain2 not in matched_new_domains:
            rows.append((domain2,"","","extra domain - only in new site"))
            continue

        for submenu2 in new_tree[domain2].keys():
            if (domain2,submenu2) not in matched_new_submenus:
                rows.append((domain2,submenu2,"","extra submenu - only in new site"))
                continue

            for subsubmenu2 in new_tree[domain2][submenu2]:
                if (domain2,submenu2,subsubmenu2) not in matched_new_subsubmenus:
                    rows.append((domain2,submenu2,subsubmenu2,"extra sub-submenu - only in new site"))

    return rows


def compare_tools(old_tools,new_tools):
#same idea as compare_trees but for the flat tools list - checks both directions

    rows=[]
    matched_new_tools= set()

    for name in old_tools:
        matched= fuzzy_match(name,new_tools)
        if matched:
            matched_new_tools.add(matched)
            status= "ok"
        else:
            status= "missing tool in new site"
        rows.append((name,status))

    for name2 in new_tools:
        if name2 not in matched_new_tools:
            rows.append((name2,"extra tool - only in new site"))

    return rows


def get_comment(status,domain,submenu,subsubmenu):
#turns a bare status code into a readable sentence for the comment column

    if status=="ok":
        return "matches on both sites"
    if status=="missing domain in new site":
        return f"'{domain}' was not found anywhere in the new site"
    if status=="missing submenu in new site":
        return f"'{submenu}' was not found under '{domain}' in the new site"
    if status=="missing sub-submenu in new site":
        return f"'{subsubmenu}' was not found under '{domain} > {submenu}' in the new site"
    if status=="extra domain - only in new site":
        return f"'{domain}' exists in the new site but not in the old site"
    if status=="extra submenu - only in new site":
        return f"'{submenu}' exists under '{domain}' in the new site but not in the old site"
    if status=="extra sub-submenu - only in new site":
        return f"'{subsubmenu}' exists under '{domain} > {submenu}' in the new site but not in the old site"
    return ""


def get_tool_comment(status,name):

    if status=="ok":
        return "matches on both sites"
    if status=="missing tool in new site":
        return f"'{name}' was not found in the new site's tools"
    if status=="extra tool - only in new site":
        return f"'{name}' exists in the new site's tools but not in the old site"
    return ""


def count_by_status(rows,status_index):
#counts how many rows fall into each status category

    counts={}
    for row in rows:
        status= row[status_index]
        counts[status]= counts.get(status,0)+1
    return counts


def print_site_summary(label,counts):

    log(f"=== {label} summary ===")
    log(f"domains: {counts['domains']}")
    log(f"tools: {counts['tools']}")
    log(f"submenu items: {counts['submenu_items']}")
    log(f"sub-submenu items: {counts['subsubmenu_items']}")
    log()


def print_comparison_summary(rows,tool_rows):

    total= len(rows)
    status_counts= count_by_status(rows,3)
    matching= status_counts.get("ok",0)

    log("=== comparison summary ===")
    log(f"total menu items checked (old + new combined): {total}")
    log(f"matching: {matching}")
    log(f"missing domains (in old, not in new): {status_counts.get('missing domain in new site',0)}")
    log(f"missing submenus (in old, not in new): {status_counts.get('missing submenu in new site',0)}")
    log(f"missing sub-submenus (in old, not in new): {status_counts.get('missing sub-submenu in new site',0)}")
    log(f"extra domains (in new, not in old): {status_counts.get('extra domain - only in new site',0)}")
    log(f"extra submenus (in new, not in old): {status_counts.get('extra submenu - only in new site',0)}")
    log(f"extra sub-submenus (in new, not in old): {status_counts.get('extra sub-submenu - only in new site',0)}")

    tool_status_counts= count_by_status(tool_rows,1)
    log()
    log(f"total tools checked (old + new combined): {len(tool_rows)}")
    log(f"matching tools: {tool_status_counts.get('ok',0)}")
    log(f"missing tools (in old, not in new): {tool_status_counts.get('missing tool in new site',0)}")
    log(f"extra tools (in new, not in old): {tool_status_counts.get('extra tool - only in new site',0)}")
    log()


def print_table(rows):
#narrower columns + a literal space between each field, so long text never collides

    log(f"{'domain':<30} {'submenu':<40} {'sub-submenu':<40} {'status':<40} {'comment'}")
    for domain,submenu,subsubmenu,status in rows:
        comment= get_comment(status,domain,submenu,subsubmenu)
        log(f"{domain:<30} {submenu:<40} {subsubmenu:<40} {status:<40} {comment}")


def print_tools_table(rows):

    log()
    log("=== tools comparison ===")
    log(f"{'tool':<35} {'status':<40} {'comment'}")
    for name,status in rows:
        comment= get_tool_comment(status,name)
        log(f"{name:<35} {status:<40} {comment}")


def get_downloads_folder():
    home= os.path.expanduser("~")
    downloads= os.path.join(home,"Downloads")
    if not os.path.exists(downloads):
        os.makedirs(downloads)
    return downloads


def save_output_to_file():
    downloads= get_downloads_folder()
    timestamp= datetime.now().strftime("%Y-%m-%d_%H-%M")
    output_path= os.path.join(downloads,f"parity_comparison_{timestamp}.txt")

    with open(output_path,"w",encoding="utf-8") as f:
        f.write("\n".join(output_lines))

    return output_path


def get_driver():
    options= Options()
    options.add_argument("--window-size=1920,1080")
    service= Service(EdgeChromiumDriverManager().install())
    return webdriver.Edge(service=service,options=options)


def main():
    parser= argparse.ArgumentParser(description="compare old site vs new site menus")
    parser.add_argument("--old-url",required=True)
    parser.add_argument("--old-username",required=True)
    parser.add_argument("--old-password",required=True)
    parser.add_argument("--new-url",required=True)
    parser.add_argument("--new-username",required=True)
    parser.add_argument("--new-password",required=True)
    args= parser.parse_args()

    print("running old site scan...")
    driver_old= get_driver()
    try:
        success= login_old(driver_old,args.old_url,args.old_username,args.old_password)
        if not success:
            print("old site login failed")
            return
        old_rows,old_tools,old_counts= get_all_rows_old(driver_old)
    finally:
        driver_old.quit()

    print("running new site scan...")
    driver_new= get_driver()
    try:
        success= login_new(driver_new,args.new_url,args.new_username,args.new_password)
        if not success:
            print("new site login failed")
            return
        new_rows,new_tools,new_counts= get_all_rows_new(driver_new)
    finally:
        driver_new.quit()

    log()
    print_site_summary("old site",old_counts)
    print_site_summary("new site",new_counts)

    old_tree= build_tree(old_rows)
    new_tree= build_tree(new_rows)

    rows= compare_trees(old_tree,new_tree)
    tool_rows= compare_tools(old_tools,new_tools)

    print_comparison_summary(rows,tool_rows)

    log("=== menu items ===")
    print_table(rows)

    print_tools_table(tool_rows)

    output_path= save_output_to_file()
    print(f"\ntxt file saved in the downloads folder: {output_path}")


if __name__ == "__main__":
    main()
