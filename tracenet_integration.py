#!/usr/bin/env python3
"""
TraceNet Integration for Honeypot System
Integrates contact investigation functionality for analyzing captured contacts
"""

import os
import logging
import tempfile
from typing import Dict, List, Optional
from datetime import datetime

# Import TraceNet classes from main.py
import sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

try:
    from main import CompleteContactInvestigator, QueryResult, QueryStatus, ContactType
except ImportError:
    logging.error("Could not import TraceNet classes from main.py")
    CompleteContactInvestigator = None

class ContactInvestigator:
    """Integrates TraceNet contact investigation with honeypot system"""
    
    def __init__(self):
        self.investigator = CompleteContactInvestigator() if CompleteContactInvestigator else None
        self.investigation_results = []
        
    def investigate_contact(self, contact: str, contact_type: str = None) -> Dict:
        """
        Investigate a single contact using TraceNet
        
        Args:
            contact: The contact to investigate (username, email, or phone)
            contact_type: Type of contact ('username', 'email', 'phone', 'auto')
            
        Returns:
            Dictionary with investigation results
        """
        result = {
            'contact': contact,
            'contact_type': contact_type,
            'investigation_complete': False,
            'platforms_found': [],
            'total_platforms': 0,
            'risk_score': 0.0,
            'details': {},
            'error': None
        }
        
        if not self.investigator:
            result['error'] = "TraceNet investigator not available"
            return result
        
        try:
            # Auto-detect contact type if not specified
            if not contact_type or contact_type == 'auto':
                contact_type = self._detect_contact_type(contact)
            
            result['contact_type'] = contact_type
            
            # Perform investigation based on type
            if contact_type == 'username':
                investigation_results = self.investigator.investigate_username(contact)
            elif contact_type == 'email':
                investigation_results = self.investigator.investigate_email(contact)
            elif contact_type == 'phone':
                investigation_results = self.investigator.investigate_phone(contact)
            else:
                result['error'] = f"Unsupported contact type: {contact_type}"
                return result
            
            # Process results
            result = self._process_investigation_results(result, investigation_results)
            
        except Exception as e:
            logging.error(f"Error investigating contact {contact}: {e}")
            result['error'] = str(e)
            
        return result
    
    def _detect_contact_type(self, contact: str) -> str:
        """Auto-detect contact type based on format"""
        contact = contact.strip()
        
        if '@' in contact and '.' in contact.split('@')[1]:
            return 'email'
        elif contact.startswith('+') or contact.replace('-', '').replace('(', '').replace(')', '').replace(' ', '').isdigit():
            return 'phone'
        else:
            return 'username'
    
    def _process_investigation_results(self, result: Dict, investigation_results: List[QueryResult]) -> Dict:
        """Process TraceNet investigation results"""
        result['investigation_complete'] = True
        result['total_platforms'] = len(investigation_results)
        
        platforms_found = []
        risk_factors = []
        
        for query_result in investigation_results:
            platform_info = {
                'platform': query_result.site_name,
                'status': query_result.status.value,
                'url': query_result.site_url_user,
                'response_time': query_result.response_time,
                'http_status': query_result.http_status,
                'additional_info': query_result.additional_info
            }
            
            # Track found platforms
            if query_result.status in [QueryStatus.CLAIMED, QueryStatus.VALID]:
                platforms_found.append(platform_info)
                risk_factors.append(f"Found on {query_result.site_name}")
            
            # Track suspicious indicators
            if query_result.status == QueryStatus.WAF:
                risk_factors.append(f"WAF detected on {query_result.site_name}")
            elif query_result.additional_info and 'breach' in query_result.additional_info.lower():
                risk_factors.append(f"Data breach detected: {query_result.additional_info}")
        
        result['platforms_found'] = platforms_found
        result['details']['risk_factors'] = risk_factors
        result['details']['total_found'] = len(platforms_found)
        
        # Calculate risk score (0-1)
        risk_score = 0.0
        if platforms_found:
            risk_score += 0.3  # Base risk for having online presence
            risk_score += min(len(platforms_found) * 0.1, 0.4)  # More platforms = higher risk
            risk_score += min(len(risk_factors) * 0.1, 0.3)  # Risk factors increase score
        
        result['risk_score'] = min(risk_score, 1.0)
        
        return result
    
    def investigate_multiple_contacts(self, contacts: List[str]) -> List[Dict]:
        """Investigate multiple contacts"""
        results = []
        
        for contact in contacts:
            try:
                result = self.investigate_contact(contact)
                results.append(result)
            except Exception as e:
                logging.error(f"Error investigating contact {contact}: {e}")
                results.append({
                    'contact': contact,
                    'error': str(e),
                    'investigation_complete': False
                })
        
        return results
    
    def investigate_from_honeypot_data(self, honeypot_logs: List[Dict]) -> List[Dict]:
        """Extract and investigate contacts from honeypot logs"""
        contacts = set()
        
        # Extract contacts from logs
        for log in honeypot_logs:
            message = log.get('message', '')
            
            # Extract emails
            import re
            email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
            emails = re.findall(email_pattern, message)
            contacts.update(emails)
            
            # Extract phone numbers
            phone_pattern = r'\b(?:\+\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b'
            phones = re.findall(phone_pattern, message)
            contacts.update(phones)
            
            # Extract usernames (basic pattern)
            username_pattern = r'@(\w+)'
            usernames = re.findall(username_pattern, message)
            contacts.update(usernames)
        
        # Investigate all found contacts
        return self.investigate_multiple_contacts(list(contacts))
    
    def create_investigation_alert(self, contact: str, investigation_result: Dict) -> Dict:
        """Create an alert for high-risk contact investigation"""
        alert = {
            'type': 'CONTACT_INVESTIGATION',
            'contact': contact,
            'timestamp': str(datetime.now()),
            'severity': 'HIGH' if investigation_result.get('risk_score', 0) > 0.7 else 'MEDIUM',
            'details': {
                'contact_type': investigation_result.get('contact_type'),
                'platforms_found': len(investigation_result.get('platforms_found', [])),
                'risk_score': investigation_result.get('risk_score', 0),
                'risk_factors': investigation_result.get('details', {}).get('risk_factors', [])
            }
        }
        
        return alert
    
    def get_investigation_summary(self) -> Dict:
        """Get summary of all investigations performed"""
        if not self.investigation_results:
            return {
                'total_investigated': 0,
                'high_risk_contacts': 0,
                'platforms_discovered': 0,
                'average_risk_score': 0.0
            }
        
        total_investigated = len(self.investigation_results)
        high_risk_contacts = sum(1 for r in self.investigation_results if r.get('risk_score', 0) > 0.7)
        platforms_discovered = sum(len(r.get('platforms_found', [])) for r in self.investigation_results)
        average_risk_score = sum(r.get('risk_score', 0) for r in self.investigation_results) / total_investigated
        
        return {
            'total_investigated': total_investigated,
            'high_risk_contacts': high_risk_contacts,
            'platforms_discovered': platforms_discovered,
            'average_risk_score': average_risk_score
        }

# Global investigator instance
contact_investigator = ContactInvestigator()

def investigate_contact(contact: str, contact_type: str = None) -> Dict:
    """Convenience function to investigate a single contact"""
    return contact_investigator.investigate_contact(contact, contact_type)

def investigate_honeypot_contacts(honeypot_logs: List[Dict]) -> List[Dict]:
    """Convenience function to investigate contacts from honeypot data"""
    return contact_investigator.investigate_from_honeypot_data(honeypot_logs)

# Example usage and testing
if __name__ == "__main__":
    # Test the contact investigator
    investigator = ContactInvestigator()
    
    print("🔍 TraceNet Contact Investigation System")
    print("=" * 50)
    
    # Test with sample contacts
    test_contacts = [
        "test@example.com",
        "@testuser",
        "+1234567890"
    ]
    
    for contact in test_contacts:
        print(f"\nInvestigating: {contact}")
        result = investigator.investigate_contact(contact)
        print(f"  Type: {result.get('contact_type')}")
        print(f"  Platforms found: {len(result.get('platforms_found', []))}")
        print(f"  Risk score: {result.get('risk_score', 0):.2f}")
        if result.get('error'):
            print(f"  Error: {result['error']}")
    
    # Get summary
    summary = investigator.get_investigation_summary()
    print(f"\nInvestigation Summary:")
    print(f"  Total investigated: {summary['total_investigated']}")
    print(f"  High risk contacts: {summary['high_risk_contacts']}")
    print(f"  Platforms discovered: {summary['platforms_discovered']}")
    print(f"  Average risk score: {summary['average_risk_score']:.2f}")
