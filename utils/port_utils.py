"""Port utility functions for finding available ports."""

import socket
from typing import Optional
from loguru import logger


def find_available_port(start_port: int = 8080, max_attempts: int = 10) -> Optional[int]:
    """
    Find an available port starting from the given port.
    
    Args:
        start_port: Port to start checking from
        max_attempts: Maximum number of ports to check
        
    Returns:
        Available port number or None if none found
    """
    for port in range(start_port, start_port + max_attempts):
        if is_port_available(port):
            return port
    return None


def is_port_available(port: int) -> bool:
    """
    Check if a port is available.
    
    Args:
        port: Port number to check
        
    Returns:
        True if port is available, False otherwise
    """
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.bind(('localhost', port))
            return True
    except OSError:
        return False


def get_port_with_fallback(start_port: int = 8080, max_attempts: int = 10) -> int:
    """
    Get an available port with fallback messaging.
    
    Args:
        start_port: Port to start checking from
        max_attempts: Maximum number of ports to check
        
    Returns:
        Available port number
        
    Raises:
        RuntimeError: If no available port is found
    """
    if is_port_available(start_port):
        logger.info(f"Port {start_port} is available")
        return start_port
    
    logger.warning(f"Port {start_port} is already in use")
    logger.info(f"Searching for an available port starting from {start_port}...")
    
    available_port = find_available_port(start_port, max_attempts)
    
    if available_port is None:
        raise RuntimeError(f"No available port found in range {start_port}-{start_port + max_attempts - 1}")
    
    logger.success(f"Found available port: {available_port}")
    return available_port
