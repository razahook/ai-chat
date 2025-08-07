import os
import sys

# --- Define the directory to scan here ---
# This is the line that replaces the need for the batch file.
ROOT_DIR = r"C:\Users\john\Desktop\New folder (5)"
# -----------------------------------------

TARGET_EMOJI = "\U0001f310"
REPLACEMENT = ""

def fix_files(root_dir):
    fixed_files = 0
    # Check if the directory exists before scanning
    if not os.path.isdir(root_dir):
        print(f"Error: Directory not found at '{root_dir}'")
        return

    print(f"Scanning directory: {root_dir}")
    for subdir, _, files in os.walk(root_dir):
        for filename in files:
            if filename.endswith(".py"):
                full_path = os.path.join(subdir, filename)
                try:
                    # Read the file
                    with open(full_path, "r", encoding="utf-8") as f:
                        lines = f.readlines()

                    # Check if changes are needed
                    content = "".join(lines)
                    if TARGET_EMOJI in content:
                        new_content = content.replace(TARGET_EMOJI, REPLACEMENT)
                        
                        # Write the changes back
                        with open(full_path, "w", encoding="utf-8") as f:
                            f.write(new_content)
                        
                        print(f"Fixed emoji in: {full_path}")
                        fixed_files += 1

                except Exception as e:
                    print(f"Error processing file: {full_path}\nException: {e}")
                    continue
    
    print(f"\nDone. Fixed emoji in {fixed_files} file(s).")

# --- Main execution block ---
fix_files(ROOT_DIR)

# Add a pause at the end so the window doesn't close immediately
input("\nPress Enter to exit...")