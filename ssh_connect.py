#!/usr/bin/env python3
"""SSH Connection Script using Paramiko"""

import paramiko
import sys
import socket

def try_ssh_connection(host, port, username, password):
    """Attempt SSH connection with various settings"""
    print(f"Attempting SSH to {host}:{port} as {username}...")

    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())

    try:
        # Try with different timeout and settings
        client.connect(
            hostname=host,
            port=port,
            username=username,
            password=password,
            timeout=30,
            allow_agent=False,
            look_for_keys=False,
            banner_timeout=30
        )

        print("✓ SSH Connection Successful!")

        # Test with a simple command
        stdin, stdout, stderr = client.exec_command('hostname && whoami && uptime')
        output = stdout.read().decode()
        error = stderr.read().decode()

        if output:
            print(f"Output:\n{output}")
        if error:
            print(f"Errors:\n{error}")

        return client

    except paramiko.AuthenticationException as e:
        print(f"✗ Authentication failed: {e}")
    except paramiko.SSHException as e:
        print(f"✗ SSH Exception: {e}")
    except socket.timeout:
        print(f"✗ Connection timed out to {host}:{port}")
    except socket.error as e:
        print(f"✗ Socket error: {e}")
    except Exception as e:
        print(f"✗ Error: {type(e).__name__}: {e}")

    return None

def main():
    # VPS credentials
    host = "51.75.167.98"
    username = "root"
    password = "yKZjTzqgEVOvQ8xpagfHI2L5uFyLdzBGhqOQzo"

    # Try standard port
    ports_to_try = [22, 2222, 22222, 2022, 222, 8022]

    for port in ports_to_try:
        print(f"\n--- Trying port {port} ---")
        client = try_ssh_connection(host, port, username, password)
        if client:
            # Interactive mode
            print("\nSSH session established. Type commands (or 'exit' to quit):")
            while True:
                try:
                    cmd = input("$ ")
                    if cmd.lower() in ['exit', 'quit']:
                        break
                    stdin, stdout, stderr = client.exec_command(cmd)
                    print(stdout.read().decode())
                    err = stderr.read().decode()
                    if err:
                        print(f"stderr: {err}")
                except KeyboardInterrupt:
                    break
            client.close()
            return

    print("\n✗ Could not connect on any port")

if __name__ == "__main__":
    main()
