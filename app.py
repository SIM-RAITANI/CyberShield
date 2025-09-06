from flask import Flask, render_template, request, redirect, url_for, jsonify
import datetime
import json
import re
from collections import Counter
import logging
import os
import tempfile
from config import DRUG_KEYWORDS
from models import NormalizedPost
from collector import TelegramCollector, InstagramCollector
from telegram_real import TelegramRealCollector
from instagram_real import InstagramRealCollector
from preprocessor import Preprocessor
from analyzer import ContentAnalyzer # Import the new ContentAnalyzer
from dataset_generator import generate_synthetic_dataset # Import the dataset generator
from graph_linker import GraphLinker # Import the GraphLinker
from database import DatabaseManager # Import the DatabaseManager
from elasticsearch_manager import ElasticsearchManager # Import the ElasticsearchManager
from neo4j_manager import Neo4jManager # Import the Neo4jManager
from alert_manager import AlertManager # Import the AlertManager
from bot_detector import BotDetector # Import the BotDetector
from stego_integration import stego_detector, analyze_uploaded_file, analyze_directory
from tracenet_integration import contact_investigator, investigate_contact, investigate_honeypot_contacts
import uuid
from typing import List
import random

app = Flask(__name__)

# Configure logging
log_file = 'honeypot.log'
logging.basicConfig(
    filename=log_file,
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

# Create log file if it doesn't exist
if not os.path.exists(log_file):
    with open(log_file, 'w') as f:
        f.write(f"# Honeypot Log File Created: {datetime.datetime.now()}\n")

# Initialize database manager
db_manager = DatabaseManager()

# Initialize Elasticsearch manager
es_manager = ElasticsearchManager()

# Initialize Neo4j manager
neo4j_manager = Neo4jManager()
neo4j_manager.create_constraints()

# Initialize alert manager
alert_manager = AlertManager(
    smtp_server=os.getenv('SMTP_SERVER'),
    smtp_port=int(os.getenv('SMTP_PORT', '587')),
    email_user=os.getenv('EMAIL_USER'),
    email_password=os.getenv('EMAIL_PASSWORD'),
    slack_webhook_url=os.getenv('SLACK_WEBHOOK_URL'),
    alert_email_recipients=os.getenv('ALERT_EMAIL_RECIPIENTS', '').split(',') if os.getenv('ALERT_EMAIL_RECIPIENTS') else []
)

# Initialize bot detector
bot_detector = BotDetector()

# Fallback in-memory storage (used if database is not available)
logs = []
flagged_messages = []
keyword_stats = Counter()

# Simulated Kafka topic for raw posts
raw_posts_topic: List[NormalizedPost] = []
# Simulated Kafka topic for normalized posts
normalized_posts_topic: List[NormalizedPost] = []

def publish_to_raw_posts_topic(post: NormalizedPost):
    """Simulates publishing a NormalizedPost to the raw_posts_topic."""
    raw_posts_topic.append(post)
    logging.info(f"Published post {post.id} from {post.source} to raw_posts_topic.")

def detect_keywords(message):
    """Detect drug-related keywords in messages"""
    if not message:
        return []
    
    message_lower = message.lower()
    detected = []
    
    for keyword in DRUG_KEYWORDS:
        if keyword in message_lower:
            detected.append(keyword)
    
    return detected

def log_activity(message, ip, user_agent, referrer=None):
    """Enhanced logging with more details"""
    try:
        timestamp = datetime.datetime.now()
        log_entry = {
            "message": message,
            "ip": ip,
            "user_agent": user_agent,
            "referrer": referrer,
            "time": timestamp.strftime("%Y-%m-%d %H:%M:%S"),
            "timestamp": timestamp.isoformat()
        }
        
        # Check for keywords
        detected_keywords = detect_keywords(message)
        if detected_keywords:
            log_entry["keywords"] = detected_keywords
            log_entry["flagged"] = True
            
            # Update keyword statistics
            for keyword in detected_keywords:
                keyword_stats[keyword] += 1
            
            # Log to file
            logging.warning(f"FLAGGED MESSAGE from {ip}: {message} (Keywords: {detected_keywords})")
        else:
            log_entry["flagged"] = False
            logging.info(f"Message from {ip}: {message}")
        
        # Store in database (with fallback to in-memory)
        db_log_id = db_manager.insert_log(log_entry)
        if db_log_id:
            # Successfully stored in database
            # Also index in Elasticsearch for faster search
            es_manager.index_log(log_entry)
        else:
            # Fallback to in-memory storage
            logs.append(log_entry)
            if log_entry["flagged"]:
                flagged_messages.append(log_entry)
            
            # Keep only last 1000 logs to prevent memory issues
            if len(logs) > 1000:
                logs.pop(0)
            
            # Keep only last 500 flagged messages
            if len(flagged_messages) > 500:
                flagged_messages.pop(0)
            
    except Exception as e:
        logging.error(f"Error in log_activity: {str(e)}")

telegram_collector = TelegramCollector()
instagram_collector = InstagramCollector() # Initialize InstagramCollector

# Initialize real Telegram collector (optional, requires API credentials)
telegram_real_collector = None
try:
    # These should be set via environment variables
    BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')
    API_ID = int(os.getenv('TELEGRAM_API_ID', '0'))
    API_HASH = os.getenv('TELEGRAM_API_HASH')
    PHONE_NUMBER = os.getenv('TELEGRAM_PHONE_NUMBER')
    
    if BOT_TOKEN and API_ID and API_HASH and PHONE_NUMBER:
        telegram_real_collector = TelegramRealCollector(BOT_TOKEN, API_ID, API_HASH, PHONE_NUMBER)
        logging.info("Real Telegram collector initialized (credentials provided)")
    else:
        logging.info("Real Telegram collector not initialized (missing credentials)")
except Exception as e:
    logging.warning(f"Real Telegram collector not available: {e}")

# Initialize real Instagram collector (optional, requires credentials)
instagram_real_collector = None
try:
    # These should be set via environment variables
    INSTAGRAM_USERNAME = os.getenv('INSTAGRAM_USERNAME')
    INSTAGRAM_PASSWORD = os.getenv('INSTAGRAM_PASSWORD')
    
    if INSTAGRAM_USERNAME and INSTAGRAM_PASSWORD:
        instagram_real_collector = InstagramRealCollector(INSTAGRAM_USERNAME, INSTAGRAM_PASSWORD)
        if instagram_real_collector.initialize():
            logging.info("Real Instagram collector initialized (credentials provided)")
        else:
            instagram_real_collector = None
            logging.warning("Real Instagram collector initialization failed")
    else:
        logging.info("Real Instagram collector not initialized (missing credentials)")
except Exception as e:
    logging.warning(f"Real Instagram collector not available: {e}")

preprocessor = Preprocessor()
analyzer = ContentAnalyzer() # Initialize the ContentAnalyzer
graph_linker = GraphLinker() # Initialize the GraphLinker

# Train model on startup if not already trained
if not analyzer.classifier or not analyzer.vectorizer:
    print("Training NLP model... This may take a moment.")
    synthetic_dataset = generate_synthetic_dataset(num_samples=500) # Use the dataset generator
    analyzer.train_model(synthetic_dataset)

@app.route('/simulate_collection_and_preprocess')
def simulate_collection_and_preprocess():
    # Choose collector based on availability
    if telegram_real_collector and random.random() < 0.2: # 20% chance for real Telegram if available
        print("Using real Telegram collector...")
        # Note: This would need to be async in a real implementation
        # For now, fall back to simulated collection
        current_collector = telegram_collector
        print("Falling back to simulated Telegram collection...")
    elif instagram_real_collector and random.random() < 0.2: # 20% chance for real Instagram if available
        print("Using real Instagram collector...")
        # Note: This would need to be async in a real implementation
        # For now, fall back to simulated collection
        current_collector = instagram_collector
        print("Falling back to simulated Instagram collection...")
    elif random.random() < 0.5: # 50% chance for simulated Telegram, 50% for Instagram
        current_collector = telegram_collector
        print("Simulating Telegram collection...")
    else:
        current_collector = instagram_collector
        print("Simulating Instagram collection...")

    # 1. Simulate collection
    collected_posts = current_collector.simulate_collection(num_posts=random.randint(5, 15))
    for post in collected_posts:
        publish_to_raw_posts_topic(post)
    
    # 2. Process posts from raw_posts_topic and move to normalized_posts_topic
    while raw_posts_topic:
        raw_post = raw_posts_topic.pop(0) # Consume from raw topic
        processed_post = preprocessor.process_post(raw_post)
        normalized_posts_topic.append(processed_post) # Publish to normalized topic
        logging.info(f"Processed post {processed_post.id} and moved to normalized_posts_topic.")

        # Use ContentAnalyzer to predict if the post is drug-related
        analysis_result = analyzer.predict(processed_post.text)

        # Bot detection analysis
        bot_analysis = bot_detector.analyze_message(
            processed_post.text, 
            processed_post.channel_id, 
            processed_post.timestamp
        )
        
        # Add bot detection results to analysis
        analysis_result['bot_analysis'] = bot_analysis

        # Integrate into existing log system for dashboard display
        # This part bridges the new data flow with the existing Flask app's display logic
        log_entry = {
            "message": processed_post.text,
            "ip": "SIMULATED_IP_" + str(uuid.uuid4())[:8], # Simulated IP
            "user_agent": "Simulated Agent",
            "referrer": processed_post.source,
            "time": datetime.datetime.fromisoformat(processed_post.timestamp).strftime("%Y-%m-%d %H:%M:%S"),
            "timestamp": processed_post.timestamp,
            "keywords": analysis_result.get("drug_terms", []), # Use drug_terms from analyzer
            "phones": processed_post.phones,
            "emails": processed_post.emails,
            "urls": processed_post.urls,
            "flagged": analysis_result["is_drug_related"], # Use analyzer's prediction
            "confidence": analysis_result["confidence"],
            "reason": analysis_result["reason"],
            "intent": analysis_result.get("intent", "unknown"),
            "bot_analysis": bot_analysis
        }
        # Store in database (with fallback to in-memory)
        db_log_id = db_manager.insert_log(log_entry)
        if db_log_id:
            # Successfully stored in database
            # Also index in Elasticsearch for faster search
            es_manager.index_log(log_entry)
        else:
            # Fallback to in-memory storage
            logs.append(log_entry)
            if log_entry["flagged"]:
                flagged_messages.append(log_entry)
                for keyword in log_entry["keywords"]:
                    keyword_stats[keyword] += 1

        # Store normalized post in database
        db_manager.insert_normalized_post(processed_post)

        # Implement enhanced alert mechanism for high-confidence flags
        if analysis_result["is_drug_related"] and analysis_result["confidence"] > 0.8: # Threshold for high confidence
            bot_info = ""
            if bot_analysis.get("is_likely_bot", False):
                bot_info = f" [BOT DETECTED - Confidence: {bot_analysis.get('bot_confidence', 0):.2f}]"
            
            alert_message = f"🚨 ALERT! High confidence drug-related post detected from {processed_post.source} Channel: {processed_post.channel_name} ({processed_post.channel_id}). Confidence: {analysis_result["confidence"]:.2f}. Reason: {analysis_result["reason"]}. Text: {processed_post.text}{bot_info}"
            print(alert_message) # Print to console
            logging.warning(alert_message)
            
            # Send enhanced alert via email/Slack
            post_data = {
                "id": processed_post.id,
                "source": processed_post.source,
                "channel_name": processed_post.channel_name,
                "channel_id": processed_post.channel_id,
                "text": processed_post.text,
                "phones": processed_post.phones,
                "emails": processed_post.emails,
                "urls": processed_post.urls,
                "timestamp": processed_post.timestamp,
                "bot_analysis": bot_analysis
            }
            
            alert_manager.send_drug_detection_alert(post_data, analysis_result)

        # Link entities in both in-memory graph and Neo4j
        graph_linker.link_entities_from_post(processed_post, analysis_result)
        neo4j_manager.link_entities_from_post(processed_post, analysis_result)
        
    return jsonify({"status": "success", "message": f"{len(collected_posts)} posts collected and preprocessed."}), 200

@app.route('/')
def dealer_ad():
    return render_template("dealer_ad.html")

@app.route('/bait')
def bait():
    return render_template("bait.html")

@app.route('/chat', methods=["GET", "POST"])
def chat():
    if request.method == "POST":
        message = request.form.get("message")
        if message:
            # Detect keywords first
            detected_keywords = detect_keywords(message)
            log_activity(
                message=message,
                ip=request.remote_addr,
                user_agent=request.headers.get('User-Agent', 'Unknown'),
                referrer=request.headers.get('Referer')
            )
        return redirect(url_for("chat"))
    return render_template("chat.html", logs=logs[-20:])  # Show last 20 messages

@app.route('/logs')
def show_logs():
    # Convert to lists to avoid generator issues
    logs_list = list(logs) if hasattr(logs, '__iter__') else logs
    flagged_list = list(flagged_messages) if hasattr(flagged_messages, '__iter__') else flagged_messages
    return render_template("logs.html", logs=logs_list, flagged=flagged_list)

@app.route('/dashboard')
def dashboard():
    return render_template("dashboard.html")

@app.route('/chat_log')
def chat_log():
    """API endpoint for dashboard data"""
    try:
        # Try to get data from Elasticsearch first, then database, then in-memory
        es_logs = es_manager.search_flagged_only(50)
        es_stats = es_manager.get_stats()
        es_keyword_stats = es_manager.get_keyword_aggregations(20)
        
        if es_logs:
            # Use Elasticsearch data
            return jsonify({
                "chat": es_logs,
                "flagged": es_logs,  # ES search already returns flagged only
                "stats": es_keyword_stats,
                "total_messages": es_stats.get("total_messages", 0),
                "flagged_count": es_stats.get("flagged_count", 0),
                "unique_ips": es_stats.get("unique_ips", 0),
                "normalized_posts": [post.raw_json for post in normalized_posts_topic[-50:]],
                "entity_graph": graph_linker.get_graph_data()
            })
        
        # Try database as fallback
        db_logs = db_manager.get_logs(50)
        db_flagged = db_manager.get_flagged_messages(50)
        db_keyword_stats = db_manager.get_keyword_stats()
        db_normalized_posts = db_manager.get_normalized_posts(50)
        db_unique_ips = db_manager.get_unique_ips_count()
        
        if db_logs:
            # Use database data
            return jsonify({
                "chat": db_logs,
                "flagged": db_flagged,
                "stats": db_keyword_stats,
                "total_messages": len(db_logs),
                "flagged_count": len(db_flagged),
                "unique_ips": db_unique_ips,
                "normalized_posts": [post["raw_json"] for post in db_normalized_posts],
                "entity_graph": graph_linker.get_graph_data()
            })
        else:
            # Fallback to in-memory data
            return jsonify({
                "chat": logs[-50:],  # Last 50 messages
                "flagged": flagged_messages[-50:],  # Last 50 flagged messages
                "stats": dict(keyword_stats.most_common(20)),  # Top 20 keywords
                "total_messages": len(logs),
                "flagged_count": len(flagged_messages),
                "unique_ips": len(set(log["ip"] for log in logs)),
                "normalized_posts": [post.raw_json for post in normalized_posts_topic[-50:]],
                "entity_graph": graph_linker.get_graph_data()
            })
    except Exception as e:
        logging.error(f"Error in chat_log endpoint: {str(e)}")
        return jsonify({"error": "Internal server error"}), 500

@app.route('/graph_data')
def get_graph_data():
    try:
        # Try Neo4j first, fallback to in-memory graph
        neo4j_data = neo4j_manager.get_graph_data()
        if neo4j_data["nodes"]:
            return jsonify(neo4j_data)
        else:
            return jsonify(graph_linker.get_graph_data())
    except Exception as e:
        logging.error(f"Error in get_graph_data endpoint: {str(e)}")
        return jsonify({"error": "Internal server error"}), 500

@app.route('/graph_mermaid')
def get_graph_mermaid():
    try:
        mermaid_diagram = graph_linker.to_mermaid()
        return jsonify({"mermaid": mermaid_diagram})
    except Exception as e:
        logging.error(f"Error in get_graph_mermaid endpoint: {str(e)}")
        return jsonify({"error": "Internal server error"}), 500

@app.route('/bot_analysis')
def bot_analysis():
    """API endpoint for bot detection analysis"""
    try:
        summary = bot_detector.get_bot_summary()
        return jsonify(summary)
    except Exception as e:
        logging.error(f"Error in bot_analysis endpoint: {str(e)}")
        return jsonify({"error": "Internal server error"}), 500

@app.route('/analytics')
def analytics():
    return render_template("analytics.html")

@app.route('/map')
def map_view():
    return render_template("map.html")

@app.route('/telegram')
def telegram():
    return render_template("telegram.html")

@app.route('/instagram')
def instagram():
    return render_template("instagram.html")

@app.route('/telegram_ad')
def telegram_ad():
    return render_template("telegram_ad.html")

@app.route('/ad')
def ad():
    return render_template("ad.html")

@app.route('/stego')
def stego_detection():
    """Steganography detection interface"""
    return render_template("stego.html")

@app.route('/stego_advanced')
def stego_advanced():
    """Advanced steganography suite interface"""
    return render_template("stego_advanced.html")

@app.route('/tracenet')
def tracenet_investigation():
    """TraceNet contact investigation interface"""
    return render_template("tracenet.html")

@app.route('/upload_stego', methods=['POST'])
def upload_stego_file():
    """Handle file upload for steganography detection"""
    try:
        if 'file' not in request.files:
            return jsonify({"error": "No file uploaded"}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({"error": "No file selected"}), 400
        
        # Save uploaded file temporarily
        filename = file.filename
        file_path = os.path.join(tempfile.gettempdir(), filename)
        file.save(file_path)
        
        # Analyze for steganography
        result = analyze_uploaded_file(file_path)
        
        # Clean up temp file
        os.remove(file_path)
        
        return jsonify({
            "success": True,
            "filename": filename,
            "detection_result": result
        })
        
    except Exception as e:
        logging.error(f"Error in stego file upload: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/investigate_contact', methods=['POST'])
def investigate_contact_endpoint():
    """Investigate a contact using TraceNet"""
    try:
        data = request.get_json()
        contact = data.get('contact', '').strip()
        contact_type = data.get('contact_type', 'auto')
        
        if not contact:
            return jsonify({"error": "No contact provided"}), 400
        
        # Investigate the contact
        result = investigate_contact(contact, contact_type)
        
        return jsonify({
            "success": True,
            "contact": contact,
            "investigation_result": result
        })
        
    except Exception as e:
        logging.error(f"Error in contact investigation: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/investigate_honeypot_contacts')
def investigate_honeypot_contacts_endpoint():
    """Investigate all contacts found in honeypot logs"""
    try:
        # Get recent logs
        recent_logs = logs[-100:] if logs else []
        
        # Investigate contacts from logs
        investigation_results = investigate_honeypot_contacts(recent_logs)
        
        return jsonify({
            "success": True,
            "total_contacts_found": len(investigation_results),
            "investigation_results": investigation_results
        })
        
    except Exception as e:
        logging.error(f"Error investigating honeypot contacts: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/stego_encrypt', methods=['POST'])
def stego_encrypt():
    """Encrypt message or file into host file"""
    try:
        if 'host_file' not in request.files:
            return jsonify({"error": "No host file uploaded"}), 400
        
        host_file = request.files['host_file']
        output_file = request.form.get('output_file', 'stego_output.png')
        method = request.form.get('method', 'message')
        
        if host_file.filename == '':
            return jsonify({"error": "No host file selected"}), 400
        
        # Save host file temporarily
        host_filename = host_file.filename
        host_path = os.path.join(tempfile.gettempdir(), host_filename)
        host_file.save(host_path)
        
        # Determine file type
        file_ext = os.path.splitext(host_filename)[1].lower()
        if file_ext in ['.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.gif']:
            file_type = 'image'
        elif file_ext in ['.wav', '.mp3']:
            file_type = 'audio'
        else:
            return jsonify({"error": "Unsupported file type"}), 400
        
        # Create output path
        output_path = os.path.join(tempfile.gettempdir(), output_file)
        
        # Import stego classes
        from multi_stego_cli import ImageSteg, AudioSteg
        
        if method == 'message':
            message = request.form.get('message', '')
            if not message:
                return jsonify({"error": "No message provided"}), 400
            
            if file_type == 'image':
                ImageSteg.encrypt(input_file=host_path, message=message, output_file=output_path)
            else:  # audio
                AudioSteg.encrypt(input_file=host_path, message=message, output_file=output_path)
        else:  # file hiding
            if 'hide_file' not in request.files:
                return jsonify({"error": "No file to hide provided"}), 400
            
            hide_file = request.files['hide_file']
            if hide_file.filename == '':
                return jsonify({"error": "No file to hide selected"}), 400
            
            hide_filename = hide_file.filename
            hide_path = os.path.join(tempfile.gettempdir(), hide_filename)
            hide_file.save(hide_path)
            
            if file_type == 'image':
                ImageSteg.encrypt_file(input_file=host_path, hidden_file=hide_path, output_file=output_path)
            else:  # audio
                AudioSteg.encrypt_file(input_file=host_path, hidden_file=hide_path, output_file=output_path)
        
        # Clean up temp files
        os.remove(host_path)
        if method == 'file':
            os.remove(hide_path)
        
        return jsonify({
            "success": True,
            "output_file": output_file,
            "message": "Encryption completed successfully"
        })
        
    except Exception as e:
        logging.error(f"Error in stego encryption: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/stego_decrypt', methods=['POST'])
def stego_decrypt():
    """Decrypt hidden content from steganographic file"""
    try:
        if 'stego_file' not in request.files:
            return jsonify({"error": "No steganographic file uploaded"}), 400
        
        stego_file = request.files['stego_file']
        output_file = request.form.get('output_file', 'extracted_content.txt')
        
        if stego_file.filename == '':
            return jsonify({"error": "No steganographic file selected"}), 400
        
        # Save stego file temporarily
        stego_filename = stego_file.filename
        stego_path = os.path.join(tempfile.gettempdir(), stego_filename)
        stego_file.save(stego_path)
        
        # Determine file type
        file_ext = os.path.splitext(stego_filename)[1].lower()
        if file_ext in ['.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.gif']:
            file_type = 'image'
        elif file_ext in ['.wav', '.mp3']:
            file_type = 'audio'
        else:
            return jsonify({"error": "Unsupported file type"}), 400
        
        # Create output path
        output_path = os.path.join(tempfile.gettempdir(), output_file)
        
        # Import stego classes
        from multi_stego_cli import ImageSteg, AudioSteg
        
        extracted_content = None
        if file_type == 'image':
            extracted_content = ImageSteg.decrypt_to_binary(stego_path)
        else:  # audio
            extracted_content = AudioSteg.decrypt_to_binary(stego_path)
        
        # Clean up temp file
        os.remove(stego_path)
        
        if extracted_content:
            # Convert bytes to string for JSON serialization
            try:
                content_str = extracted_content.decode('utf-8', errors='ignore')
            except:
                content_str = str(extracted_content)[:200] + "..." if len(str(extracted_content)) > 200 else str(extracted_content)
            
            return jsonify({
                "success": True,
                "extracted_content": content_str,
                "has_content": True,
                "message": "Content extracted successfully"
            })
        else:
            return jsonify({
                "success": True,
                "extracted_content": None,
                "has_content": False,
                "message": "No hidden content found"
            })
        
    except Exception as e:
        logging.error(f"Error in stego decryption: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/stego_batch', methods=['POST'])
def stego_batch():
    """Batch process directory for steganography analysis"""
    try:
        data = request.get_json()
        directory = data.get('directory', '')
        process_type = data.get('type', 'analyze')
        
        if not directory:
            return jsonify({"error": "No directory specified"}), 400
        
        if not os.path.exists(directory):
            return jsonify({"error": "Directory does not exist"}), 400
        
        # Use the existing batch analyze function
        results = analyze_directory(directory)
        
        return jsonify({
            "success": True,
            "processed_count": len(results),
            "results": results
        })
        
    except Exception as e:
        logging.error(f"Error in stego batch processing: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/stego_analysis')
def stego_analysis_data():
    """Get steganography analysis data for dashboard"""
    try:
        # This would typically come from a database or file system
        # For now, return sample data
        return jsonify({
            "total_files_analyzed": 0,
            "steganography_detected": 0,
            "recent_detections": []
        })
        
    except Exception as e:
        logging.error(f"Error getting stego analysis data: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/tracenet_analysis')
def tracenet_analysis_data():
    """Get TraceNet analysis data for dashboard"""
    try:
        summary = contact_investigator.get_investigation_summary()
        return jsonify({
            "success": True,
            "summary": summary
        })
        
    except Exception as e:
        logging.error(f"Error getting tracenet analysis data: {e}")
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    print("🚨 Starting Honeypot Intelligence System...")
    print("📊 Dashboard available at: http://localhost:5000/dashboard")
    print("📝 Logs available at: http://localhost:5000/logs")
    print("📈 Analytics available at: http://localhost:5000/analytics")
    print("🌍 Map view available at: http://localhost:5000/map")
    print("💬 Chat interface available at: http://localhost:5000/chat")
    print("📱 Telegram interface available at: http://localhost:5000/telegram")
    print("📸 Instagram interface available at: http://localhost:5000/instagram")
    print("🔥 Main advertisement at: http://localhost:5000/")
    print("\n⚠️  WARNING: This is a honeypot system for educational purposes only!")
    print("🚨 All captured data is logged and analyzed for potential illegal activity.")
    
    app.run(debug=True, host='0.0.0.0', port=5000)
