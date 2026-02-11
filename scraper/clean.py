"""
Phase 3 - Data Cleaning and Validation
Pandas-based data cleaning, validation, and standardization.
"""

import logging
import pandas as pd
import re
from datetime import datetime
from typing import Dict, List, Optional
import os

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class DataCleaner:
    """Cleans and validates job market data using pandas."""
    
    # Data schema definition
    SCHEMA = {
        "job_title": "string",
        "company_name": "string",
        "location": "string",
        "job_type": "string",
        "posting_date": "datetime64[ns]",
        "application_deadline": "datetime64[ns]",
        "min_salary": "float64",
        "max_salary": "float64",
        "currency": "string",
        "experience_level": "string",
        "job_description": "string",
        "apply_url": "string",
        "source_url": "string",
    }
    
    # Valid job types
    VALID_JOB_TYPES = ["remote", "onsite", "hybrid", "unspecified"]
    
    # Valid experience levels
    VALID_EXPERIENCE_LEVELS = ["junior", "mid", "senior", "lead", "intern", "unspecified"]
    
    # Nigerian locations for standardization
    NIGERIAN_LOCATIONS = {
        "lagos": ["lagos", "ikeja", "surulere", "yaba", "ajah", "ikoyi", "VI", "victoria island"],
        "abuja": ["abuja", "fct", "federal capital territory", " Maitama", "Asokoro", "Gwagwalada"],
        "port harcourt": ["port harcourt", "portharcourt", "rivers"],
        "ibadan": ["ibadan", "oyo"],
        "enugu": ["enugu"],
        "kano": ["kano", "kano state"],
        "akwa ibom": ["akwa ibom", "uyo", "ibom"],
        "edo": ["edo", "benin city"],
        "oyo": ["oyo", "ibadan"],
        "ogun": ["ogun", " Abeokuta"],
        "oyo": ["oyo state"],
    }
    
    def __init__(self):
        """Initialize the data cleaner."""
        self.dataframe = None
    
    def load_data(self, data: List[Dict]):
        """
        Load data into a pandas DataFrame.
        
        Args:
            data: List of dictionaries containing job data
        """
        self.dataframe = pd.DataFrame(data)
        logger.info(f"Loaded {len(self.dataframe)} records into DataFrame")
    
    def clean_text_field(self, field_name: str) -> pd.Series:
        """
        Clean a text field by removing extra whitespace and special characters.
        
        Args:
            field_name: Name of the column to clean
            
        Returns:
            Cleaned pandas Series
        """
        if field_name not in self.dataframe.columns:
            return pd.Series(dtype="string")
        
        def clean_text(text):
            if pd.isna(text):
                return None
            text = str(text).strip()
            # Remove multiple spaces
            text = re.sub(r'\s+', ' ', text)
            # Remove special characters except basic punctuation
            text = re.sub(r'[^\w\s.,-]', '', text)
            return text if text else None
        
        return self.dataframe[field_name].apply(clean_text)
    
    def clean_all_text_fields(self):
        """Clean all text columns in the DataFrame."""
        text_columns = self.dataframe.select_dtypes(include=['object']).columns
        for col in text_columns:
            self.dataframe[col] = self.clean_text_field(col)
        logger.info(f"Cleaned {len(text_columns)} text columns")
    
    def standardize_location(self, location: str) -> str:
        """
        Standardize location names to Nigerian states/cities.
        
        Args:
            location: Raw location string
            
        Returns:
            Standardized location string
        """
        if pd.isna(location) or not location:
            return "unspecified"
        
        location_lower = location.lower()
        
        # Check against known locations
        for standard, variants in self.NIGERIAN_LOCATIONS.items():
            for variant in variants:
                if variant.lower() in location_lower:
                    return standard.title()
        
        # Return as-is if not matched, but capitalize
        return location.strip().title()
    
    def validate_dates(self, date_column: str) -> pd.Series:
        """
        Validate and standardize date column.
        
        Args:
            date_column: Name of the date column
            
        Returns:
            Validated datetime series
        """
        if date_column not in self.dataframe.columns:
            return pd.Series(dtype="datetime64[ns]")
        
        def parse_date(date_val):
            if pd.isna(date_val):
                return pd.NaT
            if isinstance(date_val, datetime):
                return date_val
            try:
                return pd.to_datetime(date_val)
            except:
                return pd.NaT
        
        return self.dataframe[date_column].apply(parse_date)
    
    def validate_salary(self, salary_series: pd.Series) -> pd.Series:
        """
        Validate and convert salary values to numeric.
        
        Args:
            salary_series: Series containing salary values
            
        Returns:
            Numeric series
        """
        def convert_salary(val):
            if pd.isna(val):
                return None
            if isinstance(val, (int, float)):
                return float(val)
            # Remove currency symbols and commas
            cleaned = re.sub(r'[₦N$,\s]', '', str(val))
            try:
                return float(cleaned)
            except ValueError:
                return None
        
        return salary_series.apply(convert_salary)
    
    def validate_job_type(self, job_type_series: pd.Series) -> pd.Series:
        """
        Validate job type values against valid types.
        
        Args:
            job_type_series: Series containing job type values
            
        Returns:
            Series with validated job types
        """
        def validate_type(val):
            if pd.isna(val):
                return "unspecified"
            val_lower = str(val).lower().strip()
            
            if val_lower in [t.lower() for t in self.VALID_JOB_TYPES]:
                return val_lower
            elif "remote" in val_lower:
                return "remote"
            elif "hybrid" in val_lower:
                return "hybrid"
            elif "onsite" in val_lower or "on-site" in val_lower:
                return "onsite"
            else:
                return "unspecified"
        
        return job_type_series.apply(validate_type)
    
    def validate_experience(self, exp_series: pd.Series) -> pd.Series:
        """
        Validate experience level values.
        
        Args:
            exp_series: Series containing experience level values
            
        Returns:
            Series with validated experience levels
        """
        def validate_exp(val):
            if pd.isna(val):
                return "unspecified"
            val_lower = str(val).lower().strip()
            
            if val_lower in [e.lower() for e in self.VALID_EXPERIENCE_LEVELS]:
                return val_lower
            
            # Pattern matching
            if any(kw in val_lower for kw in ["senior", "sr", "5+", "7+"]):
                return "senior"
            elif any(kw in val_lower for kw in ["mid", "intermediate", "3-5"]):
                return "mid"
            elif any(kw in val_lower for kw in ["junior", "jr", "entry", "0-2"]):
                return "junior"
            elif any(kw in val_lower for kw in ["intern", "graduate"]):
                return "intern"
            elif any(kw in val_lower for kw in ["lead", "principal", "head"]):
                return "lead"
            else:
                return "unspecified"
        
        return exp_series.apply(validate_exp)
    
    def remove_duplicates(self) -> int:
        """
        Remove duplicate entries based on job title and company.
        
        Returns:
            Number of duplicates removed
        """
        initial_count = len(self.dataframe)
        
        # Remove exact duplicates
        self.dataframe = self.dataframe.drop_duplicates()
        
        # Remove near-duplicates (same title + company)
        self.dataframe = self.dataframe.drop_duplicates(
            subset=["job_title", "company_name"],
            keep="first"
        )
        
        removed = initial_count - len(self.dataframe)
        logger.info(f"Removed {removed} duplicate entries")
        return removed
    
    def remove_null_heavy_rows(self, threshold: float = 0.8):
        """
        Remove rows with too many null values.
        
        Args:
            threshold: Maximum fraction of null values allowed (default 80%)
            
        Returns:
            Number of rows removed
        """
        initial_count = len(self.dataframe)
        
        # Calculate null fraction for each row
        null_counts = self.dataframe.isnull().sum(axis=1)
        max_nulls = int(threshold * len(self.dataframe.columns))
        
        self.dataframe = self.dataframe[null_counts <= max_nulls]
        
        removed = initial_count - len(self.dataframe)
        logger.info(f"Removed {removed} rows with excessive null values")
        return removed
    
    def standardize_schema(self):
        """
        Ensure DataFrame matches the defined schema.
        """
        # Add missing columns
        for col, dtype in self.SCHEMA.items():
            if col not in self.dataframe.columns:
                self.dataframe[col] = None
                logger.info(f"Added missing column: {col}")
        
        # Reorder columns
        column_order = list(self.SCHEMA.keys())
        existing_order = [col for col in column_order if col in self.dataframe.columns]
        remaining = [col for col in self.dataframe.columns if col not in column_order]
        self.dataframe = self.dataframe[existing_order + remaining]
        
        logger.info("Schema standardized")
    
    def clean(self) -> pd.DataFrame:
        """
        Run all cleaning operations on the data.
        
        Returns:
            Cleaned DataFrame
        """
        if self.dataframe is None:
            raise ValueError("No data loaded. Call load_data() first.")
        
        logger.info("Starting data cleaning pipeline")
        
        # Remove duplicates
        self.remove_duplicates()
        
        # Remove null-heavy rows
        self.remove_null_heavy_rows()
        
        # Clean text fields
        self.clean_all_text_fields()
        
        # Validate and standardize dates
        for date_col in ["posting_date", "application_deadline"]:
            if date_col in self.dataframe.columns:
                self.dataframe[date_col] = self.validate_dates(date_col)
        
        # Validate salaries
        for salary_col in ["min_salary", "max_salary"]:
            if salary_col in self.dataframe.columns:
                self.dataframe[salary_col] = self.validate_salary(
                    self.dataframe[salary_col]
                )
        
        # Validate job types
        if "job_type" in self.dataframe.columns:
            self.dataframe["job_type"] = self.validate_job_type(
                self.dataframe["job_type"]
            )
        
        # Validate experience levels
        if "experience_level" in self.dataframe.columns:
            self.dataframe["experience_level"] = self.validate_experience(
                self.dataframe["experience_level"]
            )
        
        # Standardize locations
        if "location" in self.dataframe.columns:
            self.dataframe["location"] = self.dataframe["location"].apply(
                self.standardize_location
            )
        
        # Standardize schema
        self.standardize_schema()
        
        # Reset index
        self.dataframe = self.dataframe.reset_index(drop=True)
        
        logger.info(f"Data cleaning complete. Final record count: {len(self.dataframe)}")
        return self.dataframe
    
    def get_statistics(self) -> Dict:
        """
        Generate statistics about the cleaned data.
        
        Returns:
            Dictionary containing data statistics
        """
        if self.dataframe is None:
            return {}
        
        stats = {
            "total_records": len(self.dataframe),
            "columns": list(self.dataframe.columns),
            "data_types": self.dataframe.dtypes.astype(str).to_dict(),
            "null_counts": self.dataframe.isnull().sum().to_dict(),
            "job_type_distribution": self.dataframe["job_type"].value_counts().to_dict(),
            "experience_distribution": self.dataframe["experience_level"].value_counts().to_dict(),
            "location_distribution": self.dataframe["location"].value_counts().to_dict(),
        }
        
        # Salary statistics
        if "min_salary" in self.dataframe.columns:
            stats["salary_stats"] = {
                "min": self.dataframe["min_salary"].min(),
                "max": self.dataframe["max_salary"].max(),
                "mean": self.dataframe["min_salary"].mean(),
            }
        
        return stats
    
    def to_dict(self) -> List[Dict]:
        """
        Convert DataFrame to list of dictionaries.
        
        Returns:
            List of dictionaries representing the data
        """
        if self.dataframe is None:
            return []
        
        # Handle NaT values for JSON serialization
        df_copy = self.dataframe.copy()
        for col in df_copy.columns:
            if df_copy[col].dtype == "datetime64[ns]":
                df_copy[col] = df_copy[col].dt.strftime("%Y-%m-%d")
        
        return df_copy.to_dict(orient="records")
