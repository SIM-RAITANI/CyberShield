import random
from typing import List, Dict
from config import DRUG_KEYWORDS

def generate_synthetic_dataset(num_samples: int = 200) -> List[Dict]:
    dataset = []
    positive_samples = [
        "Selling high-quality MDMA, DM for discreet delivery. #party #rave",
        "Best weed in town, contact +919876543210 for prices.",
        "LSD tabs available, very potent. Email lsdking@protonmail.com",
        "Cocaine for sale, urgent requirement? Call 9988776655.",
        "Looking for some new party pills, anyone got a connect?",
        "Mephedrone stock just landed, limited supply. DM me!",
        "Need to score some hash, private message only.",
        "Oxycodone available for serious buyers, discreet shipping.",
        "Special offer on ecstasy, bulk orders get discount. 9123456789",
        "Get your trip on with our premium magic mushrooms. mail@trips.com",
    ]
    negative_samples = [
        "Hello everyone, how's your day going?",
        "Just enjoying some coffee and coding.",
        "What's the weather like in Mumbai today?",
        "Discussion about the latest tech news.",
        "Looking for a new job in software development.",
        "Great movie recommendations for the weekend.",
        "Learning Python for data science, any tips?",
        "Sharing some delicious food recipes.",
        "Planning a trip to the mountains next month.",
        "Remember to stay hydrated!",
        "call me at +911234567890 for information."
    ]

    # Intent classification samples
    intent_samples = {
        "offer": [
            "Selling high-quality MDMA, DM for discreet delivery. #party #rave",
            "New stock of #MDMA just dropped! DM for orders. #rave #party",
            "Best weed in town, contact +919876543210 for prices.",
            "LSD tabs available, very potent. Email lsdking@protonmail.com",
            "Cocaine available for bulk purchase. Contact via secure chat.",
            "Mephedrone (Meow Meow) for discreet buyers. Best quality.",
            "Special offer on ecstasy, bulk orders get discount. 9123456789",
            "Hydrocodone and OxyContin available. DM for rates. #opioids",
        ],
        "inquiry": [
            "Looking for some good weed, who's got the connect? #weed #india",
            "Anyone selling Adderall in Mumbai?",
            "Trying to find some party pills for the weekend.",
            "Need 5 grams of cocaine, urgent. Ping me!",
            "Need to score some hash, private message only.",
            "Where can I find some Molly in Bangalore?",
        ],
        "shipping_terms": [
            "Discreet shipping guaranteed, delivery within 3-5 days.",
            "Can you ship to Chennai? How long does it take?",
            "Only local pickup available, cash on delivery.",
            "International shipping available to select countries.",
            "What are the delivery options?",
        ],
        "price_negotiation": [
            "What's the price for 10 grams of cocaine?",
            "Can you give me a better deal if I buy in bulk?",
            "Is the price negotiable for repeat customers?",
            "Looking for a discount on LSD, what's your best offer?",
            "How much for a kilo of weed?"
        ],
        "non_drug": [
            "Hello everyone, how's your day going?",
            "Just enjoying some coffee and coding.",
            "What's the weather like in Mumbai today?",
            "Discussion about the latest tech news.",
            "Looking for a new job in software development.",
            "Great movie recommendations for the weekend.",
        ]
    }

    for i in range(num_samples):
        # For binary classification
        if i % 2 == 0: # Roughly half positive, half negative
            message = random.choice(positive_samples)
            label = 1 # Drug-related
        else:
            message = random.choice(negative_samples)
            label = 0 # Not drug-related

        # For intent classification, only for drug-related posts or selected non-drug posts
        intent_label = "non_drug"
        if label == 1: # If drug-related, pick a drug-related intent
            intent_label = random.choice(list(intent_samples.keys())[:-1]) # Exclude 'non_drug'
            message = random.choice(intent_samples[intent_label])
        else: # For non-drug related, use non_drug intent
            message = random.choice(intent_samples["non_drug"])

        # Introduce some noise or variations
        if random.random() < 0.3:
            if label == 1:
                message += " Legit seller. Fast delivery."
            else:
                message += " Have a great day."

        # Add some drug keywords to negative samples occasionally to make it harder
        if label == 0 and random.random() < 0.1:
            message += f" BTW, {random.choice(DRUG_KEYWORDS)} is bad."
            
        # Add non-drug keywords to positive samples occasionally to make it harder
        if label == 1 and random.random() < 0.1:
            message += f" Also, looking for {random.choice(negative_samples).split()[random.randint(2,3)]}."

        dataset.append({"text": message, "label": label, "intent": intent_label})
    
    # Add some messages that contain phone numbers, emails, and URLs but are not drug related
    dataset.append({"text": "Contact me at info@example.com or call +1-555-123-4567 for support. Visit our website http://example.com", "label": 0, "intent": "non_drug"})
    dataset.append({"text": "My new phone number is 08012345678, email is test@test.co.in. Check out my blog at https://myblog.io", "label": 0, "intent": "non_drug"})


    return dataset

if __name__ == "__main__":
    synthetic_data = generate_synthetic_dataset(200)
    print(f"Generated {len(synthetic_data)} synthetic data samples.")
    # You can save this to a JSON file for later use
    # import json
    # with open("synthetic_dataset.json", "w") as f:
    #     json.dump(synthetic_data, f, indent=4)
