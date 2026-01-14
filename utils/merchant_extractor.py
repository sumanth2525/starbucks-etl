"""
Merchant name extraction utility.
Extracts merchant names from transaction descriptions using regex patterns and keyword matching.
"""

import re
from typing import Optional, List
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class MerchantExtractor:
    """Extracts merchant names from transaction descriptions."""
    
    def __init__(self):
        # Common merchant patterns and keywords
        self.merchant_patterns = {
            'Amazon': [
                r'amazon\.com',
                r'amzn\.com',
                r'amazon\s+marketplace',
                r'amazon\s+prime',
            ],
            'Walmart': [
                r'walmart',
                r'walmart\.com',
                r'wm\s+supercenter',
            ],
            'Starbucks': [
                r'starbucks',
                r'sbux',
                r'starbucks\s+store',
            ],
            'Uber': [
                r'uber',
                r'uber\s+eat',
                r'uber\s+trip',
                r'uber\s+ride',
            ],
            'Target': [
                r'target',
                r'target\.com',
                r'tgt\s+store',
            ],
            'Costco': [
                r'costco',
                r'costco\.com',
            ],
            'McDonald\'s': [
                r'mcdonald',
                r'mcdonalds',
                r'mcd\s',
            ],
            'Home Depot': [
                r'home\s+depot',
                r'homedepot',
            ],
            'Shell': [
                r'shell\s+oil',
                r'shell\s+service',
                r'shell\s+station',
            ],
            'Exxon': [
                r'exxon',
                r'exxonmobil',
            ],
            'CVS': [
                r'cvs\s+pharmacy',
                r'cvs\/pharmacy',
                r'cvs\s+store',
            ],
            'Walgreens': [
                r'walgreens',
            ],
            'Best Buy': [
                r'best\s+buy',
                r'bestbuy',
            ],
            'Netflix': [
                r'netflix',
                r'netflix\.com',
            ],
            'Spotify': [
                r'spotify',
                r'spotify\s+premium',
            ],
            'Apple': [
                r'apple\.com',
                r'apple\s+store',
                r'itunes',
                r'app\s+store',
            ],
            'Google': [
                r'google\s+play',
                r'google\s+store',
                r'google\s+pay',
            ],
            'PayPal': [
                r'paypal',
            ],
            'Venmo': [
                r'venmo',
            ],
            'Chase': [
                r'chase',
                r'chase\s+bank',
            ],
            'Bank of America': [
                r'bank\s+of\s+america',
                r'bofa',
            ],
            'Wells Fargo': [
                r'wells\s+fargo',
            ],
        }
        
        # Additional common patterns
        self.common_patterns = [
            (r'POS\s+(.+?)(?:\s+-\s+|$)', 1),  # POS MERCHANT NAME
            (r'PURCHASE\s+(.+?)(?:\s+-\s+|$)', 1),  # PURCHASE MERCHANT NAME
            (r'PAYMENT\s+TO\s+(.+?)(?:\s+-\s+|$)', 1),  # PAYMENT TO MERCHANT
            (r'ACH\s+(.+?)(?:\s+-\s+|$)', 1),  # ACH MERCHANT NAME
            (r'DEBIT\s+CARD\s+(.+?)(?:\s+-\s+|$)', 1),  # DEBIT CARD MERCHANT
            (r'ONLINE\s+PAYMENT\s+(.+?)(?:\s+-\s+|$)', 1),  # ONLINE PAYMENT MERCHANT
        ]
    
    def extract_merchant(self, description: str) -> Optional[str]:
        """
        Extract merchant name from transaction description.
        
        Args:
            description: Transaction description text
            
        Returns:
            Extracted merchant name or None if not found
        """
        if not description or not isinstance(description, str):
            return None
        
        description = description.strip().upper()
        
        # First, try to match known merchant patterns
        for merchant_name, patterns in self.merchant_patterns.items():
            for pattern in patterns:
                if re.search(pattern, description, re.IGNORECASE):
                    return merchant_name
        
        # Try common patterns to extract merchant from description
        for pattern, group_num in self.common_patterns:
            match = re.search(pattern, description, re.IGNORECASE)
            if match:
                merchant = match.group(group_num).strip()
                # Clean up the merchant name
                merchant = re.sub(r'\s+', ' ', merchant)  # Multiple spaces to single
                merchant = merchant.title()  # Title case
                # Remove common suffixes
                merchant = re.sub(r'\s+(LLC|INC|CORP|LTD)\.?$', '', merchant, flags=re.IGNORECASE)
                if len(merchant) > 3 and len(merchant) < 100:
                    return merchant
        
        # Try to extract first meaningful words (skip common prefixes)
        words = description.split()
        skip_words = {'POS', 'PURCHASE', 'DEBIT', 'CARD', 'PAYMENT', 'TO', 'ACH', 'ONLINE', 
                     'AUTH', 'AUTHORIZATION', 'PRE-AUTH', 'TXN', 'TRANSACTION'}
        meaningful_words = [w for w in words if w not in skip_words and len(w) > 2]
        
        if meaningful_words:
            # Take first 2-3 words as merchant name
            merchant = ' '.join(meaningful_words[:3])
            merchant = re.sub(r'[^A-Z0-9\s]', '', merchant)  # Remove special chars
            merchant = merchant.strip().title()
            if 3 <= len(merchant) <= 100:
                return merchant
        
        return None
    
    def batch_extract(self, descriptions: List[str]) -> List[Optional[str]]:
        """
        Extract merchant names from a list of descriptions.
        
        Args:
            descriptions: List of transaction descriptions
            
        Returns:
            List of extracted merchant names (None if not found)
        """
        return [self.extract_merchant(desc) for desc in descriptions]
    
    def add_merchant_pattern(self, merchant_name: str, patterns: List[str]):
        """
        Add custom merchant pattern.
        
        Args:
            merchant_name: Name of the merchant
            patterns: List of regex patterns to match
        """
        if merchant_name not in self.merchant_patterns:
            self.merchant_patterns[merchant_name] = []
        self.merchant_patterns[merchant_name].extend(patterns)
        logger.info(f"Added patterns for merchant: {merchant_name}")


# Global instance
_merchant_extractor = None


def get_merchant_extractor() -> MerchantExtractor:
    """Get singleton instance of MerchantExtractor."""
    global _merchant_extractor
    if _merchant_extractor is None:
        _merchant_extractor = MerchantExtractor()
    return _merchant_extractor

