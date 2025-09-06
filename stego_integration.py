#!/usr/bin/env python3
"""
Steganography Detection Integration for Honeypot System
Integrates MultiStego CLI functionality for detecting hidden messages in uploaded files
"""

import os
import tempfile
import logging
from typing import Dict, List, Optional, Tuple
from PIL import Image
import numpy as np
from scipy.io import wavfile
import shutil
from datetime import datetime

# Import stego classes from multi_stego_cli.py
import sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

try:
    from multi_stego_cli import ImageSteg, AudioSteg
except ImportError:
    logging.error("Could not import stego classes from multi_stego_cli.py")
    ImageSteg = None
    AudioSteg = None

class SteganographyDetector:
    """Detects steganographic content in uploaded files"""
    
    def __init__(self):
        self.supported_image_formats = ['.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.gif']
        self.supported_audio_formats = ['.wav', '.mp3']
        self.temp_dir = tempfile.mkdtemp(prefix="honeypot_stego_")
        
    def detect_steganography(self, file_path: str, file_type: str = None) -> Dict:
        """
        Detect steganographic content in a file
        
        Args:
            file_path: Path to the file to analyze
            file_type: Type of file ('image', 'audio', 'auto')
            
        Returns:
            Dictionary with detection results
        """
        result = {
            'has_steganography': False,
            'file_type': file_type,
            'extracted_content': None,
            'confidence': 0.0,
            'method': None,
            'error': None
        }
        
        try:
            # Auto-detect file type if not specified
            if not file_type or file_type == 'auto':
                file_type = self._detect_file_type(file_path)
            
            if file_type == 'image':
                result = self._analyze_image(file_path)
            elif file_type == 'audio':
                result = self._analyze_audio(file_path)
            else:
                result['error'] = f"Unsupported file type: {file_type}"
                
        except Exception as e:
            logging.error(f"Error in steganography detection: {e}")
            result['error'] = str(e)
            
        return result
    
    def _detect_file_type(self, file_path: str) -> str:
        """Auto-detect file type based on extension and content"""
        ext = os.path.splitext(file_path)[1].lower()
        
        if ext in self.supported_image_formats:
            return 'image'
        elif ext in self.supported_audio_formats:
            return 'audio'
        else:
            # Try to detect by content
            try:
                with Image.open(file_path) as img:
                    return 'image'
            except:
                try:
                    wavfile.read(file_path)
                    return 'audio'
                except:
                    return 'unknown'
    
    def _analyze_image(self, file_path: str) -> Dict:
        """Analyze image for steganographic content"""
        result = {
            'has_steganography': False,
            'file_type': 'image',
            'extracted_content': None,
            'confidence': 0.0,
            'method': 'LSB',
            'error': None
        }
        
        if not ImageSteg:
            result['error'] = "ImageSteg not available"
            return result
        
        try:
            # Try to extract hidden content
            extracted = ImageSteg.decrypt_to_binary(file_path)
            
            if extracted:
                result['has_steganography'] = True
                # Convert bytes to string for JSON serialization
                try:
                    result['extracted_content'] = extracted.decode('utf-8', errors='ignore')
                except:
                    result['extracted_content'] = str(extracted)[:200] + "..." if len(str(extracted)) > 200 else str(extracted)
                result['confidence'] = 0.8  # High confidence for successful extraction
                logging.warning(f"STEGANOGRAPHY DETECTED in image: {file_path}")
            else:
                result['confidence'] = 0.1  # Low confidence - no hidden content found
                
        except Exception as e:
            result['error'] = f"Image analysis error: {str(e)}"
            result['confidence'] = 0.0
            
        return result
    
    def _analyze_audio(self, file_path: str) -> Dict:
        """Analyze audio for steganographic content"""
        result = {
            'has_steganography': False,
            'file_type': 'audio',
            'extracted_content': None,
            'confidence': 0.0,
            'method': 'LSB',
            'error': None
        }
        
        if not AudioSteg:
            result['error'] = "AudioSteg not available"
            return result
        
        try:
            # Try to extract hidden content
            extracted = AudioSteg.decrypt_to_binary(file_path)
            
            if extracted:
                result['has_steganography'] = True
                # Convert bytes to string for JSON serialization
                try:
                    result['extracted_content'] = extracted.decode('utf-8', errors='ignore')
                except:
                    result['extracted_content'] = str(extracted)[:200] + "..." if len(str(extracted)) > 200 else str(extracted)
                result['confidence'] = 0.8  # High confidence for successful extraction
                logging.warning(f"STEGANOGRAPHY DETECTED in audio: {file_path}")
            else:
                result['confidence'] = 0.1  # Low confidence - no hidden content found
                
        except Exception as e:
            result['error'] = f"Audio analysis error: {str(e)}"
            result['confidence'] = 0.0
            
        return result
    
    def batch_analyze_directory(self, directory_path: str) -> List[Dict]:
        """Analyze all files in a directory for steganographic content"""
        results = []
        
        if not os.path.exists(directory_path):
            logging.error(f"Directory not found: {directory_path}")
            return results
        
        for root, dirs, files in os.walk(directory_path):
            for file in files:
                file_path = os.path.join(root, file)
                try:
                    result = self.detect_steganography(file_path)
                    result['file_path'] = file_path
                    results.append(result)
                except Exception as e:
                    logging.error(f"Error analyzing {file_path}: {e}")
        
        return results
    
    def create_stego_alert(self, file_path: str, detection_result: Dict) -> Dict:
        """Create an alert for detected steganography"""
        alert = {
            'type': 'STEGANOGRAPHY_DETECTED',
            'file_path': file_path,
            'timestamp': str(datetime.now()),
            'severity': 'HIGH',
            'details': {
                'file_type': detection_result.get('file_type'),
                'method': detection_result.get('method'),
                'confidence': detection_result.get('confidence'),
                'extracted_content': detection_result.get('extracted_content', '')[:100] + '...' if detection_result.get('extracted_content') else None
            }
        }
        
        return alert
    
    def cleanup(self):
        """Clean up temporary files"""
        try:
            if os.path.exists(self.temp_dir):
                shutil.rmtree(self.temp_dir)
        except Exception as e:
            logging.error(f"Error cleaning up temp directory: {e}")

# Global detector instance
stego_detector = SteganographyDetector()

def analyze_uploaded_file(file_path: str, file_type: str = None) -> Dict:
    """Convenience function to analyze a single file"""
    return stego_detector.detect_steganography(file_path, file_type)

def analyze_directory(directory_path: str) -> List[Dict]:
    """Convenience function to analyze all files in a directory"""
    return stego_detector.batch_analyze_directory(directory_path)

# Example usage and testing
if __name__ == "__main__":
    # Test the steganography detector
    detector = SteganographyDetector()
    
    print("🔍 Steganography Detection System")
    print("=" * 50)
    
    # Test with a sample file (if available)
    test_file = "test_image.jpg"  # Replace with actual test file
    if os.path.exists(test_file):
        result = detector.detect_steganography(test_file)
        print(f"Analysis result for {test_file}:")
        print(f"  Has steganography: {result['has_steganography']}")
        print(f"  Confidence: {result['confidence']}")
        print(f"  Method: {result['method']}")
        if result['extracted_content']:
            print(f"  Extracted content: {result['extracted_content'][:100]}...")
    else:
        print("No test file found. Place a test image/audio file to test detection.")
    
    detector.cleanup()
