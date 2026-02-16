"""
Phase 2 - Data Extraction
BeautifulSoup HTML parsing for job data extraction.
"""

import logging
import re
from bs4 import BeautifulSoup
from datetime import datetime
from typing import Dict, List, Optional

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# CSS Selectors for Nigerian job boards (configurable per site)
SELECTORS = {
    "myjobmag": {
        "job_listing": "li.job-list-li",
        "job_title": "li.job-list-li ul li.job-info ul li.mag-b h2 a",
        "company_name": "li.job-list-li ul li.job-info ul li.mag-b h2 a",
        "location": "li.job-list-li ul li.job-info ul li.job-item ul li#job-date span a",
        "posting_date": "li.job-list-li ul li.job-info ul li.job-item ul li#job-date",
        "apply_url": "li.job-list-li ul li.job-info ul li.mag-b h2 a",
        "description": "li.job-list-li ul li.job-info ul li.job-desc",
    },
    "myjobmag_old": {
        "job_listing": "article.job-card, div.job-card",
        "job_title": "h2 a, h3 a, .job-title a, .title a",
        "company_name": ".company .name, .company-name, .company span, [class*='company']",
        "location": ".location, [class*='location'] span, .job-location",
        "job_type": "[class*='job-type'], [class*='type'], [class*='remote'], .remote-tag",
        "posting_date": ".date, [class*='date'], time",
        "deadline": "[class*='deadline'], [class*='closing'], .closing-date",
        "salary": "[class*='salary'], [class*='pay'], .salary-range",
        "experience": "[class*='experience'], [class*='level'], .experience-level",
        "description": ".description, .summary, [class*='description']",
        "apply_url": "a[href*='apply'], a[href*='job'], h2 a, h3 a",
    },
    # Fallback generic selectors
    "generic": {
        "job_listing": "article, div.job, div.listing-item, [class*='job-']",
        "job_title": "h1, h2, h3, .title, .job-title",
        "company_name": ".company, .company-name, [class*='company']",
        "location": ".location, [class*='location'], address",
        "job_type": "[class*='type'], [class*='remote'], [class*='hybrid']",
        "posting_date": ".date, time, [class*='date'], [class*='posted']",
        "deadline": "[class*='deadline'], [class*='closing'], [class*='apply-by']",
        "salary": "[class*='salary'], [class*='pay'], [class*='naira']",
        "experience": "[class*='experience'], [class*='level'], [class*='seniority']",
        "description": ".description, .summary, [class*='description']",
        "apply_url": "a[href]",
    }
}


def parse_date(date_str: str) -> Optional[str]:
    """
    Parse date string to standardized format.
    
    Args:
        date_str: Date string in various formats
        
    Returns:
        Standardized date string (YYYY-MM-DD) or None if parsing fails
    """
    if not date_str:
        return None
    
    date_str = date_str.strip()
    
    # Common date patterns
    patterns = [
        r"%Y-%m-%d",
        r"%d/%m/%Y",
        r"%m/%d/%Y",
        r"%d-%m-%Y",
        r"%B %d, %Y",
        r"%b %d, %Y",
        r"%d %B %Y",
        r"%d %b %Y",
        r"%d %B",
    ]
    
    # Handle relative dates
    today = datetime.now()
    
    if "today" in date_str.lower() or "just now" in date_str.lower():
        return today.strftime("%Y-%m-%d")
    elif "yesterday" in date_str.lower():
        return (today - datetime.timedelta(days=1)).strftime("%Y-%m-%d")
    elif "ago" in date_str.lower():
        # Parse "X days ago", "X hours ago", etc.
        match = re.search(r'(\d+)\s*(day|hour|week|month)', date_str.lower())
        if match:
            num = int(match.group(1))
            unit = match.group(2)
            if "day" in unit:
                return (today - datetime.timedelta(days=num)).strftime("%Y-%m-%d")
            elif "hour" in unit:
                return today.strftime("%Y-%m-%d")
            elif "week" in unit:
                return (today - datetime.timedelta(weeks=num)).strftime("%Y-%m-%d")
    
    # Try parsing with patterns
    for pattern in patterns:
        try:
            parsed = datetime.strptime(date_str, pattern)
            return parsed.strftime("%Y-%m-%d")
        except ValueError:
            continue
    
    logger.warning(f"Could not parse date: {date_str}")
    return None


def parse_salary(salary_str: str) -> Dict[str, Optional[str]]:
    """
    Parse salary string to extract min, max and currency.
    
    Args:
        salary_str: Salary string in various formats
        
    Returns:
        Dictionary with min_salary, max_salary, currency
    """
    if not salary_str:
        return {"min_salary": None, "max_salary": None, "currency": None}
    
    salary_str = salary_str.strip()
    
    # Nigerian Naira patterns
    naira_patterns = [
        r'[₦N]\s*([\d,]+)\s*[-–—to]+\s*[₦N]?\s*([\d,]+)',
        r'([\d,]+)\s*[-–—to]+\s*([\d,]+)\s*[₦N]',
        r'[₦N]\s*([\d,]+)',
    ]
    
    for pattern in naira_patterns:
        match = re.search(pattern, salary_str, re.IGNORECASE)
        if match:
            groups = match.groups()
            min_sal = groups[0].replace(',', '') if groups[0] else None
            max_sal = groups[1].replace(',', '') if len(groups) > 1 and groups[1] else min_sal
            
            return {
                "min_salary": min_sal,
                "max_salary": max_sal,
                "currency": "NGN"
            }
    
    # Generic pattern
    match = re.search(r'([\d,]+)\s*[-–—to]+\s*([\d,]+)', salary_str)
    if match:
        return {
            "min_salary": match.group(1).replace(',', ''),
            "max_salary": match.group(2).replace(',', ''),
            "currency": None
        }
    
    return {"min_salary": None, "max_salary": None, "currency": None}


def parse_job_type(type_str: str) -> str:
    """
    Determine job type from string.
    
    Args:
        type_str: Job type string
        
    Returns:
        Standardized job type: 'remote', 'onsite', 'hybrid', or 'unspecified'
    """
    if not type_str:
        return "unspecified"
    
    type_lower = type_str.lower()
    
    if "remote" in type_lower:
        return "remote"
    elif "hybrid" in type_lower or "flexible" in type_lower:
        return "hybrid"
    elif "onsite" in type_lower or "on-site" in type_lower or "in-office" in type_lower:
        return "onsite"
    else:
        return "unspecified"


def parse_experience(exp_str: str) -> str:
    """
    Determine experience level from string.
    
    Args:
        exp_str: Experience level string
        
    Returns:
        Standardized experience level
    """
    if not exp_str:
        return "unspecified"
    
    exp_lower = exp_str.lower()
    
    if "senior" in exp_lower or "sr" in exp_lower or "5+" in exp_str:
        return "senior"
    elif "mid" in exp_lower or "intermediate" in exp_lower or "3-5" in exp_str:
        return "mid"
    elif "junior" in exp_lower or "jr" in exp_lower or "entry" in exp_lower:
        return "junior"
    elif "intern" in exp_lower or "graduate" in exp_lower:
        return "intern"
    elif "lead" in exp_lower or "principal" in exp_lower or "head" in exp_lower:
        return "lead"
    else:
        return "unspecified"


class JobExtractor:
    """Extracts job data from HTML content using BeautifulSoup."""
    
    def __init__(self, site_selectors: str = "myjobmag"):
        """
        Initialize extractor with specified selector set.
        
        Args:
            site_selectors: Name of selector set to use ('myjobmag' or 'generic')
        """
        self.selectors = SELECTORS.get(site_selectors, SELECTORS["generic"])
        self.soup = None
        self.website_name = site_selectors or None
    
    def load_html(self, html_content: str):
        """
        Load HTML content into BeautifulSoup parser.
        
        Args:
            html_content: HTML string to parse
        """
        self.soup = BeautifulSoup(html_content, "lxml")
        logger.info("HTML content loaded into parser")
    
    def extract_single_job(self, listing) -> Optional[Dict]:
        """
        Extract data from a single job listing.
        
        Args:
            listing: BeautifulSoup element for a job listing
            
        Returns:
            Dictionary of extracted job data, or None if extraction fails
        """
        try:
            job = {
                "job_title": None,
                "company_name": None,
                "location": None,
                "job_type": "unspecified",
                "posting_date": None,
                "application_deadline": None,
                "min_salary": None,
                "max_salary": None,
                "currency": None,
                "experience_level": "unspecified",
                "job_description": None,
                "apply_url": None,
                "source_url": None,
            }
            
            # Extract job title
            title_elem = listing.select_one(self.selectors["job_title"])
            if title_elem:
                # if it's 'myjobmag' the title and company name are together saparated by 'at'
                if self.website_name == "myjobmag":
                    job_title_and_company = title_elem.get_text(strip=True).split(" at ")
                    
                    # extract job title
                    job["job_title"] = job_title_and_company[0]

                    # extract company name
                    job["company_name"] = job_title_and_company[1]
                else:
                    job["job_title"] = title_elem.get_text(strip=True)

                # Get href if available
                href = title_elem.get("href") or title_elem.find_parent("a")
                if href:
                    job["apply_url"] = href if isinstance(href, str) else href.get("href")
            
            # Extract company name if not already found
            if not job["company_name"]:
                company_elem = listing.select_one(self.selectors["company_name"])
                if company_elem:
                    job["company_name"] = company_elem.get_text(strip=True)
            
            # Extract location
            location_elem = listing.select_one(self.selectors["location"])
            if location_elem:
                job["location"] = location_elem.get_text(strip=True)
            
            # Extract posting date
            date_elem = listing.select_one(self.selectors["posting_date"])
            if date_elem:
                # get the date text without child elements (like the "a" tag for location)
                date_raw = date_elem.find(text=True, recursive=False).strip()
                # date_raw = date_elem.get_text(strip=True) or date_elem.get("datetime")
                date_str = date_raw.strip()
                current_year = datetime.now().year
                
                # Check if a 4-digit year exists
                if not re.search(r"\b\d{4}\b", date_str):
                    date_str = f"{date_str} {current_year}"

                job["posting_date"] = parse_date(date_raw)

            # Extract description (preview)
            desc_elem = listing.select_one(self.selectors["description"])
            if desc_elem:
                job["job_description"] = desc_elem.get_text(strip=True)[:500]  # Limit length
            
            # Extract apply URL if not already found
            if not job["apply_url"]:
                apply_elem = listing.select_one(self.selectors["apply_url"])
                if apply_elem:
                    href = apply_elem.get("href")
                    if href:
                        job["apply_url"] = href

            # Extract job type
            # job_type_elem = listing.select_one(self.selectors["job_type"])
            # if job_type_elem:
            #     job_type_raw = job_type_elem.get_text(strip=True)
            #     job["job_type"] = parse_job_type(job_type_raw)
            
            
            # # Extract application deadline
            # deadline_elem = listing.select_one(self.selectors["deadline"])
            # if deadline_elem:
            #     deadline_raw = deadline_elem.get_text(strip=True)
            #     job["application_deadline"] = parse_date(deadline_raw)
            
            # # Extract salary
            # salary_elem = listing.select_one(self.selectors["salary"])
            # if salary_elem:
            #     salary_raw = salary_elem.get_text(strip=True)
            #     salary_data = parse_salary(salary_raw)
            #     job["min_salary"] = salary_data["min_salary"]
            #     job["max_salary"] = salary_data["max_salary"]
            #     job["currency"] = salary_data["currency"]
            
            # # Extract experience level
            # exp_elem = listing.select_one(self.selectors["experience"])
            # if exp_elem:
            #     exp_raw = exp_elem.get_text(strip=True)
            #     job["experience_level"] = parse_experience(exp_raw)
            
            
            # Validate essential fields
            if not job["job_title"] or not job["company_name"]:
                logger.debug(f"Skipping job listing - missing essential fields")
                return None
            
            logger.debug(f"Extracted job: {job['job_title']} at {job['company_name']}")
            return job
            
        except Exception as e:
            logger.error(f"Error extracting job from listing: {e}")
            return None
    
    def extract_all_jobs(self) -> List[Dict]:
        """
        Extract all job listings from loaded HTML.
        
        Returns:
            List of dictionaries containing job data
        """
        if not self.soup:
            logger.error("No HTML content loaded. Call load_html() first.")
            return []
        
        jobs = []
        listings = self.soup.select(self.selectors["job_listing"])
        
        logger.info(f"Found {len(listings)} job listings")
        
        for idx, listing in enumerate(listings):
            job = self.extract_single_job(listing)
            if job:
                jobs.append(job)
            else:
                logger.debug(f"Skipped listing {idx + 1}")
        
        logger.info(f"Successfully extracted {len(jobs)} jobs")
        return jobs
    
    def extract_from_multiple_pages(self, html_contents: List[str]) -> List[Dict]:
        """
        Extract jobs from multiple HTML pages.
        
        Args:
            html_contents: List of HTML strings from different pages
            
        Returns:
            Combined list of extracted jobs
        """
        all_jobs = []
        
        for idx, html in enumerate(html_contents):
            logger.info(f"Extracting from page {idx + 1}/{len(html_contents)}")
            self.load_html(html)
            jobs = self.extract_all_jobs()
            all_jobs.extend(jobs)
        
        return all_jobs
