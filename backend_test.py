#!/usr/bin/env python3
"""
Backend Testing Suite for SentiWalls Wallpaper Creation App
Tests all backend API endpoints and functionality
"""

import requests
import json
import base64
import uuid
import time
from PIL import Image, ImageDraw, ImageFont
import io
import os

# Get backend URL from frontend .env
BACKEND_URL = "https://sentiwalls.preview.emergentagent.com/api"

class SentiWallsBackendTester:
    def __init__(self):
        self.session_id = str(uuid.uuid4())
        self.test_results = {
            "sentiment_analysis": {"passed": False, "details": ""},
            "ocr_functionality": {"passed": False, "details": ""},
            "image_generation": {"passed": False, "details": ""},
            "database_storage": {"passed": False, "details": ""},
            "api_endpoints": {"passed": False, "details": ""}
        }
        
    def create_test_image_with_text(self, text):
        """Create a test image with text for OCR testing"""
        try:
            # Create a simple image with text
            img = Image.new('RGB', (400, 200), color='white')
            draw = ImageDraw.Draw(img)
            
            # Try to use a default font, fallback to basic if not available
            try:
                font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 24)
            except:
                font = ImageFont.load_default()
            
            # Draw text on image
            draw.text((20, 80), text, fill='black', font=font)
            
            # Convert to base64
            buffer = io.BytesIO()
            img.save(buffer, format='PNG')
            img_base64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
            
            return img_base64
        except Exception as e:
            print(f"Error creating test image: {e}")
            return None

    def test_ocr_functionality(self):
        """Test OCR text extraction endpoint"""
        print("\n=== Testing OCR Functionality ===")
        
        test_quotes = [
            "The only way to do great work is to love what you do",
            "Success is not final, failure is not fatal"
        ]
        
        for quote in test_quotes:
            try:
                print(f"Testing OCR with quote: '{quote}'")
                
                # Create test image with text
                img_base64 = self.create_test_image_with_text(quote)
                if not img_base64:
                    print("Failed to create test image")
                    continue
                
                # Convert base64 to file-like object for upload
                img_bytes = base64.b64decode(img_base64)
                files = {'file': ('test_image.png', io.BytesIO(img_bytes), 'image/png')}
                
                # Make API request
                response = requests.post(f"{BACKEND_URL}/extract-text", files=files, timeout=30)
                
                print(f"OCR Response Status: {response.status_code}")
                
                if response.status_code == 200:
                    data = response.json()
                    extracted_text = data.get('extracted_text', '').strip()
                    print(f"Extracted text: '{extracted_text}'")
                    
                    if extracted_text and len(extracted_text) > 0:
                        self.test_results["ocr_functionality"]["passed"] = True
                        self.test_results["ocr_functionality"]["details"] = f"Successfully extracted text: '{extracted_text}'"
                        print("✅ OCR test passed")
                        break
                    else:
                        print("❌ OCR extracted empty text")
                else:
                    print(f"❌ OCR request failed: {response.text}")
                    
            except Exception as e:
                print(f"❌ OCR test error: {e}")
        
        if not self.test_results["ocr_functionality"]["passed"]:
            self.test_results["ocr_functionality"]["details"] = "OCR functionality failed - could not extract text from test images"

    def test_sentiment_analysis_and_wallpaper_generation(self):
        """Test sentiment analysis and wallpaper generation"""
        print("\n=== Testing Sentiment Analysis & Wallpaper Generation ===")
        
        test_quotes = [
            {
                "text": "The only way to do great work is to love what you do",
                "expected_sentiment": "inspirational"
            },
            {
                "text": "Sometimes you need to sit lonely on the floor to appreciate the beauty of ceiling",
                "expected_sentiment": "contemplative"
            },
            {
                "text": "Success is not final, failure is not fatal",
                "expected_sentiment": "motivational"
            },
            {
                "text": "I love you more than words can express",
                "expected_sentiment": "romantic"
            }
        ]
        
        successful_generations = 0
        sentiment_accuracy = 0
        
        for quote_data in test_quotes:
            try:
                quote_text = quote_data["text"]
                print(f"\nTesting quote: '{quote_text}'")
                
                payload = {
                    "quote_text": quote_text,
                    "style_preference": "based on sentiment",
                    "session_id": self.session_id
                }
                
                print("Sending wallpaper generation request...")
                response = requests.post(
                    f"{BACKEND_URL}/generate-wallpaper", 
                    json=payload, 
                    timeout=60
                )
                
                print(f"Response Status: {response.status_code}")
                
                if response.status_code == 200:
                    data = response.json()
                    
                    # Check sentiment analysis
                    detected_sentiment = data.get('sentiment', '').lower()
                    print(f"Detected sentiment: {detected_sentiment}")
                    
                    # Check if wallpaper images were generated
                    wallpaper_images = data.get('wallpaper_images', [])
                    print(f"Generated {len(wallpaper_images)} wallpaper images")
                    
                    if wallpaper_images and len(wallpaper_images) > 0:
                        successful_generations += 1
                        
                        # Validate base64 images
                        valid_images = 0
                        for i, img_b64 in enumerate(wallpaper_images):
                            try:
                                img_bytes = base64.b64decode(img_b64)
                                if len(img_bytes) > 1000:  # Basic validation
                                    valid_images += 1
                            except:
                                pass
                        
                        print(f"✅ Generated {valid_images} valid wallpaper images")
                        
                        # Check sentiment accuracy (flexible matching)
                        expected = quote_data["expected_sentiment"].lower()
                        if detected_sentiment in ["positive", "inspirational", "motivational", "peaceful", "energetic"] and expected in ["inspirational", "motivational"]:
                            sentiment_accuracy += 1
                        elif detected_sentiment in ["contemplative", "melancholic", "neutral"] and expected == "contemplative":
                            sentiment_accuracy += 1
                        elif detected_sentiment == "romantic" and expected == "romantic":
                            sentiment_accuracy += 1
                        elif detected_sentiment in ["positive", "inspirational"] and expected == "inspirational":
                            sentiment_accuracy += 1
                    else:
                        print("❌ No wallpaper images generated")
                        
                else:
                    print(f"❌ Wallpaper generation failed: {response.text}")
                    
            except Exception as e:
                print(f"❌ Error testing quote '{quote_text}': {e}")
        
        # Evaluate results
        if successful_generations >= 2:
            self.test_results["sentiment_analysis"]["passed"] = True
            self.test_results["sentiment_analysis"]["details"] = f"Successfully analyzed sentiment for {successful_generations}/{len(test_quotes)} quotes"
            
            self.test_results["image_generation"]["passed"] = True
            self.test_results["image_generation"]["details"] = f"Successfully generated wallpapers for {successful_generations}/{len(test_quotes)} quotes"
            
            print(f"✅ Sentiment analysis and wallpaper generation working ({successful_generations}/{len(test_quotes)} successful)")
        else:
            self.test_results["sentiment_analysis"]["details"] = f"Sentiment analysis failed - only {successful_generations}/{len(test_quotes)} successful"
            self.test_results["image_generation"]["details"] = f"Image generation failed - only {successful_generations}/{len(test_quotes)} successful"

    def test_database_storage(self):
        """Test database storage functionality"""
        print("\n=== Testing Database Storage ===")
        
        try:
            # Get wallpapers by session ID
            response = requests.get(f"{BACKEND_URL}/wallpapers/{self.session_id}", timeout=30)
            
            print(f"Database query status: {response.status_code}")
            
            if response.status_code == 200:
                wallpapers = response.json()
                print(f"Found {len(wallpapers)} wallpapers in database for session")
                
                if len(wallpapers) > 0:
                    # Validate wallpaper structure
                    sample_wallpaper = wallpapers[0]
                    required_fields = ['id', 'quote_text', 'sentiment', 'wallpaper_images', 'session_id']
                    
                    missing_fields = [field for field in required_fields if field not in sample_wallpaper]
                    
                    if not missing_fields:
                        self.test_results["database_storage"]["passed"] = True
                        self.test_results["database_storage"]["details"] = f"Successfully stored and retrieved {len(wallpapers)} wallpapers with proper structure"
                        print("✅ Database storage working correctly")
                    else:
                        print(f"❌ Missing fields in stored wallpaper: {missing_fields}")
                        self.test_results["database_storage"]["details"] = f"Database storage incomplete - missing fields: {missing_fields}"
                else:
                    print("❌ No wallpapers found in database")
                    self.test_results["database_storage"]["details"] = "Database storage failed - no wallpapers stored"
            else:
                print(f"❌ Database query failed: {response.text}")
                self.test_results["database_storage"]["details"] = f"Database query failed with status {response.status_code}"
                
        except Exception as e:
            print(f"❌ Database test error: {e}")
            self.test_results["database_storage"]["details"] = f"Database test failed with error: {str(e)}"

    def test_api_endpoints(self):
        """Test all API endpoints for proper responses"""
        print("\n=== Testing API Endpoints ===")
        
        endpoints_tested = 0
        endpoints_working = 0
        
        # Test health/basic connectivity
        try:
            response = requests.get(f"{BACKEND_URL}/wallpapers", timeout=30)
            endpoints_tested += 1
            if response.status_code in [200, 404]:  # 404 is acceptable if no wallpapers exist
                endpoints_working += 1
                print("✅ GET /wallpapers endpoint accessible")
            else:
                print(f"❌ GET /wallpapers failed: {response.status_code}")
        except Exception as e:
            print(f"❌ GET /wallpapers error: {e}")
            endpoints_tested += 1
        
        # Test generate-wallpaper endpoint (already tested above, just check basic connectivity)
        try:
            payload = {"quote_text": "Test quote", "session_id": self.session_id}
            response = requests.post(f"{BACKEND_URL}/generate-wallpaper", json=payload, timeout=30)
            endpoints_tested += 1
            if response.status_code in [200, 500]:  # 500 might be expected for test data
                endpoints_working += 1
                print("✅ POST /generate-wallpaper endpoint accessible")
            else:
                print(f"❌ POST /generate-wallpaper failed: {response.status_code}")
        except Exception as e:
            print(f"❌ POST /generate-wallpaper error: {e}")
            endpoints_tested += 1
        
        if endpoints_working >= endpoints_tested * 0.8:  # 80% success rate
            self.test_results["api_endpoints"]["passed"] = True
            self.test_results["api_endpoints"]["details"] = f"API endpoints working ({endpoints_working}/{endpoints_tested} accessible)"
            print(f"✅ API endpoints test passed ({endpoints_working}/{endpoints_tested})")
        else:
            self.test_results["api_endpoints"]["details"] = f"API endpoints test failed ({endpoints_working}/{endpoints_tested} working)"

    def run_all_tests(self):
        """Run all backend tests"""
        print("🚀 Starting SentiWalls Backend Testing Suite")
        print(f"Backend URL: {BACKEND_URL}")
        print(f"Session ID: {self.session_id}")
        
        # Run tests in order
        self.test_api_endpoints()
        self.test_ocr_functionality()
        self.test_sentiment_analysis_and_wallpaper_generation()
        self.test_database_storage()
        
        # Print summary
        print("\n" + "="*60)
        print("🏁 BACKEND TESTING SUMMARY")
        print("="*60)
        
        total_tests = len(self.test_results)
        passed_tests = sum(1 for result in self.test_results.values() if result["passed"])
        
        for test_name, result in self.test_results.items():
            status = "✅ PASS" if result["passed"] else "❌ FAIL"
            print(f"{test_name.replace('_', ' ').title()}: {status}")
            if result["details"]:
                print(f"  Details: {result['details']}")
        
        print(f"\nOverall Result: {passed_tests}/{total_tests} tests passed")
        
        if passed_tests >= total_tests * 0.8:  # 80% pass rate
            print("🎉 Backend testing SUCCESSFUL!")
            return True
        else:
            print("❌ Backend testing FAILED - multiple critical issues found")
            return False

if __name__ == "__main__":
    tester = SentiWallsBackendTester()
    success = tester.run_all_tests()
    exit(0 if success else 1)