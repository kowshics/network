#!/usr/bin/env python3
"""
Simple Streaming System Demo
Quick demo script to test the streaming system
"""

import subprocess
import time
import sys
import os
import threading
import argparse
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def run_demo():
    """Run a simple demo of the streaming system"""
    logger.info("🎥 Simple Streaming System Demo")
    logger.info("=" * 50)
    
    # Check if sample video exists
    if not os.path.exists('sample_video.mp4'):
        logger.info("Creating sample video...")
        subprocess.run([sys.executable, 'streaming_comparison.py', '--create-sample'])
    
    logger.info("\nStarting streaming demo...")
    logger.info("This will run a 30-second TCP streaming test")
    
    # Start server in background
    logger.info("Starting TCP server...")
    server_process = subprocess.Popen([
        sys.executable, 'streaming_server.py',
        '--video', 'sample_video.mp4',
        '--protocol', 'tcp',
        '--port', '5000'
    ], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    
    # Wait for server to start
    time.sleep(3)
    
    # Start client
    logger.info("Starting client...")
    logger.info("You should see a video window open with streaming content")
    logger.info("Press 'q' in the video window to quit")
    
    try:
        client_process = subprocess.Popen([
            sys.executable, 'streaming_client.py',
            '--protocol', 'tcp',
            '--host', 'localhost',
            '--port', '5000'
        ])
        
        # Wait for client to finish
        client_process.wait()
        
    except KeyboardInterrupt:
        logger.info("Demo interrupted by user")
    
    finally:
        # Clean up
        logger.info("Cleaning up...")
        server_process.terminate()
        server_process.wait()
        
        if 'client_process' in locals():
            client_process.terminate()
            client_process.wait()
    
    logger.info("Demo completed!")

def show_usage():
    """Show usage examples"""
    print("""
🎥 Simple Streaming System - Usage Examples

1. Basic Demo:
   python demo.py

2. TCP Streaming:
   # Terminal 1:
   python streaming_server.py --video sample_video.mp4 --protocol tcp
   
   # Terminal 2:
   python streaming_client.py --protocol tcp

3. UDP Streaming:
   # Terminal 1:
   python streaming_server.py --video sample_video.mp4 --protocol udp --port 5001
   
   # Terminal 2:
   python streaming_client.py --protocol udp --port 5001

4. Protocol Comparison:
   python streaming_comparison.py --video sample_video.mp4 --duration 30

5. Create Sample Video:
   python streaming_comparison.py --create-sample

Key Features:
- Real-time video streaming with TCP/UDP protocols
- Intelligent buffering to handle network jitter
- Performance monitoring and statistics
- Protocol comparison tools
- Cross-platform support

Controls in video window:
- 'q': Quit
- 'p': Pause/Resume
""")

def main():
    parser = argparse.ArgumentParser(description='Simple Streaming System Demo')
    parser.add_argument('--help-examples', action='store_true', help='Show usage examples')
    
    args = parser.parse_args()
    
    if args.help_examples:
        show_usage()
        return
    
    try:
        run_demo()
    except Exception as e:
        logger.error(f"Demo failed: {e}")
        logger.info("Try running: python demo.py --help-examples")

if __name__ == "__main__":
    main()
