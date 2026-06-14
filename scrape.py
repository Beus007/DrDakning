import csv
import re
import requests
from bs4 import BeautifulSoup
import time
from pathlib import Path

# File paths
URLS_FILE = Path(__file__).parent / "urls.txt"
OUTPUT_CSV = Path(__file__).parent / "scraped_data.csv"

def scrape_url(url):
    """Scrape a single URL and return list of extracted data."""
    try:
        # Add https:// if not present
        if not url.startswith("http"):
            url = f"https://{url}"
        
        print(f"Scraping: {url}")
        response = requests.get(url, timeout=30)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Find all divs with class="entity-wrapper public"
        entity_wrappers = soup.find_all('div', class_='entity-wrapper public')
        
        results = []
        
        for wrapper in entity_wrappers:
            # Extract Kommune (class="label")
            kommune_elem = wrapper.find(class_='label')
            kommune = kommune_elem.get_text(strip=True) if kommune_elem else ""
            
            # Extract Dato (class="send-date-stamp")
            dato_elem = wrapper.find(class_='send-date-stamp')
            dato = dato_elem.get_text(strip=True) if dato_elem else ""
            
            # Extract Rubrik (h3)
            rubrik_elem = wrapper.find('h3')
            rubrik = rubrik_elem.get_text(strip=True) if rubrik_elem else ""
            
            # Extract Underrubrik (class="content")
            # Merge multiple <p> tags and remove all line breaks
            underrubrik_elem = wrapper.find(class_='content')
            if underrubrik_elem:
                # Get all text content
                underrubrik = underrubrik_elem.get_text(separator=' ', strip=True)
                # Remove all line breaks and normalize whitespace
                underrubrik = re.sub(r'\s+', ' ', underrubrik)  # Replace all whitespace with single space
                underrubrik = underrubrik.strip()
            else:
                underrubrik = ""
            
            # Extract all segment-time elements
            segment_times = wrapper.find_all(class_='segment-time')
            times = [elem.get_text(strip=True) for elem in segment_times]
            
            # Create result dictionary
            result = {
                'Kommune': kommune,
                'Dato': dato,
                'Rubrik': rubrik,
                'Underrubrik': underrubrik
            }
            
            # Add time columns (time1, time2, time3, etc.)
            for idx, time_val in enumerate(times, start=1):
                result[f'time{idx}'] = time_val
            
            results.append(result)
        
        print(f"  Found {len(results)} entities")
        return results
        
    except requests.RequestException as e:
        print(f"  Error fetching {url}: {e}")
        return []
    except Exception as e:
        print(f"  Error processing {url}: {e}")
        return []

def main():
    """Main function to scrape all URLs and save to CSV."""
    # Read URLs from file
    with open(URLS_FILE, 'r', encoding='utf-8') as f:
        urls = [line.strip() for line in f if line.strip()]
    
    print(f"Found {len(urls)} URLs to scrape\n")
    
    # First pass: collect all results to determine max number of time columns
    all_results = []
    for i, url in enumerate(urls, 1):
        print(f"[{i}/{len(urls)}] ", end="")
        results = scrape_url(url)
        all_results.extend(results)
        # Small delay to be respectful to the server
        time.sleep(0.5)
    
    # Determine maximum number of time columns needed
    max_times = 0
    for result in all_results:
        # Count time columns in this result
        time_count = sum(1 for key in result.keys() if key.startswith('time'))
        max_times = max(max_times, time_count)
    
    # Build fieldnames with dynamic time columns
    fieldnames = ['Kommune', 'Dato', 'Rubrik', 'Underrubrik']
    for i in range(1, max_times + 1):
        fieldnames.append(f'time{i}')
    
    # Second pass: write all results to CSV
    with open(OUTPUT_CSV, 'w', newline='', encoding='utf-8') as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        
        # Write header
        writer.writeheader()
        
        # Write all results, ensuring all time columns are present
        for row in all_results:
            # Ensure all time columns exist in the row
            for i in range(1, max_times + 1):
                if f'time{i}' not in row:
                    row[f'time{i}'] = ""
            writer.writerow(row)
    
    print(f"\n\nScraping complete!")
    print(f"Total entities scraped: {len(all_results)}")
    print(f"Maximum time columns found: {max_times}")
    print(f"Results saved to: {OUTPUT_CSV}")

if __name__ == "__main__":
    main()

