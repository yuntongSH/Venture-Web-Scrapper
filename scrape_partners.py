"""
Web scraper for World Impact Summit partners
Extracts company information from the inwink platform and saves to CSV
Uses Selenium to access the LokiJS in-memory database
"""

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, NoSuchElementException, StaleElementReferenceException
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
import csv
import time
import ssl
import os

# Fix SSL issues
os.environ['WDM_SSL_VERIFY'] = '0'
ssl._create_default_https_context = ssl._create_unverified_context

# Configuration
BASE_URL = "https://www.worldimpactsummit-event.com"
PARTNERS_URL = f"{BASE_URL}/fr/partners"
OUTPUT_FILE = "world_impact_summit_partners.csv"

# Mapping for sector names (French readable format)
SECTOR_MAPPING = {
    'cleantech': 'Cleantech',
    'deeptech': 'Deeptech',
    'industrieverte': 'Industrie verte',
    'software': 'Software',
    'tech4good': 'Tech for Good',
    'consulting': 'Consulting',
    'transports': 'Transports',
    'energieetenr': 'Énergie et ENR',
    'recyclagedesdchets': 'Recyclage des déchets',
    'constructionhabitatetamnagementduterritoire': 'Construction, habitat et aménagement du territoire',
    'agriculture': 'Agriculture',
    'modeettextile': 'Mode et textile',
    'tourisme': 'Tourisme',
    'santetbien-tre': 'Santé et bien-être',
    'numrique': 'Numérique',
    'mdias': 'Médias',
    'formationetducation': 'Formation et éducation',
    'conomiesocialeetsolidaireess': 'Économie sociale et solidaire (ESS)',
    'traitementetgestiondeleau': 'Traitement et gestion de l\'eau',
    'finances': 'Finances',
    'fintech': 'Fintech',
    'servicesprofessionnelsscientifiquesettechniques': 'Services professionnels, scientifiques et techniques',
    'communicationetmarketing': 'Communication et marketing',
    'associationsetcollectifs': 'Associations et collectifs',
    'biendeconsommation': 'Bien de consommation',
    'distributionetretail': 'Distribution et retail',
    'commerces': 'Commerces',
    'htellerie': 'Hôtellerie',
    'restauration': 'Restauration',
    'packaging': 'Packaging',
    'artsspectaclesetloisirs': 'Arts, spectacles et loisirs',
    'recherchescientifiqueetuniversitaire': 'Recherche scientifique et universitaire',
    'administrationpublique': 'Administration publique',
    'acclrateuretincubateur': 'Accélérateur et incubateur',
    'biotechnologie': 'Biotechnologie',
    'oceantech': 'Oceantech',
    'aquatech': 'Aquatech',
    'aquaculture': 'Aquaculture',
    'pche': 'Pêche',
    'ports': 'Ports',
    'aronautique': 'Aéronautique',
    'robotique': 'Robotique',
    'drones': 'Drones',
    'assurances': 'Assurances',
    'insurtech': 'Insurtech',
    'edtech': 'Edtech',
    'lobbiesetsyndicats': 'Lobbies et syndicats',
    'agencemutilatrale': 'Agence multilatérale',
    'clustermaritimenergieautres': 'Cluster maritime, énergie et autres',
    'tous': 'Tous secteurs'
}

# Country code mapping
COUNTRY_MAPPING = {
    'fra': 'France', 'fr': 'France',
    'bel': 'Belgique', 'be': 'Belgique',
    'che': 'Suisse', 'ch': 'Suisse',
    'deu': 'Allemagne', 'de': 'Allemagne',
    'gbr': 'Royaume-Uni', 'gb': 'Royaume-Uni',
    'usa': 'États-Unis', 'us': 'États-Unis',
    'esp': 'Espagne', 'es': 'Espagne',
    'ita': 'Italie', 'it': 'Italie',
    'nld': 'Pays-Bas', 'nl': 'Pays-Bas',
    'prt': 'Portugal', 'pt': 'Portugal',
    'aut': 'Autriche', 'at': 'Autriche',
    'lux': 'Luxembourg', 'lu': 'Luxembourg',
    'can': 'Canada', 'ca': 'Canada',
    'mar': 'Maroc', 'ma': 'Maroc',
    'tun': 'Tunisie', 'tn': 'Tunisie'
}


def setup_driver():
    """Set up Chrome driver with options."""
    chrome_options = Options()
    chrome_options.add_argument("--headless=new")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--window-size=1920,1080")
    chrome_options.add_argument("--ignore-certificate-errors")
    chrome_options.add_argument("--disable-blink-features=AutomationControlled")
    chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
    chrome_options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36")
    
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=chrome_options)
    driver.set_page_load_timeout(60)
    driver.implicitly_wait(10)
    return driver


def format_sector(sector_value):
    """Format sector value to readable French text."""
    if not sector_value:
        return ''
    
    if isinstance(sector_value, list):
        formatted = []
        for s in sector_value:
            s_lower = s.lower().strip()
            if s_lower in SECTOR_MAPPING:
                formatted.append(SECTOR_MAPPING[s_lower])
            else:
                # Fallback: add spaces before capital letters and capitalize
                formatted.append(s)
        return ', '.join(formatted)
    
    return str(sector_value)


def format_country(country_code):
    """Convert country code to full country name."""
    if not country_code:
        return ''
    
    code_lower = country_code.lower().strip()
    return COUNTRY_MAPPING.get(code_lower, country_code)


def clean_description(text):
    """Clean description text by removing newlines and extra whitespace."""
    if not text:
        return ''
    
    # Replace newlines with spaces
    text = text.replace('\n', ' ').replace('\r', ' ')
    # Replace multiple spaces with single space
    import re
    text = re.sub(r'\s+', ' ', text)
    # Remove special characters like emojis bullets
    text = text.replace('👉', '').replace('🎯', '').replace('🧠', '').replace('🙋', '')
    text = text.replace('😩', '').replace('😊', '').replace('🙌', '').replace('🌱', '').replace('🌳', '')
    text = text.replace('￼', '').replace('\t', ' ')
    # Clean up bullet points
    text = re.sub(r'\s*•\s*', ' - ', text)
    # Trim and limit length (optional - keep first 500 chars)
    text = text.strip()
    return text


def extract_exhibitors(driver):
    """Extract all exhibitors from LokiJS in-memory database."""
    print(f"Loading partners page: {PARTNERS_URL}")
    driver.get(PARTNERS_URL)
    
    # Wait for page to fully load
    print("Waiting for page to load...")
    time.sleep(10)
    
    # Wait for partner links to appear
    try:
        WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "a[href*='/fr/partner/']"))
        )
        print("Partner links detected - page is loaded")
    except TimeoutException:
        print("Warning: Timeout waiting for partner links")
    
    # Additional wait for LokiJS database
    time.sleep(3)
    
    print("Extracting exhibitors from database...")
    
    # Access LokiJS data directly through JavaScript
    raw_exhibitors = driver.execute_script("""
        var exhCollection = window.inwinkEventContainer ? window.inwinkEventContainer.exh : null;
        if (!exhCollection || !exhCollection.data) {
            return { error: 'No data found in inwinkEventContainer.exh' };
        }
        
        return exhCollection.data.map(function(e) {
            // Handle description - might be an object with language keys
            var desc = e.description;
            if (desc && typeof desc === 'object') {
                desc = desc.fr || desc.en || Object.values(desc)[0] || '';
            }
            
            return {
                name: e.name || '',
                description: desc || '',
                sector: e.domainedactivit || [],
                country: e.pays || '',
                creation_year: e.annedecration || '',
                num_employees: e.nombredecollaborateurs || ''
            };
        });
    """)
    
    return raw_exhibitors


def main():
    """Main function to run the scraper."""
    print("=" * 60)
    print("World Impact Summit Partners Scraper")
    print("=" * 60)
    
    driver = setup_driver()
    
    try:
        # Extract all exhibitors
        exhibitors = extract_exhibitors(driver)
        
        if isinstance(exhibitors, dict) and 'error' in exhibitors:
            print(f"Error: {exhibitors['error']}")
            return
        
        if not exhibitors:
            print("No exhibitors found!")
            return
        
        print(f"\nFound {len(exhibitors)} exhibitors/partners!")
        
        # Process and format the data - only keep complete entries
        processed_data = []
        incomplete_count = 0
        
        for ex in exhibitors:
            entry = {
                'company_name': ex.get('name', '').strip(),
                'sector': format_sector(ex.get('sector', '')),
                'description': clean_description(ex.get('description', '')),
                'country': format_country(ex.get('country', '')),
                'creation_year': str(ex.get('creation_year', '')).strip(),
                'num_employees': str(ex.get('num_employees', '')).strip()
            }
            
            # Only keep entries with at least company_name, sector, and description
            # (some companies may not have year/employees but still have useful info)
            if entry['company_name'] and entry['sector'] and entry['description']:
                processed_data.append(entry)
            else:
                incomplete_count += 1
        
        print(f"\nFiltered out {incomplete_count} incomplete entries")
        
        # Show sample data
        print("\nSample data (first 5 entries):")
        for i, ex in enumerate(processed_data[:5], 1):
            print(f"\n  {i}. {ex['company_name']}")
            sector_display = ex['sector'][:60] + '...' if len(ex['sector']) > 60 else ex['sector']
            print(f"     Sector: {sector_display}")
            print(f"     Country: {ex['country']}")
            print(f"     Year: {ex['creation_year']}")
            print(f"     Employees: {ex['num_employees']}")
        
        # Save to CSV
        print(f"\nSaving to {OUTPUT_FILE}...")
        with open(OUTPUT_FILE, 'w', newline='', encoding='utf-8-sig') as f:
            writer = csv.DictWriter(f, fieldnames=[
                'company_name', 'sector', 'description',
                'country', 'creation_year', 'num_employees'
            ])
            writer.writeheader()
            writer.writerows(processed_data)
        
        print(f"\n{'=' * 60}")
        print(f"Successfully scraped {len(processed_data)} partners")
        print(f"Data saved to {OUTPUT_FILE}")
        print("=" * 60)
        
        # Print last 5 entries
        print("\nLast 5 entries:")
        for i, ex in enumerate(processed_data[-5:], len(processed_data)-4):
            print(f"  {i}. {ex['company_name']}")
        
    finally:
        driver.quit()
        print("\nBrowser closed.")


if __name__ == "__main__":
    main()
