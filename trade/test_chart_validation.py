"""
Test script for chart validation system.
Tests both AI and heuristic validation methods.
"""

import os
import sys
from services.chart_validator import ChartValidator


def test_validation():
    """Test chart validation with sample images."""
    
    print("=" * 60)
    print("CHART VALIDATION TEST")
    print("=" * 60)
    
    # Check if API key is set
    api_key = os.getenv("OPENAI_API_KEY")
    if api_key:
        print("✓ OpenAI API key found - Using AI validation")
    else:
        print("⚠ No API key - Using heuristic validation")
    
    print()
    
    # Initialize validator
    validator = ChartValidator()
    
    # Test with existing uploaded images
    uploads_dir = "uploads"
    
    if not os.path.exists(uploads_dir):
        print(f"❌ Uploads directory not found: {uploads_dir}")
        print("Please upload some images first through the web interface.")
        return
    
    # Get all image files
    image_files = [
        f for f in os.listdir(uploads_dir) 
        if f.lower().endswith(('.png', '.jpg', '.jpeg'))
    ]
    
    if not image_files:
        print(f"❌ No images found in {uploads_dir}")
        print("Please upload some images first through the web interface.")
        return
    
    print(f"Found {len(image_files)} images to test\n")
    
    # Test each image
    for i, filename in enumerate(image_files[:5], 1):  # Test first 5 images
        filepath = os.path.join(uploads_dir, filename)
        
        print(f"\n{'─' * 60}")
        print(f"Test {i}: {filename}")
        print('─' * 60)
        
        try:
            result = validator.validate(filepath)
            
            # Display results
            status = "✓ VALID" if result['valid'] else "✗ INVALID"
            print(f"Status: {status}")
            print(f"Confidence: {result['confidence']}%")
            print(f"Message: {result['message']}")
            
            if result.get('detected_features'):
                print(f"Features: {', '.join(result['detected_features'])}")
            
            if result.get('reason'):
                print(f"Reason: {result['reason']}")
            
            if result.get('validation_method'):
                print(f"Method: {result['validation_method']}")
            
        except Exception as e:
            print(f"❌ Error: {str(e)}")
    
    print("\n" + "=" * 60)
    print("TEST COMPLETE")
    print("=" * 60)


def test_with_custom_image(image_path):
    """Test validation with a specific image."""
    
    if not os.path.exists(image_path):
        print(f"❌ Image not found: {image_path}")
        return
    
    print(f"\nTesting: {image_path}")
    print("─" * 60)
    
    validator = ChartValidator()
    result = validator.validate(image_path)
    
    print(f"Valid: {result['valid']}")
    print(f"Confidence: {result['confidence']}%")
    print(f"Message: {result['message']}")
    
    if result.get('detected_features'):
        print(f"Features: {', '.join(result['detected_features'])}")
    
    if result.get('reason'):
        print(f"Reason: {result['reason']}")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        # Test specific image
        test_with_custom_image(sys.argv[1])
    else:
        # Test all uploaded images
        test_validation()
