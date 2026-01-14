"""
Hyvolution Paris 2026 Exhibitors Scraper
Scrapes company names, descriptions, activities, and themes from the exhibitor list.
Output: CSV file with all company information.

Uses Selenium for JavaScript-rendered content.
"""

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, NoSuchElementException, StaleElementReferenceException
import csv
import time
import re
import html

# Base URLs
BASE_URL = "https://paris.hyvolution.com"
LIST_URL = "https://paris.hyvolution.com/fr/liste-exposants"


def setup_driver():
    """Set up Chrome driver with headless mode."""
    chrome_options = Options()
    chrome_options.add_argument("--headless=new")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--window-size=1920,1080")
    chrome_options.add_argument("--lang=fr-FR")
    chrome_options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
    
    driver = webdriver.Chrome(options=chrome_options)
    driver.implicitly_wait(5)
    return driver


def accept_cookies(driver):
    """Accept cookies popup if present."""
    try:
        # Look for cookie accept button
        accept_btn = WebDriverWait(driver, 5).until(
            EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'OK pour moi') or contains(text(), 'Accepter')]"))
        )
        accept_btn.click()
        time.sleep(1)
    except TimeoutException:
        pass  # No cookie popup


def scroll_page(driver):
    """Scroll the page to load all content."""
    last_height = driver.execute_script("return document.body.scrollHeight")
    
    while True:
        # Scroll down
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(1)
        
        # Calculate new scroll height
        new_height = driver.execute_script("return document.body.scrollHeight")
        if new_height == last_height:
            break
        last_height = new_height
    
    # Scroll back to top
    driver.execute_script("window.scrollTo(0, 0);")
    time.sleep(0.5)


def get_exhibitor_links_from_page(driver, page_num, country="France"):
    """Get all exhibitor links from a single page."""
    url = f'{LIST_URL}?view_mode=grid&filters=%7B%22nomenclatures%22%3A%7B%7D%2C%22categories%22%3A%5B%5D%2C%22country%22%3A%22{country}%22%2C%22tag%22%3Anull%2C%22search%22%3A%22%22%7D&page={page_num}'
    
    driver.get(url)
    time.sleep(4)  # Wait for JavaScript to load
    
    # Accept cookies on first page
    if page_num == 1:
        accept_cookies(driver)
        time.sleep(1)
    
    # Scroll to load all content
    scroll_page(driver)
    
    # Wait for exhibitor cards to load - look for h3 elements
    try:
        WebDriverWait(driver, 15).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "h3"))
        )
    except TimeoutException:
        print(f"    Timeout waiting for page {page_num}")
        return []
    
    # Get page source and parse with regex
    page_source = driver.page_source
    links = []
    
    # Find all exhibitor links with their company names
    # Pattern: href="/fr/liste-exposants/company-slug-id" ... <h3>COMPANY NAME</h3>
    pattern = r'<a[^>]*href="(/fr/liste-exposants/[^"?]+)"[^>]*>.*?<h3[^>]*>([^<]+)</h3>'
    matches = re.findall(pattern, page_source, re.DOTALL)
    
    for href, company_name in matches:
        full_url = BASE_URL + href
        company_name = html.unescape(company_name.strip())
        if company_name and full_url not in [l[1] for l in links]:
            links.append((company_name, full_url))
    
    # Alternative method: look for h3 elements with company names
    if len(links) < 5:  # If we found very few, try another method
        h3_elements = driver.find_elements(By.TAG_NAME, 'h3')
        for h3 in h3_elements:
            try:
                company_name = h3.text.strip()
                if company_name and len(company_name) > 1:
                    # Find the parent link
                    parent = h3
                    for _ in range(5):  # Go up to 5 levels up
                        try:
                            parent = parent.find_element(By.XPATH, '..')
                            href = parent.get_attribute('href')
                            if href and '/fr/liste-exposants/' in href and 'view_mode' not in href:
                                if href not in [l[1] for l in links]:
                                    links.append((company_name, href))
                                break
                        except:
                            break
            except StaleElementReferenceException:
                continue
            except Exception:
                continue
    
    return links


def get_exhibitor_details(driver, url, company_name=None):
    """Get all details from an exhibitor's detail page."""
    try:
        driver.get(url)
        time.sleep(2)  # Wait for page to load
        
        # Get company name from the h1 tag if not provided
        if not company_name:
            try:
                h1 = WebDriverWait(driver, 10).until(
                    EC.presence_of_element_located((By.TAG_NAME, 'h1'))
                )
                company_name = h1.text.strip()
            except TimeoutException:
                company_name = "Unknown"
        
        # Clean company name from HTML entities
        company_name = html.unescape(company_name)
        
        # Get the body text for extraction
        body_text = ""
        try:
            body_text = driver.find_element(By.TAG_NAME, 'body').text
        except Exception:
            pass
        
        # Extract INFORMATIONS (company description)
        informations = ""
        try:
            # The description is usually between "INFORMATIONS" and "Activités"
            # Try to find by looking at the page structure
            
            # Pattern 1: Look for "INFORMATIONS" section
            info_match = re.search(
                r'INFORMATIONS\s*(.*?)\s*Activités',
                body_text,
                re.DOTALL
            )
            if info_match:
                informations = info_match.group(1).strip()
            
            # Pattern 2: If not found, try looking between premium text and Activités
            if not informations:
                info_match = re.search(
                    r'(?:Devenez visiteur premium|premium\.?\s*)\s*(.*?)\s*Activités',
                    body_text,
                    re.DOTALL | re.IGNORECASE
                )
                if info_match:
                    informations = info_match.group(1).strip()
            
            # Clean up the informations text
            if informations:
                # Remove common unwanted phrases
                unwanted = [
                    "L'accès à la prise de rendez-vous avec des exposants est réservé aux visiteurs ayant un badge Premium.",
                    "Prendre RDV avec l'exposant",
                    "Devenez visiteur premium",
                    "INFORMATIONS"
                ]
                for phrase in unwanted:
                    informations = informations.replace(phrase, "").strip()
                
                # Clean up extra whitespace
                informations = re.sub(r'\s+', ' ', informations).strip()
                
        except Exception as e:
            pass
        
        # Extract ACTIVITÉS
        activities = []
        try:
            match = re.search(r'Activités\s*(.*?)(?:Thématiques|SUIVEZ-NOUS|Prendre RDV|DOCUMENTS|PRODUITS|Item \d+ of|Paragraphes|$)', body_text, re.DOTALL)
            if match:
                activity_text = match.group(1).strip()
                # Split by bullet points or newlines
                activity_items = [item.strip() for item in re.split(r'[•\n]', activity_text) if item.strip()]
                # Filter for valid activities
                for a in activity_items:
                    a = a.strip()
                    if len(a) > 3 and not a.startswith('http') and a not in activities:
                        # Skip common false positives
                        if not any(skip in a.lower() for skip in ['badge', 'premium', 'rdv', 'swapcard']):
                            activities.append(a)
        except Exception:
            pass
        
        # Extract THÉMATIQUES
        thematiques = []
        try:
            match = re.search(r'Thématiques\s*(.*?)(?:SUIVEZ-NOUS|DOCUMENTS|PRODUITS|Item \d+ of|Paragraphes|$)', body_text, re.DOTALL)
            if match:
                theme_text = match.group(1).strip()
                # Split by bullet points or newlines
                theme_items = [item.strip() for item in re.split(r'[•\n]', theme_text) if item.strip()]
                # Filter for valid themes
                for t in theme_items:
                    t = t.strip()
                    if len(t) > 3 and not t.startswith('http') and t not in thematiques:
                        # Skip common false positives
                        if not any(skip in t.lower() for skip in ['badge', 'premium', 'rdv', 'swapcard', 'suivez']):
                            thematiques.append(t)
        except Exception:
            pass
        
        # Join lists with semicolons
        activities_str = "; ".join(activities) if activities else ""
        thematiques_str = "; ".join(thematiques) if thematiques else ""
        
        return {
            "company_name": company_name,
            "informations": informations,
            "activities": activities_str,
            "thematiques": thematiques_str,
            "url": url
        }
    
    except Exception as e:
        print(f"    Error fetching details for {url}: {e}")
        return {
            "company_name": company_name or "Unknown",
            "informations": "",
            "activities": "",
            "thematiques": "",
            "url": url
        }


def get_total_pages(driver):
    """Determine the total number of pages to scrape."""
    url = f'{LIST_URL}?view_mode=grid&filters=%7B%22nomenclatures%22%3A%7B%7D%2C%22categories%22%3A%5B%5D%2C%22country%22%3A%22France%22%2C%22tag%22%3Anull%2C%22search%22%3A%22%22%7D&page=1'
    
    driver.get(url)
    time.sleep(3)
    
    # Accept cookies
    accept_cookies(driver)
    time.sleep(1)
    
    # Look for "X résultats" text
    try:
        body_text = driver.find_element(By.TAG_NAME, 'body').text
        match = re.search(r'(\d+)\s*résultats?', body_text)
        if match:
            total_results = int(match.group(1))
            print(f"Total exhibitors found: {total_results}")
            # Typically ~24 items per page
            pages = (total_results // 24) + (1 if total_results % 24 else 0)
            return max(pages, 1)
    except Exception:
        pass
    
    # Default to 10 pages based on the 220 results we saw
    return 10


def main():
    """Main function to scrape all exhibitors and save to CSV."""
    print("=" * 60)
    print("Hyvolution Paris 2026 Exhibitors Scraper")
    print("=" * 60)
    
    # Set up the browser
    print("\nInitializing Chrome browser...")
    driver = setup_driver()
    
    try:
        # Get total pages
        total_pages = get_total_pages(driver)
        print(f"Total pages to scrape: {total_pages}")
        
        # Collect all exhibitor links
        all_exhibitors = []
        print("\nStep 1: Collecting exhibitor links...")
        
        for page in range(1, total_pages + 1):
            print(f"  Fetching page {page}/{total_pages}...")
            links = get_exhibitor_links_from_page(driver, page)
            print(f"    Found {len(links)} exhibitors on this page")
            all_exhibitors.extend(links)
        
        # Remove duplicates
        seen_urls = set()
        unique_exhibitors = []
        for name, url in all_exhibitors:
            if url not in seen_urls:
                seen_urls.add(url)
                unique_exhibitors.append((name, url))
        
        print(f"\nFound {len(unique_exhibitors)} unique exhibitors")
        
        if len(unique_exhibitors) == 0:
            print("\nNo exhibitors found. The website structure might have changed.")
            print("Please check the website manually and update the scraper accordingly.")
            return
        
        # Get details for each exhibitor
        print("\nStep 2: Fetching exhibitor details...")
        results = []
        
        for i, (name, url) in enumerate(unique_exhibitors, 1):
            print(f"  [{i}/{len(unique_exhibitors)}] {name or 'Unknown'}...")
            details = get_exhibitor_details(driver, url, name)
            results.append(details)
        
        # Save to CSV
        output_file = "hyvolution_exhibitors.csv"
        print(f"\nStep 3: Saving to {output_file}...")
        
        with open(output_file, 'w', newline='', encoding='utf-8-sig') as csvfile:
            fieldnames = ['Nom de l\'entreprise', 'Informations', 'Activités', 'Thématiques', 'URL']
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames, delimiter=';')
            
            writer.writeheader()
            for result in results:
                writer.writerow({
                    'Nom de l\'entreprise': result['company_name'],
                    'Informations': result['informations'],
                    'Activités': result['activities'],
                    'Thématiques': result['thematiques'],
                    'URL': result['url']
                })
        
        print(f"\n{'=' * 60}")
        print(f"DONE! Scraped {len(results)} exhibitors")
        print(f"Output saved to: {output_file}")
        print(f"{'=' * 60}")
    
    finally:
        driver.quit()
        print("\nBrowser closed.")


if __name__ == "__main__":
    main()
