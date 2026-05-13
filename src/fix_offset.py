import re
import sys
import os

def fix_offset(file_path):
    print(f"Reading {file_path}...")
    with open(file_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()

    # 1. Find all translation blocks (the line index of the target_line)
    blocks = []
    for i in range(len(lines)):
        if lines[i].startswith(("    # ", "    old ")) and '"' in lines[i]:
            blocks.append(i + 1) 

    # 2. Find the block containing the start of the error
    target_text = "How could you have brought him to a place like this?"
    start_idx = -1
    for idx, line_idx in enumerate(blocks):
        if target_text in lines[line_idx]:
            start_idx = idx
            break

    if start_idx == -1:
        print("Error: Target text not found in the file!")
        return

    print(f"Found offset start at block {start_idx} (line {blocks[start_idx] + 1})")

    # 3. Shift all english texts up by 1, starting from start_idx
    for i in range(start_idx - 1, len(blocks) - 1):
        current_target_line_idx = blocks[i]
        next_target_line_idx = blocks[i+1]
        
        # Extract text from the NEXT block
        next_line = lines[next_target_line_idx]
        next_match = re.search(r'^(.*?)"([^"]*)"(.*)$', next_line)
        if not next_match:
            continue
        next_text = next_match.group(2)
        
        # Inject text into CURRENT block, perfectly preserving the prefix and suffix (like "ws n" and "with sshake")
        current_line = lines[current_target_line_idx]
        current_match = re.search(r'^(.*?)"([^"]*)"(.*)$', current_line)
        if current_match:
            prefix = current_match.group(1)
            suffix = current_match.group(3)
            lines[current_target_line_idx] = f'{prefix}"{next_text}"{suffix}\n'
            
    # 4. For the very last block in the file, clear its text to empty "" so the parser re-translates it on next run
    last_idx = blocks[-1]
    last_line = lines[last_idx]
    last_match = re.search(r'^(.*?)"([^"]*)"(.*)$', last_line)
    if last_match:
        prefix = last_match.group(1)
        suffix = last_match.group(3)
        lines[last_idx] = f'{prefix}""{suffix}\n'

    # Save
    with open(file_path, 'w', encoding='utf-8') as f:
        f.writelines(lines)
        
    print("Offset fixed successfully! The last line of the file has been emptied so it can be re-translated.")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python fix_offset.py <path_to_rpy_file>")
    else:
        fix_offset(sys.argv[1])
