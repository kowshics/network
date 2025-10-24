# Simple Audio/Video Streaming System

A Python-based real-time streaming system that demonstrates TCP vs UDP streaming protocols with buffering mechanisms to handle network jitter.

## Features

- **Dual Protocol Support**: Both TCP and UDP streaming
- **Real-time Video Streaming**: Stream video files with configurable quality
- **Jitter Handling**: Intelligent buffering system to smooth playback
- **Protocol Comparison**: Built-in tools to compare TCP vs UDP performance
- **Statistics Monitoring**: Real-time metrics and performance monitoring
- **Cross-platform**: Works on Windows, macOS, and Linux

## Architecture

```
┌─────────────────┐    Network     ┌─────────────────┐
│  Streaming      │◄──────────────►│  Streaming      │
│  Server         │   (TCP/UDP)    │  Client         │
│                 │                │                 │
│ • Video Source  │                │ • Frame Buffer  │
│ • Frame Encoder │                │ • Jitter Handle│
│ • Protocol      │                │ • Display      │
│   Handler       │                │ • Statistics   │
└─────────────────┘                └─────────────────┘
```

## Installation

1. **Clone or download the project files**
2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

## Quick Start

### 1. Create a Sample Video (Optional)
```bash
python streaming_comparison.py --create-sample
```

### 2. Start the Server
```bash
# TCP Server
python streaming_server.py --video sample_video.mp4 --protocol tcp --port 5000

# UDP Server
python streaming_server.py --video sample_video.mp4 --protocol udp --port 5000
```

### 3. Start the Client
```bash
# TCP Client
python streaming_client.py --protocol tcp --host localhost --port 5000

# UDP Client
python streaming_client.py --protocol udp --host localhost --port 5000
```

### 4. Run Protocol Comparison
```bash
python streaming_comparison.py --video sample_video.mp4 --duration 30
```

## Usage Examples

### Basic Streaming
```bash
# Terminal 1: Start server
python streaming_server.py --video my_video.mp4 --protocol tcp

# Terminal 2: Start client
python streaming_client.py --protocol tcp
```

### Protocol Comparison
```bash
# Run automated comparison test
python streaming_comparison.py --video sample_video.mp4 --duration 60
```

## Command Line Options

### Streaming Server
```bash
python streaming_server.py [OPTIONS]

Options:
  --host HOST        Server host (default: localhost)
  --port PORT        Server port (default: 5000)
  --protocol PROTOCOL Streaming protocol: tcp or udp (default: tcp)
  --video VIDEO      Path to video file (required)
```

### Streaming Client
```bash
python streaming_client.py [OPTIONS]

Options:
  --host HOST        Server host (default: localhost)
  --port PORT        Server port (default: 5000)
  --protocol PROTOCOL Streaming protocol: tcp or udp (default: tcp)
```

### Comparison Tool
```bash
python streaming_comparison.py [OPTIONS]

Options:
  --video VIDEO      Path to video file (default: sample_video.mp4)
  --duration SECONDS Test duration in seconds (default: 30)
  --create-sample    Create sample video for testing
```

## Key Features Explained

### 1. Buffering System
The client implements a sophisticated buffering system to handle network jitter:

- **Buffer Threshold**: Starts playing when buffer has 5 frames
- **Buffer Size**: Maintains up to 30 frames (1 second at 30fps)
- **Overflow Protection**: Drops old frames when buffer is full
- **Underrun Protection**: Pauses playback when buffer is empty

### 2. Protocol Differences

#### TCP Streaming
- **Reliability**: Guaranteed delivery of all frames
- **Ordering**: Frames arrive in correct order
- **Error Correction**: Automatic retransmission of lost packets
- **Latency**: Higher due to acknowledgment overhead
- **Use Case**: When reliability is more important than latency

#### UDP Streaming
- **Latency**: Lower latency, no acknowledgment overhead
- **Bandwidth**: More efficient, less protocol overhead
- **Reliability**: No guaranteed delivery
- **Ordering**: No ordering guarantees
- **Use Case**: When low latency is critical and some frame loss is acceptable

### 3. Real-time Statistics
The client displays real-time metrics:
- Frame rate
- Buffer status
- Network latency
- Dropped frames
- Protocol type

## Technical Implementation

### Frame Processing Pipeline
1. **Server**: Captures video frames → Encodes as JPEG → Serializes with metadata
2. **Network**: Transmits via TCP/UDP with frame headers
3. **Client**: Receives frames → Deserializes → Decodes → Buffers → Displays

### Buffering Algorithm
```python
# Buffer management
if buffer_size >= threshold and not playing:
    start_playback()
elif buffer_size >= max_size:
    drop_oldest_frames()
elif buffer_size == 0:
    pause_playback()
```

### Frame Serialization
```python
# Frame structure
{
    'frame_id': int,      # Sequential frame number
    'timestamp': float,   # Server timestamp
    'size': int,         # Frame data size
    'data': bytes        # JPEG encoded frame
}
```

## Performance Considerations

### Network Requirements
- **Bandwidth**: ~2-5 Mbps for 640x480 video at 30fps
- **Latency**: <100ms recommended for real-time streaming
- **Packet Loss**: UDP can handle up to 5% loss gracefully

### Optimization Tips
1. **Video Quality**: Adjust JPEG quality (default: 80) for bandwidth/quality tradeoff
2. **Frame Rate**: Lower frame rate reduces bandwidth requirements
3. **Resolution**: Smaller frames = less bandwidth
4. **Buffer Size**: Larger buffers handle more jitter but increase latency

## Troubleshooting

### Common Issues

1. **"Could not open video file"**
   - Check file path and format
   - Ensure video file is not corrupted
   - Try with sample video: `python streaming_comparison.py --create-sample`

2. **"Connection refused"**
   - Check if server is running
   - Verify host and port settings
   - Check firewall settings

3. **Poor video quality**
   - Increase JPEG quality in server code
   - Check network bandwidth
   - Reduce frame rate or resolution

4. **High latency**
   - Use UDP protocol for lower latency
   - Reduce buffer size
   - Check network conditions

### Debug Mode
Enable debug logging:
```python
logging.basicConfig(level=logging.DEBUG)
```

## Learning Outcomes

This project demonstrates:

1. **Real-time Data Transfer**: How to stream media in real-time
2. **Latency Handling**: Techniques to minimize and manage latency
3. **Buffering Strategies**: How to handle network jitter and packet loss
4. **Transport Protocols**: Differences between TCP and UDP for streaming
5. **Network Programming**: Socket programming for media streaming
6. **Performance Optimization**: Balancing quality, latency, and reliability

## Extensions

Potential enhancements:
- Audio streaming support
- Multi-client broadcasting
- Adaptive bitrate streaming
- Network congestion control
- Encryption for secure streaming
- Web-based client interface

## License

This project is for educational purposes. Feel free to modify and extend for your learning needs.
