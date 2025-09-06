DRUG_KEYWORDS = [
    'weed', 'cocaine', 'heroin', 'meth', 'ecstasy', 'lsd', 'marijuana', 'cannabis',
    'crack', 'speed', 'amphetamine', 'opioid', 'fentanyl', 'oxy', 'percocet',
    'vicodin', 'adderall', 'xanax', 'valium', 'klonopin', 'mdma', 'molly',
    'ketamine', 'psilocybin', 'dmt', 'ayahuasca', 'codeine', 'morphine',
    'hydrocodone', 'tramadol', 'buprenorphine', 'suboxone', 'methadone',
    'pills', 'drugs', 'buy', 'sell', 'dealer', 'plug', 'connect', 'hookup', 'score', 'get high',
    'trip', 'roll', 'nod', 'buzz', 'lit', 'faded', 'zoned', 'smacked'
]

# Regex patterns for Named Entity Recognition (NER)
NER_PATTERNS = {
    "DRUG_NAME": [
        r'\b(?:MDMA|LSD|Mephedrone|weed|cocaine|heroin|meth|ecstasy|marijuana|cannabis|crack|speed|amphetamine|opioid|fentanyl|oxy|percocet|vicodin|adderall|xanax|valium|klonopin|molly|ketamine|psilocybin|dmt|ayahuasca|codeine|morphine|hydrocodone|tramadol|buprenorphine|suboxone|methadone)\b',
        r'\bparty pills\b',
        r'\bmagic mushrooms\b'
    ],
    "PHONE_NUMBER": [
        r'\b(?:\+\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b',
        r'\b\d{10}\b' # 10-digit numbers, common in India
    ],
    "EMAIL": [
        r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
    ],
    "TELEGRAM_HANDLE": [
        r'@\w+'
    ],
    "LOCATION": [
        r'\b(?:Mumbai|Delhi|Bangalore|Bengaluru|Chennai|Kolkata|Hyderabad|Ahmedabad|Pune|Surat|Jaipur|Lucknow|Kanpur|Nagpur|Visakhapatnam|Indore|Thane|Bhopal|Patna|Vadodara|Ghaziabad|Ludhiana|Agra|Nashik|Faridabad|Meerut|Rajkot|Varanasi|Srinagar|Aurangabad|Dhanbad|Amritsar|Allahabad|Ranchi|Howrah|Coimbatore|Jabalpur|Gwalior|Vijayawada|Jodhpur|Madurai|Raipur|Kota|Guwahati|Chandigarh|Hubli-Dharwad|Bareilly|Moradabad|Mysore|Gurgaon|Aligarh|Jalandhar|Tiruchirappalli|Bhubaneswar|Salem|Warangal|Guntur|Bhiwandi|Saharanpur|Gorakhpur|Bikaner|Amravati|Noida|Jamshedpur|Bhilai|Cuttack|Firozabad|Kochi|Nellore|Bhavnagar|Dehradun|Durgapur|Asansol|Rourkela|Nanded|Kolhapur|Ajmer|Gulbarga|Jamnagar|Ujjain|Loni|Siliguri|Jhansi|Ulhasnagar|Jammu|Sangli-Miraj & Kupwad|Mangalore|Belgaum|Ambattur|Tirunelveli|Malegaon|Gaya|Jalna|Kurnool|Udaipur|Bellary|Ambala|Muzaffarnagar|Erode|Darbhanga|Panipat|Solapur|Satara|Rampur|Shimla|Kochi)\b',
        r'\bin India\b',
        r'\b(?:Delhi NCR|NCR)\b'
    ],
    "PAYMENT_HANDLE": [
        r'\b(?:UPI|Paytm|GPay|PhonePe|BHIM)\b'
    ]
}
