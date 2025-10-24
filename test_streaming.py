#!/usr/bin/env python3
"""
Test script for the streaming system
Verifies that all components work correctly
"""

import subprocess
import time
import sys
import os
import threading
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def test_imports():
    """Test that all required modules can be imported"""
    logger.info("Testing imports...")
    
    try:
        import cv2
        import numpy as np
        import socket
        import threading
        import json
        import struct
        logger.info("✓ All imports successful")
        return True
    except ImportError as e:
        logger.error(f"✗ Import failed: {e}")
        logger.error("Please install requirements: pip install -r requirements.txt")
        return False

def test_video_creation():
    """Test video creation functionality"""
    logger.info("Testing video creation...")
    
    try:
        result = subprocess.run([
            sys.executable, 'streaming_comparison.py', '--create-sample'
        ], capture_output=True, text=True, timeout=30)
        
        if result.returncode == 0 and os.path.exists('sample_video.mp4'):
            logger.info("✓ Sample video created successfully")
            return True
        else:
            logger.error(f"✗ Video creation failed: {result.stderr}")
            return False
    except subprocess.TimeoutExpired:
        logger.error("✗ Video creation timed out")
        return False
    except Exception as e:
        logger.error(f"✗ Video creation error: {e}")
        return False

def test_server_startup():
    """Test server startup"""
    logger.info("Testing server startup...")
    
    try:
        # Start server
        server_process = subprocess.Popen([
            sys.executable, 'streaming_server.py',
            '--video', 'sample_video.mp4',
            '--protocol', 'tcp',
            '--port', '5000'
        ], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        
        # Wait for server to start
        time.sleep(3)
        
        # Check if server is still running
        if server_process.poll() is None:
            logger.info("✓ Server started successfully")
            server_process.terminate()
            server_process.wait()
            return True
        else:
            stdout, stderr = server_process.communicate()
            logger.error(f"✗ Server failed to start: {stderr.decode()}")
            return False
            
    except Exception as e:
        logger.error(f"✗ Server test error: {e}")
        return False

def test_network_connectivity():
    """Test basic network connectivity"""
    logger.info("Testing network connectivity...")
    
    try:
        import socket
        
        # Test TCP socket creation
        tcp_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        tcp_socket.close()
        
        # Test UDP socket creation
        udp_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        udp_socket.close()
        
        logger.info("✓ Network connectivity test passed")
        return True
        
    except Exception as e:
        logger.error(f"✗ Network test failed: {e}")
        return False

def run_all_tests():
    """Run all tests"""
    logger.info("🧪 Running Streaming System Tests")
    logger.info("=" * 50)
    
    tests = [
        ("Import Test", test_imports),
        ("Video Creation", test_video_creation),
        ("Network Connectivity", test_network_connectivity),
        ("Server Startup", test_server_startup),
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        logger.info(f"\nRunning {test_name}...")
        if test_func():
            passed += 1
        else:
            logger.error(f"{test_name} failed!")
    
    logger.info(f"\n{'='*50}")
    logger.info(f"Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        logger.info("🎉 All tests passed! System is ready to use.")
        logger.info("\nNext steps:")
        logger.info("1. Run demo: python demo.py")
        logger.info("2. Try TCP streaming: python streaming_server.py --video sample_video.mp4 --protocol tcp")
        logger.info("3. Try UDP streaming: python streaming_server.py --video sample_video.mp4 --protocol udp")
        logger.info("4. Run comparison: python streaming_comparison.py")
    else:
        logger.error("❌ Some tests failed. Please check the errors above.")
        logger.info("\nTroubleshooting:")
        logger.info("1. Install dependencies: pip install -r requirements.txt")
        logger.info("2. Check Python version (3.7+ required)")
        logger.info("3. Ensure OpenCV is properly installed")
    
    return passed == total

def main():
    """Main test function"""
    if len(sys.argv) > 1 and sys.argv[1] == '--quick':
        # Quick test - just imports
        success = test_imports()
        sys.exit(0 if success else 1)
    
    success = run_all_tests()
    sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()
