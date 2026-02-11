"""
Phase 1 - Navigation and Rendering
Selenium WebDriver configuration and page navigation with pagination support.
"""

import logging
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from webdriver_manager.chrome import ChromeDriverManager
import time

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# Configuration section - Easy to update selectors and URLs
CONFIG = {
    "base_url": "https://www.myjobmag.com",
    "target_url": "https://www.myjobmag.com/jobs-by-field/information-technology",
    "job_listing_selector": "article.job-card",  # CSS selector for job listing containers
    "pagination_selector": "ul.pagination li a",  # CSS selector for pagination links
    "next_page_selector": "a.next",  # CSS selector for "Next" button
    "page_load_wait": 3,  # seconds to wait for page load
    "scroll_pause": 1,  # seconds to pause between scrolls
    "max_scrolls": 5,  # maximum scrolls to load dynamic content
    "timeout": 10,  # WebDriverWait timeout in seconds
}


class JobBrowser:
    """Handles Selenium WebDriver operations for job site navigation."""
    
    def __init__(self, headless=True):
        """
        Initialize the WebDriver with specified options.
        
        Args:
            headless: If True, runs browser in headless mode (no GUI)
        """
        self.driver = None
        self.headless = headless
        self.current_page = 1
        self.total_pages = 1
        
    def setup_driver(self):
        """
        Set up Chrome WebDriver with headless options.
        Returns configured WebDriver instance.
        """
        try:
            options = Options()
            
            if self.headless:
                options.add_argument("--headless=new")
            
            # Essential options for reliable operation
            options.add_argument("--no-sandbox")
            options.add_argument("--disable-dev-shm-usage")
            options.add_argument("--disable-gpu")
            options.add_argument("--window-size=1920,1080")
            options.add_argument("--disable-blink-features=AutomationControlled")
            
            # User agent to avoid detection
            options.add_argument(
                "--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            )
            
            # Experimental options
            options.add_experimental_option("excludeSwitches", ["enable-automation"])
            options.add_experimental_option("useAutomationExtension", False)
            
            # Use webdriver-manager for automatic driver installation
            service = Service(ChromeDriverManager().install())
            self.driver = webdriver.Chrome(service=service, options=options)
            
            # Execute script to avoid detection
            self.driver.execute_script(
                "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
            )
            
            logger.info("WebDriver initialized successfully")
            return self.driver
            
        except Exception as e:
            logger.error(f"Failed to initialize WebDriver: {e}")
            raise
    
    def navigate_to_page(self, url):
        """
        Navigate to the specified URL and wait for page load.
        
        Args:
            url: The URL to navigate to
        """
        try:
            logger.info(f"Navigating to: {url}")
            self.driver.get(url)
            
            # Wait for body element to be present
            WebDriverWait(self.driver, CONFIG["timeout"]).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )
            
            # Additional wait for dynamic content
            time.sleep(CONFIG["page_load_wait"])
            
            logger.info(f"Successfully loaded: {url}")
            
        except TimeoutException:
            logger.error(f"Timeout waiting for page to load: {url}")
            raise
        except Exception as e:
            logger.error(f"Error navigating to page: {e}")
            raise
    
    def scroll_to_load_content(self):
        """
        Scroll down the page to trigger lazy-loaded content.
        """
        try:
            for i in range(CONFIG["max_scrolls"]):
                # Scroll to bottom
                self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                time.sleep(CONFIG["scroll_pause"])
                
                # Try to find and click "Load More" button if exists
                try:
                    load_more = self.driver.find_element(
                        By.CSS_SELECTOR, "button.load-more, a.load-more, .load-more-jobs"
                    )
                    if load_more.is_displayed():
                        load_more.click()
                        time.sleep(CONFIG["scroll_pause"])
                        logger.info(f"Clicked load more button (scroll {i + 1})")
                except NoSuchElementException:
                    pass  # No load more button, continue scrolling
                    
        except Exception as e:
            logger.warning(f"Error during content scrolling: {e}")
    
    def get_page_source(self):
        """
        Get the current page source HTML.
        
        Returns:
            str: The HTML source of the current page
        """
        return self.driver.page_source
    
    def has_next_page(self):
        """
        Check if there is a next page available.
        
        Returns:
            bool: True if next page exists, False otherwise
        """
        try:
            next_button = self.driver.find_element(
                By.CSS_SELECTOR, CONFIG["next_page_selector"]
            )
            return next_button.is_enabled() and next_button.is_displayed()
        except NoSuchElementException:
            return False
    
    def go_to_next_page(self):
        """
        Navigate to the next page if available.
        
        Returns:
            bool: True if successfully navigated to next page, False otherwise
        """
        try:
            next_button = self.driver.find_element(
                By.CSS_SELECTOR, CONFIG["next_page_selector"]
            )
            if next_button.is_enabled():
                next_button.click()
                time.sleep(CONFIG["page_load_wait"])
                self.current_page += 1
                logger.info(f"Navigated to page {self.current_page}")
                return True
            return False
        except NoSuchElementException:
            logger.info("No more pages available")
            return False
    
    def get_total_pages(self):
        """
        Attempt to determine the total number of pages.
        
        Returns:
            int: Estimated total pages, or 1 if unable to determine
        """
        try:
            # Try to find pagination info
            pagination = self.driver.find_element(
                By.CSS_SELECTOR, "ul.pagination, .pagination"
            )
            page_links = pagination.find_elements(By.CSS_SELECTOR, "li a")
            # Count non-special links (numbers only)
            page_count = len([link for link in page_links 
                            if link.text.strip().isdigit()])
            if page_count > 0:
                self.total_pages = page_count
                return page_count
        except NoSuchElementException:
            pass
        return 1
    
    def close(self):
        """Close the browser and clean up resources."""
        if self.driver:
            self.driver.quit()
            logger.info("WebDriver closed")
    
    def __enter__(self):
        """Context manager entry."""
        self.setup_driver()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()
