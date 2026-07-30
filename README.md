# Web Menu Parity Checker
Python CLI tool that logs into two versions of an internal web app (an old jQuery-based site and a new Angular-based site), scans their navigation menus, and compares them to flag anything missing, added, or renamed between the two versions. Built during my internship to help QA a site migration.

## Built With
- [Python 3](https://www.python.org/)
- [Selenium](https://www.selenium.dev/) - browser automation (login, clicking, reading page content)
- [webdriver-manager](https://pypi.org/project/webdriver-manager/) - automatic Edge driver management
- Microsoft Edge - via Selenium's native Chromium support
- `difflib` (Python standard library) - fuzzy matching to catch renamed items between versions

## Features
- Automatic login on both sites, including handling a Shadow DOM login form on the newer site
- Recursively scans menus, submenus, and sub-submenus on both sites
- Fuzzy-matches renamed items instead of requiring exact text matches
- Two-directional comparison: catches items missing in the new site AND items that only exist in the new site
- Separate comparison for standalone "tool" style menu items
- Prints a full summary + detailed comparison table to the terminal
- Automatically saves the same output as a timestamped `.txt` file to the Downloads folder

## Getting Started
### Prerequisites
- Python 3
- Microsoft Edge installed

Install the dependencies:
```
pip install -r requirements.txt
```

### Usage
1. Clone the repo
```
git clone https://github.com/meniarallouchi/parity-testing
```
2. Run the comparison
```
python compare_results.py --old-url <OLD_SITE_LOGIN_URL> --old-username <USERNAME> --old-password <PASSWORD> --new-url <NEW_SITE_LOGIN_URL> --new-username <USERNAME> --new-password <PASSWORD>
```
A Microsoft Edge window opens and runs through both sites automatically. When it finishes, the results print to the terminal and are also saved as a `.txt` file in your Downloads folder.

## Which sites this works on
This project is built specifically for two particular internal company sites and relies on their exact HTML structure (specific CSS classes, ids, and menu behavior). It is not a general-purpose tool for comparing arbitrary websites - pointing it at a different site would require re-inspecting that site's HTML and updating the selectors in `old_site_scan.py` / `new_site_scan.py` accordingly.

## Project Structure
| Folder/File | What it does |
|---|---|
| `old_site/old_site_scan.py` | Logs into and scans the old (jQuery) site's full menu |
| `new_site/new_site_scan.py` | Logs into and scans the new (Angular) site's menu |
| `compare_results.py` | Runs both scans, compares the results, prints + saves the report |

## Notes
- Login credentials are passed in as command line arguments only, never stored in the code
- Company-specific URLs, filenames, and any confidential data are intentionally excluded from this repo :)
