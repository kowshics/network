#!/usr/bin/env python3
"""
Simple Audio/Video Streaming Client
Receives and displays streaming video with buffering for jitter handling
"""

import socket
import threading
import time
import cv2
import numpy as np
import struct
import json
import argparse
import logging
from collections import deque
from typing import Optional, Tuple, Dict, Any

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class StreamingClient:
    def __init__(self, host: str = 'localhost', port: int = 5000, protocol: str = 'tcp'):
        self.host = host
        self.port = port
        self.protocol = protocol.lower()
        self.socket = None
        self.running = False
        
        # Buffering system
        self.frame_buffer = deque(maxlen=30)  # Buffer up to 30 frames
        self.buffer_threshold = 5  # Start playing when buffer has 5 frames
        self.buffer_full_threshold = 25  # Pause when buffer is too full
        self.is_playing = False
        self.last_frame_time = 0
        self.target_fps = 30
        self.frame_interval = 1.0 / self.target_fps
        
        # Statistics
        self.stats = {
            'frames_received': 0,
            'frames_dropped': 0,
            'buffer_underruns': 0,
            'buffer_overruns': 0,
            'latency': 0
        }
        
        # Frame processing
        self.current_frame = None
        self.frame_lock = threading.Lock()
        
    def connect(self):
        """Connect to streaming server"""
        try:
            if self.protocol == 'tcp':
                self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                self.socket.connect((self.host, self.port))
                logger.info(f"Connected to TCP server at {self.host}:{self.port}")
            else:  # UDP
                self.socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                # For UDP, we'll bind to any available port
                self.socket.bind(('', 0))
                logger.info(f"UDP client bound to port {self.socket.getsockname()[1]}")
            
            self.running = True
            return True
            
        except Exception as e:
            logger.error(f"Failed to connect: {e}")
            return False
    
    def start_receiving(self):
        """Start receiving frames from server"""
        if not self.running:
            logger.error("Client not connected")
            return
        
        # Start receiving thread
        threading.Thread(target=self._receive_frames, daemon=True).start()
        
        # Start playback thread
        threading.Thread(target=self._playback_loop, daemon=True).start()
        
        # Start statistics thread
        threading.Thread(target=self._stats_loop, daemon=True).start()
    
    def _receive_frames(self):
        """Receive frames from server"""
        logger.info("Started receiving frames...")
        
        while self.running:
            try:
                if self.protocol == 'tcp':
                    # Receive frame size first
                    size_data = self._receive_exact(4)
                    if not size_data:
                        break
                    
                    frame_size = struct.unpack('!I', size_data)[0]
                    
                    # Receive frame data
                    frame_data = self._receive_exact(frame_size)
                    if not frame_data:
                        break
                    
                    self._process_frame(frame_data)
                    
                else:  # UDP
                    # For UDP, receive datagrams
                    data, addr = self.socket.recvfrom(65536)  # Max UDP packet size
                    self._process_frame(data)
                    
            except Exception as e:
                logger.error(f"Error receiving frame: {e}")
                break
        
        logger.info("Stopped receiving frames")
    
    def _receive_exact(self, size: int) -> Optional[bytes]:
        """Receive exactly 'size' bytes from socket"""
        data = b''
        while len(data) < size:
            chunk = self.socket.recv(size - len(data))
            if not chunk:
                return None
            data += chunk
        return data
    
    def _process_frame(self, frame_data: bytes):
        """Process received frame data"""
        try:
            # Parse frame data
            frame_info = self._deserialize_frame(frame_data)
            if not frame_info:
                return
            
            # Add to buffer
            self._add_to_buffer(frame_info)
            
            # Update statistics
            self.stats['frames_received'] += 1
            
        except Exception as e:
            logger.error(f"Error processing frame: {e}")
            self.stats['frames_dropped'] += 1
    
    def _deserialize_frame(self, frame_data: bytes) -> Optional[Dict[str, Any]]:
        """Deserialize frame data"""
        try:
            # Parse header size
            header_size = struct.unpack('!I', frame_data[:4])[0]
            
            # Parse header
            header_json = frame_data[4:4+header_size].decode('utf-8')
            header = json.loads(header_json)
            
            # Extract frame data
            frame_bytes = frame_data[4+header_size:]
            
            return {
                'frame_id': header['frame_id'],
                'timestamp': header['timestamp'],
                'size': header['size'],
                'data': frame_bytes
            }
            
        except Exception as e:
            logger.error(f"Error deserializing frame: {e}")
            return None
    
    def _add_to_buffer(self, frame_info: Dict[str, Any]):
        """Add frame to buffer with jitter handling"""
        current_time = time.time()
        
        # Calculate latency
        latency = current_time - frame_info['timestamp']
        self.stats['latency'] = latency
        
        # Add to buffer
        self.frame_buffer.append({
            'frame_info': frame_info,
            'receive_time': current_time
        })
        
        # Check buffer status
        buffer_size = len(self.frame_buffer)
        
        if buffer_size >= self.buffer_threshold and not self.is_playing:
            self.is_playing = True
            logger.info("Buffer ready, starting playback")
        elif buffer_size >= self.buffer_full_threshold:
            self.stats['buffer_overruns'] += 1
            # Drop oldest frames to prevent buffer overflow
            while len(self.frame_buffer) > self.buffer_threshold:
                self.frame_buffer.popleft()
    
    def _playback_loop(self):
        """Main playback loop with frame rate control"""
        logger.info("Started playback loop...")
        
        while self.running:
            if not self.is_playing or not self.frame_buffer:
                time.sleep(0.01)  # Small delay when not playing
                continue
            
            # Get frame from buffer
            try:
                frame_data = self.frame_buffer.popleft()
                frame_info = frame_data['frame_info']
                
                # Decode frame
                frame_bytes = np.frombuffer(frame_info['data'], dtype=np.uint8)
                frame = cv2.imdecode(frame_bytes, cv2.IMREAD_COLOR)
                
                if frame is not None:
                    # Display frame
                    self._display_frame(frame, frame_info)
                    
                    # Frame rate control
                    current_time = time.time()
                    elapsed = current_time - self.last_frame_time
                    sleep_time = max(0, self.frame_interval - elapsed)
                    time.sleep(sleep_time)
                    self.last_frame_time = time.time()
                
            except Exception as e:
                logger.error(f"Error in playback: {e}")
                self.stats['buffer_underruns'] += 1
    
    def _display_frame(self, frame: np.ndarray, frame_info: Dict[str, Any]):
        """Display frame with overlay information"""
        # Add overlay information
        overlay_text = [
            f"Frame: {frame_info['frame_id']}",
            f"Buffer: {len(self.frame_buffer)}",
            f"Latency: {self.stats['latency']:.3f}s",
            f"Protocol: {self.protocol.upper()}",
            f"FPS: {1.0 / max(0.001, time.time() - self.last_frame_time):.1f}"
        ]
        
        # Draw overlay
        for i, text in enumerate(overlay_text):
            cv2.putText(frame, text, (10, 30 + i * 25), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
        
        # Display frame
        cv2.imshow('Streaming Client', frame)
        
        # Handle key presses
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            self.running = False
        elif key == ord('p'):
            self.is_playing = not self.is_playing
            logger.info(f"Playback {'paused' if not self.is_playing else 'resumed'}")
    
    def _stats_loop(self):
        """Print statistics periodically"""
        while self.running:
            time.sleep(5)  # Print stats every 5 seconds
            
            if self.stats['frames_received'] > 0:
                logger.info(f"Stats - Frames: {self.stats['frames_received']}, "
                           f"Dropped: {self.stats['frames_dropped']}, "
                           f"Buffer: {len(self.frame_buffer)}, "
                           f"Latency: {self.stats['latency']:.3f}s")
    
    def disconnect(self):
        """Disconnect from server"""
        self.running = False
        
        if self.socket:
            self.socket.close()
        
        cv2.destroyAllWindows()
        logger.info("Client disconnected")

def main():
    parser = argparse.ArgumentParser(description='Simple Streaming Client')
    parser.add_argument('--host', default='localhost', help='Server host')
    parser.add_argument('--port', type=int, default=5000, help='Server port')
    parser.add_argument('--protocol', choices=['tcp', 'udp'], default='tcp', help='Streaming protocol')
    
    args = parser.parse_args()
    
    # Create and connect client
    client = StreamingClient(args.host, args.port, args.protocol)
    
    try:
        if client.connect():
            client.start_receiving()
            
            logger.info(f"Streaming client started with {args.protocol.upper()} protocol")
            logger.info("Press 'q' to quit, 'p' to pause/resume")
            
            # Keep client running
            while client.running:
                time.sleep(0.1)
        else:
            logger.error("Failed to connect to server")
            
    except KeyboardInterrupt:
        logger.info("Shutting down client...")
        client.disconnect()
    except Exception as e:
        logger.error(f"Error: {e}")
        client.disconnect()

if __name__ == "__main__":
    main()
