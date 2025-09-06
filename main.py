#!/usr/bin/env python3
"""
Complete Contact Investigation Tool
Username, Email, and Phone Number Investigation
For Drug Sales Detection Hackathon Project

Based on Sherlock methodology - Educational/Research Purpose Only
"""

import requests
import json
import csv
import time
import sys
import os
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from enum import Enum
from typing import Dict, List, Optional, Tuple
import phonenumbers
from phonenumbers import geocoder, carrier
from pyfiglet import figlet_format
import shutil

cols = shutil.get_terminal_size(fallback=(80, 20)).columns



def print_banner():
    """
    Prints an ASCII art banner for the tool.
    Checks if pyfiglet is installed and provides a fallback if not.
    """
    try:
        from pyfiglet import figlet_format
        cols = shutil.get_terminal_size(fallback=(80, 20)).columns
        art = figlet_format("        Trace Net", font="big", width=cols)
        print("\n==================================================================\n")
        print(art)
        print("==================================================================\n")
    except ImportError:
        print("================================================================")
        print(" MultiStego CLI: Your Steganography Tool ")
        print("================================================================")



class QueryStatus(Enum):
    CLAIMED = "Claimed"
    AVAILABLE = "Available"
    UNKNOWN = "Unknown"
    ILLEGAL = "Illegal"
    WAF = "WAF"
    VALID = "Valid"
    INVALID = "Invalid"

class ContactType(Enum):
    USERNAME = "username"
    EMAIL = "email"
    PHONE = "phone"

@dataclass
class QueryResult:
    contact: str
    contact_type: ContactType
    site_name: str
    site_url_user: str
    status: QueryStatus
    response_time: Optional[float] = None
    http_status: Optional[int] = None
    additional_info: Optional[str] = None

class CompleteContactInvestigator:
    def __init__(self):
        # Site data for usernames
        self.username_sites = {
            "GitHub": {
                "urlMain": "https://github.com",
                "url": "https://github.com/{}",
                "urlProbe": "https://github.com/{}",
                "errorType": "status_code",
                "errorCode": 404,
                "request_method": "GET"
            },
            "Reddit": {
                "urlMain": "https://reddit.com",
                "url": "https://reddit.com/user/{}",
                "urlProbe": "https://reddit.com/user/{}/about.json",
                "errorType": "status_code",
                "errorCode": 404,
                "request_method": "GET"
            },
            "Twitter": {
                "urlMain": "https://twitter.com",
                "url": "https://twitter.com/{}",
                "urlProbe": "https://twitter.com/{}",
                "errorType": "status_code",
                "errorCode": [400, 404],
                "request_method": "GET"
            },
            "Instagram": {
                "urlMain": "https://instagram.com",
                "url": "https://instagram.com/{}",
                "urlProbe": "https://instagram.com/{}",
                "errorType": "status_code",
                "errorCode": 404,
                "request_method": "GET"
            },
            "TikTok": {
                "urlMain": "https://tiktok.com",
                "url": "https://tiktok.com/@{}",
                "urlProbe": "https://tiktok.com/@{}",
                "errorType": "status_code",
                "errorCode": 404,
                "request_method": "GET"
            },
            "Telegram": {
                "urlMain": "https://t.me",
                "url": "https://t.me/{}",
                "urlProbe": "https://t.me/{}",
                "errorType": "status_code",
                "errorCode": 404,
                "request_method": "GET"
            },
            "YouTube": {
                "urlMain": "https://youtube.com",
                "url": "https://youtube.com/c/{}",
                "urlProbe": "https://youtube.com/c/{}",
                "errorType": "status_code",
                "errorCode": 404,
                "request_method": "GET"
            },
            "Discord": {
                "urlMain": "https://discord.com",
                "url": "https://discord.com/users/{}",
                "urlProbe": "https://discord.com/users/{}",
                "errorType": "status_code",
                "errorCode": 404,
                "request_method": "GET"
            },
            "Pinterest": {
                "urlMain": "https://pinterest.com",
                "url": "https://pinterest.com/{}",
                "urlProbe": "https://pinterest.com/{}",
                "errorType": "status_code",
                "errorCode": 404,
                "request_method": "GET"
            },
            "LinkedIn": {
                "urlMain": "https://linkedin.com",
                "url": "https://linkedin.com/in/{}",
                "urlProbe": "https://linkedin.com/in/{}",
                "errorType": "status_code",
                "errorCode": 404,
                "request_method": "GET"
            }
        }
        
        
        self.email_services = {
            "Gravatar": {
                "urlMain": "https://gravatar.com",
                "url": "https://gravatar.com/{}",
                "check_method": "gravatar_hash"
            },
            "HaveIBeenPwned": {
                "urlMain": "https://haveibeenpwned.com",
                "url": "https://haveibeenpwned.com/api/v3/breachedaccount/{}",
                "check_method": "hibp_api"
            },
            "EmailRep": {
                "urlMain": "https://emailrep.io",
                "url": "https://emailrep.io/{}",
                "check_method": "emailrep_api"
            }
        }
        
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64; rv:129.0) Gecko/20100101 Firefox/129.0'
        })
        
        self.results = []
        
        # WAF detection patterns
        self.waf_patterns = [
            r'.loading-spinner{visibility:hidden}body.no-js .challenge-running{display:none}',
            r'<span id="challenge-error-text">',
            r'AwsWafIntegration.forceRefreshToken',
            r'{return l.onPageView}}),Object.defineProperty(r,"perimeterxIdentifiers"'
        ]
    
    def validate_email(self, email: str) -> bool:
        """Validate email format"""
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return re.match(pattern, email) is not None
    
    def validate_phone(self, phone: str) -> Tuple[bool, Optional[str]]:
        """Validate and normalize phone number"""
        try:
            # Clean phone number
            phone_clean = re.sub(r'[^\d+]', '', phone)
            parsed = phonenumbers.parse(phone_clean, None)
            
            if phonenumbers.is_valid_number(parsed):
                normalized = phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.INTERNATIONAL)
                return True, normalized
        except:
            pass
        return False, None
    
    def get_phone_info(self, phone: str) -> Dict[str, str]:
        """Get phone number information"""
        try:
            parsed = phonenumbers.parse(phone, None)
            country = geocoder.description_for_number(parsed, "en")
            carrier_name = carrier.name_for_number(parsed, "en")
            
            return {
                "country": country,
                "carrier": carrier_name,
                "type": "Mobile" if carrier_name else "Landline"
            }
        except:
            return {"country": "Unknown", "carrier": "Unknown", "type": "Unknown"}
    
    def get_gravatar_hash(self, email: str) -> str:
        """Generate Gravatar hash for email"""
        import hashlib
        return hashlib.md5(email.lower().encode()).hexdigest()
    
    def check_username_on_site(self, username: str, site_name: str, site_info: dict, timeout: int = 10) -> QueryResult:
        """Check username existence on a single site"""
        url_user = site_info["url"].format(username)
        url_probe = site_info.get("urlProbe", site_info["url"]).format(username)
        
        try:
            start_time = time.time()
            
            method = site_info.get("request_method", "GET").upper()
            if method == "HEAD":
                response = self.session.head(url_probe, timeout=timeout)
            else:
                response = self.session.get(url_probe, timeout=timeout)
            
            response_time = time.time() - start_time
            
            # Check for WAF
            if hasattr(response, 'text') and any(pattern in response.text for pattern in self.waf_patterns):
                return QueryResult(
                    contact=username,
                    contact_type=ContactType.USERNAME,
                    site_name=site_name,
                    site_url_user=url_user,
                    status=QueryStatus.WAF,
                    response_time=response_time,
                    http_status=response.status_code
                )
            
            
            error_type = site_info["errorType"]
            status = QueryStatus.UNKNOWN
            
            if error_type == "status_code":
                error_codes = site_info.get("errorCode", [])
                if isinstance(error_codes, int):
                    error_codes = [error_codes]
                
                if response.status_code in error_codes:
                    status = QueryStatus.AVAILABLE
                elif 200 <= response.status_code < 300:
                    status = QueryStatus.CLAIMED
                else:
                    status = QueryStatus.AVAILABLE
            
            return QueryResult(
                contact=username,
                contact_type=ContactType.USERNAME,
                site_name=site_name,
                site_url_user=url_user,
                status=status,
                response_time=response_time,
                http_status=response.status_code
            )
            
        except Exception as e:
            return QueryResult(
                contact=username,
                contact_type=ContactType.USERNAME,
                site_name=site_name,
                site_url_user=url_user,
                status=QueryStatus.UNKNOWN,
                additional_info=f"Error: {str(e)}"
            )
    
    def check_email_gravatar(self, email: str) -> QueryResult:
        """Check if email has Gravatar profile"""
        try:
            gravatar_hash = self.get_gravatar_hash(email)
            url = f"https://www.gravatar.com/avatar/{gravatar_hash}?d=404"
            
            start_time = time.time()
            response = self.session.get(url, timeout=10)
            response_time = time.time() - start_time
            
            if response.status_code == 200:
                profile_url = f"https://gravatar.com/{gravatar_hash}"
                return QueryResult(
                    contact=email,
                    contact_type=ContactType.EMAIL,
                    site_name="Gravatar",
                    site_url_user=profile_url,
                    status=QueryStatus.CLAIMED,
                    response_time=response_time,
                    http_status=response.status_code
                )
            else:
                return QueryResult(
                    contact=email,
                    contact_type=ContactType.EMAIL,
                    site_name="Gravatar",
                    site_url_user="",
                    status=QueryStatus.AVAILABLE,
                    response_time=response_time,
                    http_status=response.status_code
                )
        except Exception as e:
            return QueryResult(
                contact=email,
                contact_type=ContactType.EMAIL,
                site_name="Gravatar",
                site_url_user="",
                status=QueryStatus.UNKNOWN,
                additional_info=f"Error: {str(e)}"
            )
    
    def check_email_breach(self, email: str) -> QueryResult:
        """Check if email appears in data breaches (HaveIBeenPwned)"""
        try:
            url = f"https://haveibeenpwned.com/api/v3/breachedaccount/{email}"
            headers = {
                'User-Agent': 'Drug-Detection-Research-Tool',
                'hibp-api-key': 'your-api-key-here'  # You'd need to get a real API key
            }
            
            start_time = time.time()
            response = self.session.get(url, headers=headers, timeout=10)
            response_time = time.time() - start_time
            
            if response.status_code == 200:
                breaches = response.json()
                breach_count = len(breaches) if breaches else 0
                return QueryResult(
                    contact=email,
                    contact_type=ContactType.EMAIL,
                    site_name="HaveIBeenPwned",
                    site_url_user=f"https://haveibeenpwned.com/account/{email}",
                    status=QueryStatus.CLAIMED,
                    response_time=response_time,
                    http_status=response.status_code,
                    additional_info=f"Found in {breach_count} breaches"
                )
            elif response.status_code == 404:
                return QueryResult(
                    contact=email,
                    contact_type=ContactType.EMAIL,
                    site_name="HaveIBeenPwned",
                    site_url_user="",
                    status=QueryStatus.AVAILABLE,
                    response_time=response_time,
                    http_status=response.status_code,
                    additional_info="No breaches found"
                )
            else:
                return QueryResult(
                    contact=email,
                    contact_type=ContactType.EMAIL,
                    site_name="HaveIBeenPwned",
                    site_url_user="",
                    status=QueryStatus.UNKNOWN,
                    additional_info="API limit or error"
                )
        except Exception as e:
            return QueryResult(
                contact=email,
                contact_type=ContactType.EMAIL,
                site_name="HaveIBeenPwned",
                site_url_user="",
                status=QueryStatus.UNKNOWN,
                additional_info=f"Error: {str(e)}"
            )
    
    def investigate_username(self, username: str, timeout: int = 10) -> List[QueryResult]:
        """Investigate username across all platforms"""
        print(f"\n[INFO] Investigating USERNAME: {username}")
        print("-" * 50)
        
        results = []
        
        with ThreadPoolExecutor(max_workers=5) as executor:
            future_to_site = {
                executor.submit(self.check_username_on_site, username, site_name, site_info, timeout): site_name
                for site_name, site_info in self.username_sites.items()
            }
            
            for future in as_completed(future_to_site):
                try:
                    result = future.result()
                    results.append(result)
                    
                    if result.status == QueryStatus.CLAIMED:
                        print(f"[+] {result.site_name}: {result.site_url_user}")
                    elif result.status == QueryStatus.WAF:
                        print(f"[!] {result.site_name}: WAF Detected")
                    else:
                        print(f"[-] {result.site_name}: Not found")
                        
                except Exception as e:
                    print(f"[!] Error checking site: {str(e)}")
                
                time.sleep(0.2)
        
        return results
    
    def investigate_email(self, email: str) -> List[QueryResult]:
        """Investigate email across services"""
        print(f"\n[INFO] Investigating EMAIL: {email}")
        print("-" * 50)
        
        if not self.validate_email(email):
            print(f"[-] Invalid email format: {email}")
            return [QueryResult(
                contact=email,
                contact_type=ContactType.EMAIL,
                site_name="Validation",
                site_url_user="",
                status=QueryStatus.INVALID,
                additional_info="Invalid email format"
            )]
        
        results = []
        
        # Check Gravatar
        gravatar_result = self.check_email_gravatar(email)
        results.append(gravatar_result)
        if gravatar_result.status == QueryStatus.CLAIMED:
            print(f"[+] Gravatar: {gravatar_result.site_url_user}")
        else:
            print(f"[-] Gravatar: No profile found")
        
        time.sleep(1)
        
        # Check breach databases (commented out - requires API key)
        # breach_result = self.check_email_breach(email)
        # results.append(breach_result)
        
        return results
    
    def investigate_phone(self, phone: str) -> List[QueryResult]:
        """Investigate phone number"""
        print(f"\n[INFO] Investigating PHONE: {phone}")
        print("-" * 50)
        
        valid, normalized = self.validate_phone(phone)
        
        if not valid:
            print(f"[-] Invalid phone number format: {phone}")
            return [QueryResult(
                contact=phone,
                contact_type=ContactType.PHONE,
                site_name="Validation",
                site_url_user="",
                status=QueryStatus.INVALID,
                additional_info="Invalid phone format"
            )]
        
        # Get phone info
        phone_info = self.get_phone_info(normalized)
        
        print(f"[+] Phone Info:")
        print(f"    Normalized: {normalized}")
        print(f"    Country: {phone_info['country']}")
        print(f"    Carrier: {phone_info['carrier']}")
        print(f"    Type: {phone_info['type']}")
        
        return [QueryResult(
            contact=phone,
            contact_type=ContactType.PHONE,
            site_name="PhoneValidation",
            site_url_user=normalized,
            status=QueryStatus.VALID,
            additional_info=f"Country: {phone_info['country']}, Carrier: {phone_info['carrier']}, Type: {phone_info['type']}"
        )]
    
    def parse_contact_file(self, filename: str) -> Dict[str, List[str]]:
        """Parse contact file and categorize by type"""
        contacts = {
            'usernames': [],
            'emails': [],
            'phones': []
        }
        
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith('#'):
                        continue
                    
                    # Parse different formats
                    if ':' in line:
                        contact_type, contact_value = line.split(':', 1)
                        contact_type = contact_type.strip().lower()
                        contact_value = contact_value.strip().lstrip('@')
                        
                        if contact_type in ['username', 'user'] and contact_value:
                            contacts['usernames'].append(contact_value)
                        elif contact_type == 'email' and contact_value:
                            contacts['emails'].append(contact_value)
                        elif contact_type == 'phone' and contact_value:
                            contacts['phones'].append(contact_value)
                    else:
                        # Auto-detect contact type
                        if '@' in line and '.' in line.split('@')[1]:
                            contacts['emails'].append(line)
                        elif re.match(r'[\+\d\-\(\)\s]+', line) and len(re.sub(r'[^\d]', '', line)) >= 7:
                            contacts['phones'].append(line)
                        else:
                            contacts['usernames'].append(line)
            
            # Remove duplicates
            for key in contacts:
                contacts[key] = list(set(contacts[key]))
            
            return contacts
            
        except Exception as e:
            print(f"[ERROR] Error parsing file: {e}")
            return contacts
    
    def save_results(self, all_results: List[QueryResult], base_filename: str = "investigation_results"):
        """Save all results in multiple formats"""
        # CSV
        csv_filename = f"{base_filename}.csv"
        try:
            with open(csv_filename, 'w', newline='', encoding='utf-8') as csvfile:
                writer = csv.writer(csvfile)
                writer.writerow([
                    'contact', 'contact_type', 'site_name', 'url_main', 'url_user', 
                    'status', 'http_status', 'response_time_s', 'additional_info'
                ])
                
                for result in all_results:
                    url_main = ""
                    if result.contact_type == ContactType.USERNAME and result.site_name in self.username_sites:
                        url_main = self.username_sites[result.site_name]['urlMain']
                    elif result.contact_type == ContactType.EMAIL and result.site_name in self.email_services:
                        url_main = self.email_services[result.site_name]['urlMain']
                    
                    writer.writerow([
                        result.contact,
                        result.contact_type.value,
                        result.site_name,
                        url_main,
                        result.site_url_user,
                        result.status.value,
                        result.http_status or '',
                        result.response_time or '',
                        result.additional_info or ''
                    ])
            
            print(f"[INFO] CSV results saved to {csv_filename}")
        except Exception as e:
            print(f"[ERROR] Error saving CSV: {e}")
        
        # JSON
        json_filename = f"{base_filename}.json"
        try:
            json_data = []
            for result in all_results:
                json_data.append({
                    'contact': result.contact,
                    'contact_type': result.contact_type.value,
                    'site_name': result.site_name,
                    'url_user': result.site_url_user,
                    'status': result.status.value,
                    'http_status': result.http_status,
                    'response_time': result.response_time,
                    'additional_info': result.additional_info
                })
            
            with open(json_filename, 'w', encoding='utf-8') as f:
                json.dump(json_data, f, indent=2, ensure_ascii=False)
            
            print(f"[INFO] JSON results saved to {json_filename}")
        except Exception as e:
            print(f"[ERROR] Error saving JSON: {e}")
    
    def generate_summary_report(self, all_results: List[QueryResult], contacts: Dict[str, List[str]]):
        """Generate comprehensive summary report"""
        print("\n" + "="*80)
        print("COMPLETE CONTACT INVESTIGATION SUMMARY")
        print("="*80)
        
        print(f"Total Contacts Investigated:")
        print(f"  Usernames: {len(contacts['usernames'])}")
        print(f"  Emails: {len(contacts['emails'])}")
        print(f"  Phone Numbers: {len(contacts['phones'])}")
        
        # Count results by type and status
        username_results = [r for r in all_results if r.contact_type == ContactType.USERNAME]
        email_results = [r for r in all_results if r.contact_type == ContactType.EMAIL]
        phone_results = [r for r in all_results if r.contact_type == ContactType.PHONE]
        
        claimed_usernames = [r for r in username_results if r.status == QueryStatus.CLAIMED]
        valid_emails = [r for r in email_results if r.status in [QueryStatus.CLAIMED, QueryStatus.VALID]]
        valid_phones = [r for r in phone_results if r.status == QueryStatus.VALID]
        
        print(f"\nResults Summary:")
        print(f"  Username Accounts Found: {len(claimed_usernames)}")
        print(f"  Email Profiles Found: {len(valid_emails)}")
        print(f"  Valid Phone Numbers: {len(valid_phones)}")
        
        # Platform statistics
        platform_stats = {}
        for result in username_results:
            site = result.site_name
            if site not in platform_stats:
                platform_stats[site] = {'total': 0, 'found': 0}
            
            platform_stats[site]['total'] += 1
            if result.status == QueryStatus.CLAIMED:
                platform_stats[site]['found'] += 1
        
        print(f"\nPlatform Statistics:")
        for site, stats in sorted(platform_stats.items()):
            if stats['total'] > 0:
                success_rate = (stats['found'] / stats['total']) * 100
                print(f"  {site:12} | Found: {stats['found']:3d} | Total: {stats['total']:3d} | Rate: {success_rate:5.1f}%")

def main():
    print_banner()
    print("="*66)
    print("COMPLETE CONTACT INVESTIGATION TOOL")
    print("Username + Email + Phone Investigation")
    print("For Drug Detection Research - Educational Purpose Only")
    print("="*66)
    print("\nWARNING: Ensure proper authorization for investigations.")
    print("This tool is for legitimate drug detection research only.\n")
    
    # Check for phonenumbers dependency
    try:
        import phonenumbers
    except ImportError:
        print("[ERROR] Missing dependency: phonenumbers")
        print("Install with: pip install phonenumbers")
        return
    
    investigator = CompleteContactInvestigator()
    
    if len(sys.argv) > 1:
        input_file = sys.argv[1]
        print(f"[INFO] Loading contacts from: {input_file}")
        
        contacts = investigator.parse_contact_file(input_file)
        
        total_contacts = sum(len(contacts[key]) for key in contacts)
        if total_contacts == 0:
            print("[ERROR] No valid contacts found in file!")
            return
        
        print(f"[INFO] Found {contacts['usernames'].__len__()} usernames, {contacts['emails'].__len__()} emails, {contacts['phones'].__len__()} phones")
        
        all_results = []
        
        # Investigate usernames
        for username in contacts['usernames']:
            results = investigator.investigate_username(username)
            all_results.extend(results)
            time.sleep(1)
        
        # Investigate emails  
        for email in contacts['emails']:
            results = investigator.investigate_email(email)
            all_results.extend(results)
            time.sleep(1)
        
        # Investigate phones
        for phone in contacts['phones']:
            results = investigator.investigate_phone(phone)
            all_results.extend(results)
            time.sleep(0.5)
        
        # Save results and generate report
        investigator.save_results(all_results)
        investigator.generate_summary_report(all_results, contacts)
        
    else:
        print("Usage:")
        print(f"  {sys.argv[0]} <drug_detection_output.txt>")
        print("\nSupported input formats:")
        print("  username: suspect_user1")
        print("  email: dealer@protonmail.com")
        print("  phone: +1-555-0123")
        print("  Or auto-detection of mixed formats")

if __name__ == "__main__":
    main()
