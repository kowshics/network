#!/usr/bin/env python3
"""
Simple Audio/Video Streaming Server
Supports both TCP and UDP streaming protocols with buffering
"""

import socket
import threading
import time
import cv2
import numpy as np
import struct
import json
from typing import Optional, Tuple
import argparse
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class StreamingServer:
    def __init__(self, host: str = 'localhost', port: int = 5000, protocol: str = 'tcp'):
        self.host = host
        self.port = port
        self.protocol = protocol.lower()
        self.socket = None
        self.clients = []
        self.running = False
        self.frame_buffer = []
        self.buffer_size = 30  # Buffer 30 frames (1 second at 30fps)
        self.frame_rate = 30
        self.frame_interval = 1.0 / self.frame_rate
        
        # Video capture
        self.cap = None
        self.video_file = None
        
    def load_video(self, video_path: str):
        """Load video file for streaming"""
        self.video_file = video_path
        self.cap = cv2.VideoCapture(video_path)
        if not self.cap.isOpened():
            raise ValueError(f"Could not open video file: {video_path}")
        
        # Get video properties
        self.frame_rate = int(self.cap.get(cv2.CAP_PROP_FPS))
        self.frame_interval = 1.0 / self.frame_rate
        logger.info(f"Loaded video: {video_path}, FPS: {self.frame_rate}")
        
    def create_socket(self):
        """Create socket based on protocol"""
        if self.protocol == 'tcp':
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        elif self.protocol == 'udp':
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        else:
            raise ValueError("Protocol must be 'tcp' or 'udp'")
    
    def start_server(self):
        """Start the streaming server"""
        self.create_socket()
        
        if self.protocol == 'tcp':
            self.socket.bind((self.host, self.port))
            self.socket.listen(5)
            logger.info(f"TCP Server listening on {self.host}:{self.port}")
            
            # Accept connections in a separate thread
            threading.Thread(target=self._accept_connections, daemon=True).start()
        else:  # UDP
            self.socket.bind((self.host, self.port))
            logger.info(f"UDP Server listening on {self.host}:{self.port}")
        
        self.running = True
        
        # Start streaming thread
        threading.Thread(target=self._stream_frames, daemon=True).start()
    
    def _accept_connections(self):
        """Accept TCP connections"""
        while self.running:
            try:
                client_socket, address = self.socket.accept()
                self.clients.append((client_socket, address))
                logger.info(f"Client connected: {address}")
            except OSError:
                break
    
    def _stream_frames(self):
        """Main streaming loop"""
        if not self.cap:
            logger.error("No video source loaded")
            return
        
        frame_count = 0
        start_time = time.time()
        
        while self.running and self.cap.isOpened():
            ret, frame = self.cap.read()
            if not ret:
                # Loop video
                self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                continue
            
            # Resize frame for streaming (reduce bandwidth)
            frame = cv2.resize(frame, (640, 480))
            
            # Encode frame as JPEG
            encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), 80]
            _, encoded_frame = cv2.imencode('.jpg', frame, encode_param)
            
            # Create frame data with metadata
            frame_data = {
                'frame_id': frame_count,
                'timestamp': time.time(),
                'size': len(encoded_frame),
                'data': encoded_frame.tobytes()
            }
            
            # Add to buffer
            self._add_to_buffer(frame_data)
            
            # Send to clients
            self._send_frame_to_clients(frame_data)
            
            frame_count += 1
            
            # Maintain frame rate
            elapsed = time.time() - start_time
            target_time = frame_count * self.frame_interval
            sleep_time = max(0, target_time - elapsed)
            time.sleep(sleep_time)
    
    def _add_to_buffer(self, frame_data):
        """Add frame to buffer for jitter handling"""
        self.frame_buffer.append(frame_data)
        
        # Keep buffer size manageable
        if len(self.frame_buffer) > self.buffer_size:
            self.frame_buffer.pop(0)
    
    def _send_frame_to_clients(self, frame_data):
        """Send frame to all connected clients"""
        if not self.clients:
            return
        
        # Serialize frame data
        serialized_data = self._serialize_frame(frame_data)
        
        # Send to each client
        clients_to_remove = []
        for i, (client_socket, address) in enumerate(self.clients):
            try:
                if self.protocol == 'tcp':
                    # Send frame size first, then frame data
                    size = len(serialized_data)
                    client_socket.send(struct.pack('!I', size))
                    client_socket.send(serialized_data)
                else:  # UDP
                    # For UDP, we'll send to a default client address
                    # In a real implementation, you'd track client addresses
                    if hasattr(self, 'client_address'):
                        self.socket.sendto(serialized_data, self.client_address)
            except (ConnectionResetError, BrokenPipeError, OSError):
                logger.info(f"Client disconnected: {address}")
                clients_to_remove.append(i)
        
        # Remove disconnected clients
        for i in reversed(clients_to_remove):
            self.clients.pop(i)
    
    def _serialize_frame(self, frame_data):
        """Serialize frame data for transmission"""
        # Create header with metadata
        header = {
            'frame_id': frame_data['frame_id'],
            'timestamp': frame_data['timestamp'],
            'size': frame_data['size']
        }
        
        # Convert to JSON and encode
        header_json = json.dumps(header).encode('utf-8')
        header_size = len(header_json)
        
        # Pack: header_size (4 bytes) + header + frame_data
        serialized = struct.pack('!I', header_size) + header_json + frame_data['data']
        return serialized
    
    def set_client_address(self, address: Tuple[str, int]):
        """Set client address for UDP streaming"""
        self.client_address = address
    
    def stop_server(self):
        """Stop the streaming server"""
        self.running = False
        
        # Close all client connections
        for client_socket, _ in self.clients:
            try:
                client_socket.close()
            except:
                pass
        
        if self.socket:
            self.socket.close()
        
        if self.cap:
            self.cap.release()
        
        logger.info("Server stopped")

def main():
    parser = argparse.ArgumentParser(description='Simple Streaming Server')
    parser.add_argument('--host', default='localhost', help='Server host')
    parser.add_argument('--port', type=int, default=5000, help='Server port')
    parser.add_argument('--protocol', choices=['tcp', 'udp'], default='tcp', help='Streaming protocol')
    parser.add_argument('--video', required=True, help='Path to video file')
    
    args = parser.parse_args()
    
    # Create and start server
    server = StreamingServer(args.host, args.port, args.protocol)
    
    try:
        server.load_video(args.video)
        server.start_server()
        
        logger.info(f"Streaming server started with {args.protocol.upper()} protocol")
        logger.info("Press Ctrl+C to stop")
        
        # Keep server running
        while True:
            time.sleep(1)
            
    except KeyboardInterrupt:
        logger.info("Shutting down server...")
        server.stop_server()
    except Exception as e:
        logger.error(f"Error: {e}")
        server.stop_server()

if __name__ == "__main__":
    main()
