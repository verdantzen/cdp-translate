import time
import csv
import os
import re
import textwrap

def extract_and_inject(input_path, output_path, translator, logger):
    
    # --- The Resume Check! ---
    if os.path.exists(output_path):
        logger.info(f"Found existing output file! Resuming from: {output_path}")
        with open(output_path, "r", encoding="utf-8") as f:
            lines = f.readlines()
    else:
        logger.info(f"Opening {input_path} for reading...")
        with open(input_path, "r", encoding="utf-8") as f:
            lines = f.readlines()
        
    csv_path = f"{output_path}_dictionary.csv"
    
    # Initialize the CSV with a header ONLY if it doesn't already exist
    if not os.path.exists(csv_path):
        with open(csv_path, "w", encoding="utf-8-sig", newline="") as csv_file:
            writer = csv.writer(csv_file)
            writer.writerow(["Original Text", "Deepl Translated"])
            
    for i in range(len(lines)):
        if lines[i].startswith(("    # ", "    old ")) and '"' in lines[i]:
            target_line = lines[i+1]
            
            # Look for empty quotes to indicate an untranslated line.
            # This safely catches tags like 'with sshake' that appear AFTER the quotes!
            if '""' in target_line:
                parts = lines[i].split('"')
                original_text = parts[-2]
                
                # Safety check: If the original Chinese text was literally empty, skip it.
                if not original_text.strip():
                    continue
                
                english_text = ""
                attempt = 1
                
                while True:
                    try:
                        logger.debug(f"Translating: {original_text}")
                        english_text = translator.translate(original_text)
                        break
                    except Exception as e:
                        logger.warning(f"Translation failed (Attempt {attempt}): {e}")
                        
                        if attempt >= 3:
                            logger.warning("Max retries hit! DeepL limit reached. Wiping tracking cookies and refreshing...")
                            #translator.clear_tracking_cookies()
                            
                            input("\n[ACTION REQUIRED] Please change your VPN/IP in Windows. Your DeepL tracking cookies have been wiped safely. Press ENTER in this terminal when you are ready to resume...\n")
                            
                            #logger.info("Refreshing browser to bypass limit...")
                            #translator.client.send_cdp_command("Page.reload")
                            time.sleep(3)
                            
                            attempt = 1 # Reset the counter to try this exact line again!
                        else:
                            logger.info("Sleeping 3 seconds before retrying...")
                            time.sleep(3)
                            attempt += 1
                lines[i+1] = f'"{english_text}"'.join(target_line.rsplit('""', 1))
                
                # --- SAVE IMMEDIATELY ---
                # 1. Overwrite the .rpy file with the updated lines
                with open(output_path, "w", encoding="utf-8") as f:
                    f.writelines(lines)
                
                # 2. Append the new translation to the CSV file
                with open(csv_path, "a", encoding="utf-8-sig", newline="") as csv_file:
                    writer = csv.writer(csv_file)
                    writer.writerow([original_text, english_text])
                    
                time.sleep(0.5)    
    
def apply_textwrap(input_path, max_length):
    import logging
    logger = logging.getLogger("TranslatorCLI")
    logger.info(f"Scanning {input_path} for lines over {max_length} characters...")
    
    with open(input_path, "r", encoding="utf-8") as f:
        lines = f.readlines()
        
    new_lines = []
    
    for line in lines:
        stripped_line = line.strip()
        
        # Check if the line is a dialogue line
        # We must explicitly IGNORE lines starting with 'old ' or 'new ' because those are 
        # string mappings for UI/Menus, and breaking them into multiple lines will crash Ren'Py!
        if '"' in line and not stripped_line.startswith("#") and not stripped_line.startswith("old ") and not stripped_line.startswith("new "):
            # Extract the prefix (e.g., '    qc "'), the text, and the suffix ('"\n')
            match = re.search(r'^(.*?)"([^"]+)"(.*)$', line)
            
            if match:
                prefix = match.group(1) + '"'
                english_text = match.group(2)
                suffix = '"' + match.group(3)
                
                # Check if it actually exceeds the limit
                if len(english_text) > max_length:
                    
                    # --- NEW: Extract Ren'Py Formatting Tags! ---
                    # If the text has {color=...}{i} at the start and {/i}{/color} at the end,
                    # we must extract them so we don't accidentally slice a tag in half!
                    start_tags_match = re.match(r'^(\{[^{}]+\})+', english_text)
                    start_tags = start_tags_match.group(0) if start_tags_match else ""
                    
                    end_tags_match = re.search(r'(\{[^{}]+\})+$', english_text)
                    end_tags = end_tags_match.group(0) if end_tags_match else ""
                    
                    # Isolate the pure text
                    core_text = english_text[len(start_tags):]
                    if end_tags:
                        core_text = core_text[:-len(end_tags)]
                        
                    # --- SAFETY BYPASS ---
                    # If there are STILL tags hiding inside the core text, do not wrap it!
                    if "{" in core_text or "}" in core_text:
                        logger.warning(f"[SKIPPED] Auto-wrap bypassed for complex inline tags: {english_text}")
                        new_lines.append(line)
                        continue
                    
                    # 1. Try to split nicely at grammatical sentence boundaries
                    sentences = re.split(r'(?<=[.!?])\s+', core_text)
                    
                    chunks = []
                    for sentence in sentences:
                        if not sentence.strip(): 
                            continue
                            
                        # 2. If a single run-on sentence is STILL longer than the max length, 
                        # we fall back to the textwrap module to split it safely at spaces.
                        if len(sentence) > max_length:
                            chunks.extend(textwrap.wrap(sentence, width=max_length))
                        else:
                            chunks.append(sentence.strip())
                            
                    # Inject all our new clicks!
                    for idx, chunk in enumerate(chunks):
                        # Re-apply the formatting tags to every single chunk so the color/italics persist!
                        formatted_chunk = f"{start_tags}{chunk}{end_tags}"
                        
                        if idx == 0:
                            # For the VERY FIRST click, we append the original suffix (which contains the 'with sshake' animation)
                            # We also explicitly add \n because the regex strips the trailing newline!
                            new_lines.append(f'{prefix}{formatted_chunk}{suffix}\n')
                        else:
                            # For all subsequent clicks, we DO NOT copy the animation, otherwise the screen shakes twice!
                            # We just close the quote and add a standard newline.
                            new_lines.append(f'{prefix}{formatted_chunk}"\n')
                    
                    # Move to the next line in the file so we don't append the original long line
                    continue 
                    
        # If the line was short, or wasn't dialogue, keep it exactly as it was
        new_lines.append(line)
        
    # Save the cleaned file
    output_path = str(input_path).replace(".rpy", "_wrapped.rpy")
    logger.info(f"Saving formatted script to {output_path}...")
    with open(output_path, "w", encoding="utf-8") as f:
        f.writelines(new_lines)