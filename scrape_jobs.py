#!/usr/bin/env python3
"""
Job Market Data Extraction Pipeline
====================================
A reliable, end-to-end data extraction pipeline for collecting structured 
job-market data from Nigerian job boards.

Phases:
1. Navigation and Rendering (Selenium)
2. Data Extraction (BeautifulSoup)
3. Data Cleaning and Validation (Pandas)
4. Export (CSV/JSON with metadata)

Usage:
    python scrape_jobs.py [--headless] [--max-pages N]
"""

import argparse
import json
import logging
import os
import sys
import time
from datetime import datetime
from typing import Dict, List

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from scraper.browser import JobBrowser, CONFIG as BROWSER_CONFIG
from scraper.extract import JobExtractor
from scraper.clean import DataCleaner

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("job_scraper.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class JobScraperPipeline:
    """
    Main pipeline orchestrator for job market data extraction.
    """
    
    def __init__(self, headless: bool = True, max_pages: int = 10):
        """
        Initialize the pipeline.
        
        Args:
            headless: Run browser in headless mode
            max_pages: Maximum number of pages to scrape
        """
        self.headless = headless
        self.max_pages = max_pages
        self.browser = None
        self.extractor = None
        self.cleaner = None
        self.raw_data = []
        self.cleaned_data = None
        self.metadata = {}
    
    def run(self):
        """
        Execute the complete data extraction pipeline.
        
        Returns:
            Tuple of (cleaned_data, metadata)
        """
        try:
            logger.info("=" * 60)
            logger.info("Starting Job Market Data Extraction Pipeline")
            logger.info("=" * 60)
            
            # Phase 1: Navigation and Rendering
            logger.info("\n[Phase 1] Starting browser navigation...")
            self._navigate_and_render()
            
            # Phase 2: Data Extraction
            logger.info("\n[Phase 2] Starting data extraction...")
            self._extract_data()
            
            # Phase 3: Data Cleaning and Validation
            logger.info("\n[Phase 3] Starting data cleaning...")
            self._clean_data()
            
            # Phase 4: Export
            logger.info("\n[Phase 4] Exporting data...")
            self._export_data()
            
            logger.info("\n" + "=" * 60)
            logger.info("Pipeline completed successfully!")
            logger.info("=" * 60)
            
            return self.cleaned_data, self.metadata
            
        except Exception as e:
            logger.error(f"Pipeline failed with error: {e}")
            raise
        finally:
            if self.browser:
                self.browser.close()
    
    def _navigate_and_render(self):
        """Navigate through pages and collect HTML content."""
        self.browser = JobBrowser(headless=self.headless)
        self.browser.setup_driver()
        self.browser.navigate_to_page(BROWSER_CONFIG["target_url"])
        
        # Scroll to load dynamic content
        self.browser.scroll_to_load_content()
        
        # Get total pages if available
        total_pages = self.browser.get_total_pages()
        logger.info(f"Estimated total pages: {total_pages}")
        
        # Collect HTML from multiple pages
        self.raw_data = []
        page_count = 0
        
        while page_count < self.max_pages:
            # Get current page HTML
            html = self.browser.get_page_source()
            self.raw_data.append({
                "page": page_count + 1,
                "html": html,
                "timestamp": datetime.now().isoformat()
            })
            logger.info(f"Collected HTML from page {page_count + 1}")
            
            page_count += 1
            
            # Check for next page
            if page_count >= self.max_pages:
                break
            
            if not self.browser.go_to_next_page():
                logger.info("No more pages available")
                break
        
        self.metadata["pages_scraped"] = page_count
        self.metadata["extraction_start"] = datetime.now().isoformat()
    
    def _extract_data(self):
        """Extract job data from collected HTML."""
        self.extractor = JobExtractor(site_selectors="myjobmag")
        
        all_jobs = []
        
        for page_data in self.raw_data:
            logger.info(f"Extracting jobs from page {page_data['page']}")
            self.extractor.load_html(page_data["html"])
            jobs = self.extractor.extract_all_jobs()
            
            # Add source page info
            for job in jobs:
                job["source_page"] = page_data["page"]
                job["source_url"] = BROWSER_CONFIG["target_url"]
            
            all_jobs.extend(jobs)
        
        self.raw_data = all_jobs
        self.metadata["raw_records_extracted"] = len(self.raw_data)
        logger.info(f"Total jobs extracted: {len(self.raw_data)}")
    
    def _clean_data(self):
        """Clean and validate extracted data."""
        self.cleaner = DataCleaner()
        self.cleaner.load_data(self.raw_data)
        self.cleaned_data = self.cleaner.clean()
        
        # Update metadata with cleaning results
        stats = self.cleaner.get_statistics()
        self.metadata.update({
            "cleaned_records": stats["total_records"],
            "duplicates_removed": self.metadata.get("raw_records_extracted", 0) - stats["total_records"],
            "job_type_distribution": stats.get("job_type_distribution", {}),
            "experience_distribution": stats.get("experience_distribution", {}),
            "location_distribution": stats.get("location_distribution", {}),
        })
    
    def _export_data(self):
        """Export cleaned data to CSV and JSON formats."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_dir = "outputs"
        data_dir = "data"
        
        # Create directories if they don't exist
        os.makedirs(output_dir, exist_ok=True)
        os.makedirs(f"{data_dir}/raw", exist_ok=True)
        os.makedirs(f"{data_dir}/processed", exist_ok=True)
        
        # Export CSV
        csv_path = os.path.join(output_dir, f"jobs_{timestamp}.csv")
        self.cleaned_data.to_csv(csv_path, index=False, encoding='utf-8')
        logger.info(f"Exported data to CSV: {csv_path}")
        
        # Also update latest.csv for easy access
        latest_csv_path = os.path.join(output_dir, "jobs.csv")
        self.cleaned_data.to_csv(latest_csv_path, index=False, encoding='utf-8')
        logger.info(f"Updated latest CSV: {latest_csv_path}")
        
        # Export JSON
        json_path = os.path.join(output_dir, f"jobs_{timestamp}.json")
        json_data = self.cleaner.to_dict()
        
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(json_data, f, indent=2, ensure_ascii=False, default=str)
        logger.info(f"Exported data to JSON: {json_path}")
        
        # Also update latest.json
        latest_json_path = os.path.join(output_dir, "jobs.json")
        with open(latest_json_path, 'w', encoding='utf-8') as f:
            json.dump(json_data, f, indent=2, ensure_ascii=False, default=str)
        logger.info(f"Updated latest JSON: {latest_json_path}")
        
        # Save raw data (uncleaned)
        raw_json_path = os.path.join(data_dir, "raw", f"jobs_raw_{timestamp}.json")
        with open(raw_json_path, 'w', encoding='utf-8') as f:
            json.dump(self.raw_data, f, indent=2, ensure_ascii=False, default=str)
        logger.info(f"Saved raw data to: {raw_json_path}")
        
        # Save cleaned data
        processed_json_path = os.path.join(data_dir, "processed", f"jobs_cleaned_{timestamp}.json")
        with open(processed_json_path, 'w', encoding='utf-8') as f:
            json.dump(json_data, f, indent=2, ensure_ascii=False, default=str)
        logger.info(f"Saved cleaned data to: {processed_json_path}")
        
        # Generate and save metadata
        self.metadata.update({
            "extraction_end": datetime.now().isoformat(),
            "output_files": {
                "csv": csv_path,
                "json": json_path,
                "latest_csv": latest_csv_path,
                "latest_json": latest_json_path,
                "raw_json": raw_json_path,
                "processed_json": processed_json_path,
            },
            "schema": {
                "job_title": "Job title string",
                "company_name": "Company name string",
                "location": "Standardized location (Nigerian cities)",
                "job_type": "remote/onsite/hybrid/unspecified",
                "posting_date": "Date posted (YYYY-MM-DD)",
                "application_deadline": "Application deadline (YYYY-MM-DD)",
                "min_salary": "Minimum salary (NGN)",
                "max_salary": "Maximum salary (NGN)",
                "currency": "Currency code (NGN)",
                "experience_level": "junior/mid/senior/lead/intern/unspecified",
                "job_description": "Job description text (truncated)",
                "apply_url": "Application URL",
                "source_url": "Source job board URL",
            }
        })
        
        metadata_path = os.path.join(output_dir, f"metadata_{timestamp}.json")
        with open(metadata_path, 'w', encoding='utf-8') as f:
            json.dump(self.metadata, f, indent=2, ensure_ascii=False, default=str)
        logger.info(f"Saved metadata to: {metadata_path}")
        
        # Also update latest metadata
        latest_metadata_path = os.path.join(output_dir, "metadata.json")
        with open(latest_metadata_path, 'w', encoding='utf-8') as f:
            json.dump(self.metadata, f, indent=2, ensure_ascii=False, default=str)
        logger.info(f"Updated latest metadata: {latest_metadata_path}")


def main():
    """Main entry point for the job scraper."""
    parser = argparse.ArgumentParser(
        description="Job Market Data Extraction Pipeline for Nigerian Job Boards"
    )
    parser.add_argument(
        "--headless",
        action="store_true",
        default=True,
        help="Run browser in headless mode (default: True)"
    )
    parser.add_argument(
        "--no-headless",
        action="store_false",
        dest="headless",
        help="Show browser window during scraping"
    )
    parser.add_argument(
        "--max-pages",
        type=int,
        default=10,
        help="Maximum number of pages to scrape (default: 10)"
    )
    
    args = parser.parse_args()
    
    # Create and run pipeline
    pipeline = JobScraperPipeline(
        headless=args.headless,
        max_pages=args.max_pages
    )
    
    pipeline.run()
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
