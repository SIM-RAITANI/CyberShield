from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report
from typing import List, Dict
import random
import numpy as np
import joblib # For saving/loading the model

from dataset_generator import generate_synthetic_dataset
from config import DRUG_KEYWORDS # Assuming DRUG_KEYWORDS is still relevant for a rule-based layer or features

class ContentAnalyzer:
    def __init__(self):
        self.vectorizer = None
        self.classifier = None
        self.model_path = "drug_classifier_model.joblib"
        self.vectorizer_path = "tfidf_vectorizer.joblib"

        self.intent_vectorizer = None
        self.intent_classifier = None
        self.intent_model_path = "intent_classifier_model.joblib"
        self.intent_vectorizer_path = "intent_tfidf_vectorizer.joblib"

    def train_model(self, dataset: List[Dict]):
        texts = [sample["text"] for sample in dataset]
        binary_labels = [sample["label"] for sample in dataset]
        intent_labels = [sample["intent"] for sample in dataset]

        # --- Train Binary Drug Detection Classifier ---
        print("\n--- Training Binary Drug Detection Classifier ---")
        X_train_binary, X_test_binary, y_train_binary, y_test_binary = train_test_split(texts, binary_labels, test_size=0.2, random_state=42)

        self.vectorizer = TfidfVectorizer(stop_words='english', max_features=5000)
        X_train_vec_binary = self.vectorizer.fit_transform(X_train_binary)
        X_test_vec_binary = self.vectorizer.transform(X_test_binary)

        self.classifier = LogisticRegression(random_state=42, solver='liblinear', C=1.0)
        self.classifier.fit(X_train_vec_binary, y_train_binary)

        y_pred_binary = self.classifier.predict(X_test_vec_binary)
        print("Classification Report (Binary Drug Detection):")
        print(classification_report(y_test_binary, y_pred_binary))
        joblib.dump(self.classifier, self.model_path)
        joblib.dump(self.vectorizer, self.vectorizer_path)
        print(f"Binary model saved to {self.model_path}")
        print(f"Binary vectorizer saved to {self.vectorizer_path}")

        # --- Train Intent Classifier (only on drug-related posts for better focus) ---
        print("\n--- Training Intent Classifier ---")
        drug_related_texts = [sample["text"] for sample in dataset if sample["label"] == 1]
        drug_related_intents = [sample["intent"] for sample in dataset if sample["label"] == 1]

        # If no drug-related posts in dataset, skip intent training
        if not drug_related_texts:
            print("No drug-related posts found in dataset for intent classification. Skipping intent model training.")
            return
        
        X_train_intent, X_test_intent, y_train_intent, y_test_intent = train_test_split(drug_related_texts, drug_related_intents, test_size=0.2, random_state=42, stratify=drug_related_intents)

        self.intent_vectorizer = TfidfVectorizer(stop_words='english', max_features=2000) # Smaller feature set for intent
        X_train_vec_intent = self.intent_vectorizer.fit_transform(X_train_intent)
        X_test_vec_intent = self.intent_vectorizer.transform(X_test_intent)

        self.intent_classifier = LogisticRegression(random_state=42, solver='liblinear', C=1.0)
        self.intent_classifier.fit(X_train_vec_intent, y_train_intent)

        y_pred_intent = self.intent_classifier.predict(X_test_vec_intent)
        print("Classification Report (Intent Classification):")
        print(classification_report(y_test_intent, y_pred_intent))
        joblib.dump(self.intent_classifier, self.intent_model_path)
        joblib.dump(self.intent_vectorizer, self.intent_vectorizer_path)
        print(f"Intent model saved to {self.intent_model_path}")
        print(f"Intent vectorizer saved to {self.intent_vectorizer_path}")

    def load_model(self):
        try:
            self.classifier = joblib.load(self.model_path)
            self.vectorizer = joblib.load(self.vectorizer_path)
            self.intent_classifier = joblib.load(self.intent_model_path)
            self.intent_vectorizer = joblib.load(self.intent_vectorizer_path)
            print("All models and vectorizers loaded successfully.")
        except FileNotFoundError:
            print("One or more models/vectorizers not found. Please train the model(s) first.")
            self.classifier = None
            self.vectorizer = None
            self.intent_classifier = None
            self.intent_vectorizer = None

    def predict(self, text: str) -> Dict:
        if not self.classifier or not self.vectorizer:
            return {"is_drug_related": False, "confidence": 0.0, "reason": "Binary classifier not loaded or trained.", "intent": "unknown"}

        text_vec = self.vectorizer.transform([text])
        prediction = self.classifier.predict(text_vec)[0]
        prediction_proba = self.classifier.predict_proba(text_vec)[0]

        confidence = max(prediction_proba)
        is_drug_related = bool(prediction)
        
        predicted_intent = "non_drug"
        if is_drug_related and self.intent_classifier and self.intent_vectorizer:
            try:
                intent_text_vec = self.intent_vectorizer.transform([text])
                predicted_intent = self.intent_classifier.predict(intent_text_vec)[0]
            except Exception as e:
                print(f"Error during intent prediction: {e}")
                predicted_intent = "intent_prediction_error"

        reason = "" # For a simple model, explanation is rudimentary
        if is_drug_related:
            detected_keywords_rule = [kw for kw in DRUG_KEYWORDS if kw in text.lower()]
            if detected_keywords_rule:
                reason = f"Detected keywords: {', '.join(detected_keywords_rule)}"
            else:
                reason = "Detected by ML model (no explicit keyword match)."
        else:
            reason = "No drug-related content detected."

        return {
            "is_drug_related": is_drug_related,
            "confidence": float(confidence),
            "reason": reason,
            "drug_terms": detected_keywords_rule if is_drug_related else [],
            "intent": predicted_intent
        }

if __name__ == "__main__":
    analyzer = ContentAnalyzer()
    
    # Generate a dataset and train the model
    print("Generating synthetic dataset...")
    synthetic_dataset = generate_synthetic_dataset(num_samples=1000) # Increased sample size for better training
    analyzer.train_model(synthetic_dataset)

    # Test predictions
    test_texts = [
        "Selling some ecstasy, DM me.", # Offer
        "Let's grab a coffee tomorrow.", # Non-drug
        "I need some new party pills, whatsapp me.", # Inquiry
        "This is a normal conversation.", # Non-drug
        "What's the price for a gram of cocaine?", # Price negotiation
        "Discreet shipping available worldwide." # Shipping terms
    ]

    for text in test_texts:
        result = analyzer.predict(text)
        print(f"\nText: '{text}'")
        print(f"Prediction: {result}")
