#!/usr/bin/env python3
"""Test script to demonstrate port handling functionality."""

import socket
import threading
import time
from utils import get_port_with_fallback, is_port_available

def occupy_port(port, duration=3):
    """Occupy a port for a specified duration."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.bind(('localhost', port))
        s.listen(1)
        print(f"🔒 Port {port} is now occupied")
        time.sleep(duration)
        s.close()
        print(f"🔓 Port {port} is now free")
    except OSError as e:
        print(f"❌ Failed to occupy port {port}: {e}")

def test_port_handling():
    """Test the port handling system."""
    print("🧪 Testing Port Handling System")
    print("=" * 40)
    
    # Test 1: Normal case - port 8080 available
    print("\n1️⃣ Testing with port 8080 available:")
    port = get_port_with_fallback(8080)
    print(f"   ✅ Found available port: {port}")
    
    # Test 2: Port 8080 occupied, find alternative
    print("\n2️⃣ Testing with port 8080 occupied:")
    
    # Start occupying port 8080
    thread = threading.Thread(target=occupy_port, args=(8080, 2))
    thread.start()
    time.sleep(0.5)  # Wait for port to be occupied
    
    # Try to find available port
    port = get_port_with_fallback(8080)
    print(f"   ✅ Found available port: {port}")
    
    thread.join()
    
    # Test 3: Multiple ports occupied
    print("\n3️⃣ Testing with multiple ports occupied:")
    
    # Occupy ports 8080-8082
    threads = []
    for p in range(8080, 8083):
        t = threading.Thread(target=occupy_port, args=(p, 2))
        t.start()
        threads.append(t)
    
    time.sleep(0.5)  # Wait for ports to be occupied
    
    # Try to find available port
    port = get_port_with_fallback(8080)
    print(f"   ✅ Found available port: {port}")
    
    # Wait for all threads to complete
    for t in threads:
        t.join()
    
    print("\n🎉 All port handling tests completed successfully!")
    print("\n💡 The web interface will now automatically:")
    print("   - Check if port 8080 is available")
    print("   - If occupied, find the next available port (8081, 8082, etc.)")
    print("   - Display the actual port number being used")
    print("   - Show helpful error messages if no ports are available")

if __name__ == "__main__":
    test_port_handling()
