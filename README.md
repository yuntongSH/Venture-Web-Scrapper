# Venture Web Scraper

A collection of Python web scrapers for extracting company/exhibitor information from venture and sustainability event websites.

## Scripts

### 1. `scrape_world_impact_summit_partners.py`

Scrapes partner/exhibitor data from the [World Impact Summit](https://www.worldimpactsummit-event.com/fr/partners) website.

**Features:**
- Extracts company data from the inwink platform's LokiJS in-memory database
- Filters incomplete entries (keeps only companies with name, sector, and description)
- Formats sector names to readable French text
- Converts country codes to full country names
- Cleans descriptions (removes newlines, emojis, extra whitespace)

**Output columns:**
| Column | Description |
|--------|-------------|
| `company_name` | Company name |
| `sector` | Business sector(s) in French |
| `description` | Company description |
| `country` | Country (e.g., France, Belgique) |
| `creation_year` | Year founded |
| `num_employees` | Number of employees |

**Output file:** `world_impact_summit_partners.csv`

---

### 2. `hyvolution_scraper.py`

Scrapes exhibitor data from the [Hyvolution Paris](https://paris.hyvolution.com/fr/liste-exposants) hydrogen event website.

**Features:**
- Navigates through paginated exhibitor list
- Extracts company names, descriptions, activities, and themes
- Handles JavaScript-rendered content with Selenium

**Output columns:**
| Column | Description |
|--------|-------------|
| `company_name` | Company name |
| `description` | Company description |
| `activities` | Business activities |
| `themes` | Related themes |

**Output file:** `hyvolution_exhibitors.csv`

---

## Requirements

```bash
pip install selenium webdriver-manager
```

## Usage

```bash
# Scrape World Impact Summit partners
python scrape_world_impact_summit_partners.py

# Scrape Hyvolution exhibitors
python hyvolution_scraper.py
```

## Notes

- Both scripts use Selenium with Chrome in headless mode
- Internet connection required
- Scripts may need updates if website structures change
