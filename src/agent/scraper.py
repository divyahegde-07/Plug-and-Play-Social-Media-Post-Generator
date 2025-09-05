import yaml
import os
import pandas as pd
from typing import Dict, Any, Tuple
from dotenv import load_dotenv
import requests
from bs4 import BeautifulSoup


def scrape_with_selenium(url: str) -> Dict[str, str]:
    """Extract article content using Selenium (handles JavaScript)"""
    try:
        from selenium import webdriver
        from selenium.webdriver.chrome.options import Options
        from selenium.webdriver.common.by import By
        from webdriver_manager.chrome import ChromeDriverManager
        from selenium.webdriver.chrome.service import Service
        from selenium.webdriver.support.ui import WebDriverWait
        from selenium.webdriver.support import expected_conditions as EC
        import time
        import re
        
        options = Options()
        options.add_argument('--headless')
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        
        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=options)
        driver.get(url)
        time.sleep(5)
        
        # Get page title and main headline
        page_title = driver.title
        
        # Try to find article headline specifically
        headline = ""
        headline_selectors = [
            "h1",
            ".headline", 
            ".article-title",
            ".post-title",
            "[class*='headline']",
            "[class*='title']"
        ]
        
        for selector in headline_selectors:
            try:
                headline_element = driver.find_element(By.CSS_SELECTOR, selector)
                headline = headline_element.text.strip()
                if len(headline) > 10:
                    break
            except:
                continue
        
        # If no headline found, extract from page title and clean it
        if not headline:
            headline = page_title.replace(" | Capital X", "").strip()
            # Remove Capital X branding noise
            headline = headline.replace("Capital Ideas™", "").strip()
            headline = headline.replace("Investment insights from Capital X", "").strip()
            # Clean up any remaining separators
            headline = headline.replace(" - ", "").replace(" | ", "").strip()
        
        # Try to find article content with specific selectors
        content = ""
        article_selectors = [
            "article",
            "[class*='article-content']",
            "[class*='post-content']", 
            "[class*='content-body']",
            "[class*='article-body']",
            "main article",
            ".article",
            "#article"
        ]
        
        for selector in article_selectors:
            try:
                element = driver.find_element(By.CSS_SELECTOR, selector)
                # Remove disclaimer sections before getting text
                disclaimers = element.find_elements(By.CSS_SELECTOR, ".cmp-contentfragment--insights__disclosures")
                for disclaimer in disclaimers:
                    driver.execute_script("arguments[0].remove();", disclaimer)
                
                content = element.text
                if len(content) > 200:
                    break
            except:
                continue
        
        # Fallback: get headers and paragraphs if no article found
        if not content or len(content) < 200:
            headers = driver.find_elements(By.CSS_SELECTOR, "h1, h2, h3, h4, .question, [class*='question']")
            paragraphs = driver.find_elements(By.TAG_NAME, "p")
            
            # Stop phrases to end scraping immediately
            stop_phrases = [
                "Investing outside the United States involves risks",
                "Indexes are unmanaged and, therefore, have no expenses",
                "RELATED INSIGHTS",
                "Learn more about",
                "To read the full article, join Capital Ideas Pro",
                "United StatesU.S. EquitiesInflationTechnology & Innovation",
                "The Russell 1000 Growth Index measures",
                "The Russell 1000 Value Index measures"
            ]
            
            all_elements = []
            for element in headers + paragraphs:
                element_text = element.text.strip()
                
                # Stop scraping if we hit any stop phrases
                should_stop = False
                for stop_phrase in stop_phrases:
                    if stop_phrase.upper() in element_text.upper():
                        should_stop = True
                        break
                
                if should_stop:
                    break
                    
                if len(element_text) > 10:
                    all_elements.append({
                        'text': element_text,
                        'tag': element.tag_name,
                        'location': element.location['y']
                    })
            
            all_elements.sort(key=lambda x: x['location'])
            content = '\n'.join([elem['text'] for elem in all_elements if len(elem['text']) > 30])
        
        # Clean up the content
        content = clean_article_content(content)
        
        # Combine headline and content
        final_content = f"{headline}\n\n{content}" if headline else content
        
        driver.quit()
        
        return {
            "title": page_title,
            "headline": headline,
            "content": final_content,
            "status": "success"
        }
        
    except Exception as e:
        return {
            "title": "",
            "headline": "",
            "content": "",
            "status": f"error: {str(e)}"
        }


def clean_article_content(content: str) -> str:
    """Remove noise like disclosures, navigation, and irrelevant content"""
    import re
    
    # Fix encoding issues first
    content = fix_text_encoding(content)
    
    # Split into paragraphs
    paragraphs = content.split('\n')
    
    # Stop words that indicate end of main article content
    stop_phrases = [
        "Investing outside the United States involves risks, such as currency fluctuations, periods of illiquidity and price volatility, as more fully described in the prospectus",
        "Indexes are unmanaged and, therefore, have no expenses. Investors cannot invest directly in an index.",
        "RELATED INSIGHTS",
        "Learn more about",
        "To read the full article, join Capital Ideas Pro"
    ]
    
    # Find where to stop reading
    stop_index = len(paragraphs)
    for i, para in enumerate(paragraphs):
        for stop_phrase in stop_phrases:
            if stop_phrase.upper() in para.upper():
                print(f"DEBUG: Found stop phrase '{stop_phrase}' at paragraph {i}: {para[:100]}...")
                stop_index = i
                break
        if stop_index < len(paragraphs):
            break
    
    print(f"Stopping at paragraph {stop_index} out of {len(paragraphs)} total paragraphs")
    
    # Only process paragraphs before the stop point
    paragraphs = paragraphs[:stop_index]
    
    # Filter out noise paragraphs
    noise_patterns = [
        r'.*cookie.*policy.*',
        r'.*terms.*conditions.*',
        r'.*privacy.*policy.*',
        r'.*disclosure.*',
        r'.*disclaimer.*',
        r'.*©.*rights.*reserved.*',
        r'.*subscribe.*newsletter.*',
        r'.*follow.*us.*',
        r'.*share.*this.*article.*',
        r'.*skip.*content.*',
        r'.*enable.*accessibility.*',
        r'.*menu.*',
        r'.*navigation.*',
        r'.*footer.*',
        r'.*header.*',
        r'^[A-Z\s]{10,}$',  # All caps text (likely headings/navigation)
        r'^\d+\s*$',  # Just numbers
        r'^[^\w\s]*$',  # Only special characters
        # Capital X specific noise patterns
        r'.*Capital Ideas™.*',
        r'.*Investment insights from Capital X.*',
        # Financial disclaimer patterns
        r'.*involve.*risks.*currency.*fluctuations.*',
        r'.*Small-company stocks entail additional risks.*',
        r'.*periods of illiquidity and price volatility.*',
        r'.*cannot invest directly in an index.*',
        r'.*Russell \d+ \w+ Index.*',
        r'.*measures the.*segment of.*equity universe.*',
        # Short navigation-like text
        r'^[A-Z][a-zA-Z\s&]{5,30}$',  # Short title-case text like "United StatesU.S. EquitiesInflationTechnology"
    ]
    
    clean_paragraphs = []
    for para in paragraphs:
        para = para.strip()
        if len(para) < 30:  # Skip very short paragraphs
            continue
            
        # Check if paragraph matches noise patterns
        is_noise = False
        for pattern in noise_patterns:
            if re.search(pattern, para, re.IGNORECASE):
                is_noise = True
                break
        
        if not is_noise:
            clean_paragraphs.append(para)
    
    return '\n'.join(clean_paragraphs)


def fix_text_encoding(text: str) -> str:
    """Fix common encoding issues in scraped text"""
    import re
    
    if not text:
        return text
    
    # Common encoding fixes
    encoding_fixes = {
        # Smart quotes and apostrophes
        '‚Äô': "'",  # Mangled apostrophe
        '‚Äú': '"',  # Mangled opening quote
        '‚Äù': '"',  # Mangled closing quote
        'â€™': "'",  # Another apostrophe encoding
        'â€œ': '"',  # Opening quote
        'â€': '"',   # Closing quote
        'â€¦': '...',  # Ellipsis
        'â€"': '-',   # Em dash
        'â€"': '--',  # En dash
        # Other common issues
        'Â ': ' ',    # Non-breaking space
        'Â': '',      # Stray Â character
        'â€¢': '•',   # Bullet point
        'â„¢': '™',   # Trademark
        'Â®': '®',    # Registered trademark
    }
    
    # Apply fixes
    for bad_encoding, correct_char in encoding_fixes.items():
        text = text.replace(bad_encoding, correct_char)
    
    # Additional cleanup
    text = re.sub(r'â€[^\s]{1,3}', '', text)  # Remove other â€ combinations
    text = re.sub(r'Â[^\s]', '', text)        # Remove other  combinations
    text = re.sub(r'\s+', ' ', text)          # Normalize whitespace
    
    return text.strip()
