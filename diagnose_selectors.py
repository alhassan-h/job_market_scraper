#!/usr/bin/env python3
"""
Diagnostic Script: Selector Validation for Job Scraper
========================================================
This script helps identify why selectors are not matching elements.
Run this to debug selector issues before running the full scraper.
"""

import json
import logging
import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from scraper.browser import JobBrowser, CONFIG as BROWSER_CONFIG
from scraper.extract import SELECTORS, JobExtractor

logging.basicConfig(
    level=logging.DEBUG,  # Use DEBUG to see all selector attempts
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def diagnose_selectors():
    """
    Main diagnostic function to validate selectors against live page.
    """
    print("\n" + "=" * 70)
    print("SELECTOR DIAGNOSTIC TOOL")
    print("=" * 70)
    
    browser = None
    try:
        # Phase 1: Launch browser and navigate
        print("\n[1/5] Launching browser...")
        browser = JobBrowser(headless=False)  # Use headless=False to see what's happening
        browser.setup_driver()
        browser.navigate_to_page(BROWSER_CONFIG["target_url"])
        
        # Phase 2: Wait for user to inspect (optional - for manual validation)
        input("\n[2/5] Browser opened. Press ENTER after manually inspecting the page (F12)...")
        
        # Phase 3: Get page source and validate structure
        print("\n[3/5] Analyzing page structure...")
        html = browser.get_page_source()
        print(f"   Page source length: {len(html)} characters")
        
        # Check if page contains expected content
        checks = [
            ("myjobmag.com" in html, "Target domain in page source"),
            ("job" in html.lower(), "Keyword 'job' found"),
            ("article" in html.lower(), "Article elements found"),
            ("<html" in html.lower(), "Valid HTML structure"),
        ]
        
        print("\n   Page Structure Checks:")
        for check, desc in checks:
            status = "✓ PASS" if check else "✗ FAIL"
            print(f"   {status}: {desc}")
        
        # Phase 4: Test each selector individually
        print("\n[4/5] Testing individual selectors...")
        extractor = JobExtractor(site_selectors="myjobmag")
        extractor.load_html(html)
        
        site_selectors = SELECTORS["myjobmag"]
        
        for selector_name, selector_value in site_selectors.items():
            try:
                elements = extractor.soup.select(selector_value)
                count = len(elements)
                if count > 0:
                    print(f"   ✓ FOUND ({count}): {selector_name} -> '{selector_value}'")
                    # Print first match preview
                    first_match = elements[0]
                    preview = str(first_match)[:100].replace('\n', ' ')
                    print(f"      Preview: {preview}...")
                else:
                    print(f"   ✗ EMPTY: {selector_name} -> '{selector_value}'")
            except Exception as e:
                print(f"   ✗ ERROR: {selector_name} -> '{selector_value}' ({e})")
        
        # Phase 5: Check the job listing container
        print("\n[5/5] Testing job listing containers...")
        container_selectors = [
            "article.job-card",
            "div.job-card", 
            "article",
            "div.job",
            "[class*='job']",
            "[class*='listing']",
        ]
        
        for selector in container_selectors:
            elements = extractor.soup.select(selector)
            if elements:
                print(f"   ✓ Container candidate: '{selector}' ({len(elements)} matches)")
                # Show structure of first match
                first = elements[0]
                print(f"      Tag: <{first.name}>, Classes: {first.get('class', [])}")
            else:
                print(f"   ✗ No match: '{selector}'")
        
        return True
        
    except Exception as e:
        logger.error(f"Diagnostic failed: {e}")
        return False
        
    finally:
        if browser:
            browser.close()
        print("\n" + "=" * 70)
        print("DIAGNOSTIC COMPLETE")
        print("=" * 70 + "\n")


def quick_selector_test():
    """
    Quick test without browser - tests selectors against saved HTML.
    """
    print("\n[QUICK TEST] Testing selectors against known HTML patterns...")
    
    # Test HTML with common job card structure
    test_html = """
    <html>
    <body>
        <article class="job-card">
            <h2><a href="/job/123">Senior Developer</a></h2>
            <div class="company">
                <span class="name">Tech Corp</span>
            </div>
            <div class="location">Lagos, Nigeria</div>
            <span class="job-type">Remote</span>
            <time datetime="2024-01-15">15 Jan 2024</time>
        </article>
        <article class="job-card">
            <h3><a href="/job/456">Product Manager</a></h3>
            <div class="company-name">Startup Inc</div>
            <div class="job-location">Abuja</div>
        </article>
    </body>
    </html>
    """
    
    extractor = JobExtractor(site_selectors="myjobmag")
    extractor.load_html(test_html)
    
    jobs = extractor.extract_all_jobs()
    print(f"   Test extraction result: {len(jobs)} jobs")
    
    if jobs:
        for job in jobs:
            print(f"   ✓ {job.get('job_title', 'N/A')} at {job.get('company_name', 'N/A')}")
    else:
        print("   ✗ No jobs extracted from test HTML")
        print("   This indicates a selector mismatch in the extractor logic")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Selector Diagnostic Tool")
    parser.add_argument("--quick", action="store_true", help="Run quick test without browser")
    
    args = parser.parse_args()
    
    if args.quick:
        quick_selector_test()
    else:
        diagnose_selectors()
