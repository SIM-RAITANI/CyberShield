#!/usr/bin/env python3
"""
Test script for the Honeypot Intelligence System
This script tests the core functionality without starting the web server
"""

import sys
import os

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_imports():
    """Test if all required modules can be imported"""
    print("🔍 Testing module imports...")
    
    try:
        import app
        print("✅ Flask app imported successfully")
    except ImportError as e:
        print(f"❌ Failed to import Flask app: {e}")
        return False
    
    try:
        from flask import Flask, render_template, request, redirect, url_for, jsonify
        print("✅ Flask components imported successfully")
    except ImportError as e:
        print(f"❌ Failed to import Flask components: {e}")
        return False
    
    return True

def test_keyword_detection():
    """Test the keyword detection functionality"""
    print("\n🔍 Testing keyword detection...")
    
    try:
        import app
        
        # Test messages
        test_messages = [
            "Hello, how are you?",  # Should not flag
            "I need some weed",      # Should flag
            "Looking for cocaine",   # Should flag
            "Just checking prices",  # Should not flag
            "Got any pills?",        # Should flag
            "Regular conversation",  # Should not flag
        ]
        
        for message in test_messages:
            detected = app.detect_keywords(message)
            if detected:
                print(f"🚨 FLAGGED: '{message}' -> Keywords: {detected}")
            else:
                print(f"✅ CLEAN: '{message}'")
        
        return True
        
    except Exception as e:
        print(f"❌ Keyword detection test failed: {e}")
        return False

def test_logging():
    """Test the logging functionality"""
    print("\n🔍 Testing logging functionality...")
    
    try:
        import app
        
        # Clear any existing logs for clean test
        app.logs.clear()
        app.flagged_messages.clear()
        app.keyword_stats.clear()
        
        # Test logging
        test_ip = "192.168.1.100"
        test_user_agent = "Mozilla/5.0 (Test Browser)"
        
        # Test clean message
        app.log_activity("Hello world", test_ip, test_user_agent)
        print("✅ Clean message logged successfully")
        
        # Test flagged message
        app.log_activity("Need some drugs", test_ip, test_user_agent)
        print("✅ Flagged message logged successfully")
        
        # Check if logs were created
        if len(app.logs) >= 2:
            print(f"✅ {len(app.logs)} messages logged")
        else:
            print(f"❌ Expected 2 messages, got {len(app.logs)}")
            return False
        
        # Check if flagged messages were created
        if len(app.flagged_messages) >= 1:
            print(f"✅ {len(app.flagged_messages)} flagged messages detected")
        else:
            print(f"❌ Expected 1 flagged message, got {len(app.flagged_messages)}")
            return False
        
        return True
        
    except Exception as e:
        print(f"❌ Logging test failed: {e}")
        return False

def test_templates():
    """Test if all template files exist"""
    print("\n🔍 Testing template files...")
    
    required_templates = [
        "dealer_ad.html",
        "bait.html", 
        "chat.html",
        "dashboard.html",
        "logs.html",
        "analytics.html",
        "map.html",
        "telegram.html",
        "instagram.html",
        "telegram_ad.html",
        "ad.html"
    ]
    
    missing_templates = []
    
    for template in required_templates:
        template_path = os.path.join("templates", template)
        if os.path.exists(template_path):
            print(f"✅ {template}")
        else:
            print(f"❌ {template} - MISSING")
            missing_templates.append(template)
    
    if missing_templates:
        print(f"\n❌ Missing templates: {missing_templates}")
        return False
    else:
        print("\n✅ All template files present")
        return True

def test_file_structure():
    """Test the overall file structure"""
    print("\n🔍 Testing file structure...")
    
    required_files = [
        "app.py",
        "requirements.txt", 
        "README.md",
        "test_honeypot.py"
    ]
    
    missing_files = []
    
    for file in required_files:
        if os.path.exists(file):
            print(f"✅ {file}")
        else:
            print(f"❌ {file} - MISSING")
            missing_files.append(file)
    
    if missing_files:
        print(f"\n❌ Missing files: {missing_files}")
        return False
    else:
        print("\n✅ All required files present")
        return True

def main():
    """Run all tests"""
    print("🚨 Honeypot Intelligence System - Test Suite")
    print("=" * 50)
    
    tests = [
        ("File Structure", test_file_structure),
        ("Template Files", test_templates),
        ("Module Imports", test_imports),
        ("Keyword Detection", test_keyword_detection),
        ("Logging System", test_logging),
    ]
    
    results = []
    
    for test_name, test_func in tests:
        print(f"\n{'='*20} {test_name} {'='*20}")
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"❌ Test '{test_name}' crashed: {e}")
            results.append((test_name, False))
    
    # Summary
    print("\n" + "="*50)
    print("📊 TEST RESULTS SUMMARY")
    print("="*50)
    
    passed = 0
    total = len(results)
    
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status}: {test_name}")
        if result:
            passed += 1
    
    print(f"\nOverall: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! The honeypot system is ready to use.")
        print("\nTo start the honeypot:")
        print("  python app.py")
        print("\nThen visit:")
        print("  http://localhost:5000 - Main advertisement")
        print("  http://localhost:5000/dashboard - Monitoring dashboard")
        print("  http://localhost:5000/logs - Captured data")
        return 0
    else:
        print("⚠️  Some tests failed. Please check the errors above.")
        return 1

if __name__ == "__main__":
    sys.exit(main())
