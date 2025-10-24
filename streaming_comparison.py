#!/usr/bin/env python3
"""
Streaming Protocol Comparison Demo
Demonstrates differences between TCP and UDP streaming
"""

import time
import threading
import subprocess
import sys
import os
import argparse
import logging
from typing import List, Dict, Any

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class StreamingComparison:
    def __init__(self, video_file: str, duration: int = 30):
        self.video_file = video_file
        self.duration = duration
        self.results = {}
        
    def run_tcp_test(self) -> Dict[str, Any]:
        """Run TCP streaming test"""
        logger.info("Starting TCP streaming test...")
        
        # Start server
        server_cmd = [
            sys.executable, 'streaming_server.py',
            '--protocol', 'tcp',
            '--video', self.video_file,
            '--port', '5000'
        ]
        
        # Start client
        client_cmd = [
            sys.executable, 'streaming_client.py',
            '--protocol', 'tcp',
            '--host', 'localhost',
            '--port', '5000'
        ]
        
        return self._run_test('TCP', server_cmd, client_cmd)
    
    def run_udp_test(self) -> Dict[str, Any]:
        """Run UDP streaming test"""
        logger.info("Starting UDP streaming test...")
        
        # Start server
        server_cmd = [
            sys.executable, 'streaming_server.py',
            '--protocol', 'udp',
            '--video', self.video_file,
            '--port', '5001'
        ]
        
        # Start client
        client_cmd = [
            sys.executable, 'streaming_client.py',
            '--protocol', 'udp',
            '--host', 'localhost',
            '--port', '5001'
        ]
        
        return self._run_test('UDP', server_cmd, client_cmd)
    
    def _run_test(self, protocol: str, server_cmd: List[str], client_cmd: List[str]) -> Dict[str, Any]:
        """Run a streaming test and collect metrics"""
        server_process = None
        client_process = None
        
        try:
            # Start server
            logger.info(f"Starting {protocol} server...")
            server_process = subprocess.Popen(
                server_cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            
            # Wait for server to start
            time.sleep(2)
            
            # Start client
            logger.info(f"Starting {protocol} client...")
            client_process = subprocess.Popen(
                client_cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            
            # Monitor for duration
            start_time = time.time()
            while time.time() - start_time < self.duration:
                time.sleep(1)
                
                # Check if processes are still running
                if server_process.poll() is not None:
                    logger.error(f"{protocol} server stopped unexpectedly")
                    break
                
                if client_process.poll() is not None:
                    logger.error(f"{protocol} client stopped unexpectedly")
                    break
            
            # Collect results
            results = self._collect_metrics(protocol, server_process, client_process)
            
        except Exception as e:
            logger.error(f"Error in {protocol} test: {e}")
            results = {'error': str(e)}
        
        finally:
            # Clean up processes
            if server_process:
                server_process.terminate()
                server_process.wait()
            
            if client_process:
                client_process.terminate()
                client_process.wait()
        
        return results
    
    def _collect_metrics(self, protocol: str, server_process: subprocess.Popen, client_process: subprocess.Popen) -> Dict[str, Any]:
        """Collect metrics from test run"""
        metrics = {
            'protocol': protocol,
            'duration': self.duration,
            'server_exit_code': server_process.returncode if server_process else None,
            'client_exit_code': client_process.returncode if client_process else None,
        }
        
        # Get server output
        if server_process:
            server_stdout, server_stderr = server_process.communicate()
            metrics['server_output'] = server_stdout
            metrics['server_errors'] = server_stderr
        
        # Get client output
        if client_process:
            client_stdout, client_stderr = client_process.communicate()
            metrics['client_output'] = client_stdout
            metrics['client_errors'] = client_stderr
        
        return metrics
    
    def run_comparison(self):
        """Run both TCP and UDP tests and compare results"""
        logger.info("Starting streaming protocol comparison...")
        logger.info(f"Test duration: {self.duration} seconds")
        
        # Run TCP test
        tcp_results = self.run_tcp_test()
        self.results['tcp'] = tcp_results
        
        # Wait between tests
        time.sleep(5)
        
        # Run UDP test
        udp_results = self.run_udp_test()
        self.results['udp'] = udp_results
        
        # Generate comparison report
        self._generate_report()
    
    def _generate_report(self):
        """Generate comparison report"""
        logger.info("\n" + "="*60)
        logger.info("STREAMING PROTOCOL COMPARISON REPORT")
        logger.info("="*60)
        
        # TCP Results
        logger.info("\nTCP STREAMING RESULTS:")
        logger.info("-" * 30)
        tcp_results = self.results.get('tcp', {})
        if 'error' in tcp_results:
            logger.error(f"TCP Test Error: {tcp_results['error']}")
        else:
            logger.info(f"Server Exit Code: {tcp_results.get('server_exit_code', 'N/A')}")
            logger.info(f"Client Exit Code: {tcp_results.get('client_exit_code', 'N/A')}")
            if tcp_results.get('server_errors'):
                logger.info(f"Server Errors: {tcp_results['server_errors']}")
            if tcp_results.get('client_errors'):
                logger.info(f"Client Errors: {tcp_results['client_errors']}")
        
        # UDP Results
        logger.info("\nUDP STREAMING RESULTS:")
        logger.info("-" * 30)
        udp_results = self.results.get('udp', {})
        if 'error' in udp_results:
            logger.error(f"UDP Test Error: {udp_results['error']}")
        else:
            logger.info(f"Server Exit Code: {udp_results.get('server_exit_code', 'N/A')}")
            logger.info(f"Client Exit Code: {udp_results.get('client_exit_code', 'N/A')}")
            if udp_results.get('server_errors'):
                logger.info(f"Server Errors: {udp_results['server_errors']}")
            if udp_results.get('client_errors'):
                logger.info(f"Client Errors: {udp_results['client_errors']}")
        
        # Comparison Summary
        logger.info("\nPROTOCOL COMPARISON SUMMARY:")
        logger.info("-" * 30)
        logger.info("TCP Characteristics:")
        logger.info("  ✓ Reliable delivery (no packet loss)")
        logger.info("  ✓ Ordered delivery")
        logger.info("  ✓ Error correction")
        logger.info("  ✗ Higher latency due to acknowledgments")
        logger.info("  ✗ More bandwidth overhead")
        logger.info("  ✗ Can cause head-of-line blocking")
        
        logger.info("\nUDP Characteristics:")
        logger.info("  ✓ Lower latency")
        logger.info("  ✓ Lower bandwidth overhead")
        logger.info("  ✓ No head-of-line blocking")
        logger.info("  ✗ No guaranteed delivery")
        logger.info("  ✗ No ordering guarantees")
        logger.info("  ✗ No error correction")
        
        logger.info("\nRECOMMENDATIONS:")
        logger.info("-" * 30)
        logger.info("Use TCP when:")
        logger.info("  • Reliability is more important than latency")
        logger.info("  • Network conditions are poor")
        logger.info("  • You need guaranteed frame delivery")
        
        logger.info("\nUse UDP when:")
        logger.info("  • Low latency is critical")
        logger.info("  • Network conditions are good")
        logger.info("  • You can handle occasional frame loss")
        logger.info("  • You have application-level error recovery")

def create_sample_video():
    """Create a sample video for testing"""
    import cv2
    import numpy as np
    
    logger.info("Creating sample video for testing...")
    
    # Create a simple test video
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter('sample_video.mp4', fourcc, 30.0, (640, 480))
    
    for i in range(900):  # 30 seconds at 30fps
        # Create a frame with moving content
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        
        # Add moving rectangle
        x = int(320 + 200 * np.sin(i * 0.1))
        y = int(240 + 100 * np.cos(i * 0.1))
        cv2.rectangle(frame, (x-50, y-50), (x+50, y+50), (0, 255, 0), -1)
        
        # Add frame number
        cv2.putText(frame, f"Frame {i}", (10, 30), 
                   cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
        
        # Add timestamp
        timestamp = f"Time: {i/30:.1f}s"
        cv2.putText(frame, timestamp, (10, 70), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        
        out.write(frame)
    
    out.release()
    logger.info("Sample video created: sample_video.mp4")

def main():
    parser = argparse.ArgumentParser(description='Streaming Protocol Comparison')
    parser.add_argument('--video', default='sample_video.mp4', help='Path to video file')
    parser.add_argument('--duration', type=int, default=30, help='Test duration in seconds')
    parser.add_argument('--create-sample', action='store_true', help='Create sample video')
    
    args = parser.parse_args()
    
    # Create sample video if requested
    if args.create_sample:
        create_sample_video()
        return
    
    # Check if video file exists
    if not os.path.exists(args.video):
        logger.error(f"Video file not found: {args.video}")
        logger.info("Use --create-sample to create a sample video")
        return
    
    # Run comparison
    comparison = StreamingComparison(args.video, args.duration)
    comparison.run_comparison()

if __name__ == "__main__":
    main()
