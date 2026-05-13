import argparse
import logging
import sys
from pathlib import Path
from deepl_1 import Translator
from rpy_parser import extract_and_inject
from rpy_parser import apply_textwrap

def setup_logger(debug_mode):
    # logging format config
    log_level = logging.DEBUG if debug_mode else logging.INFO
    log_format = "%(asctime)s - %(levelname)s - %(message)s"
    
    logging.basicConfig(
        level=log_level,
        format=log_format,
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler("bulk_translator.log", encoding="utf-8")
        ]
    )
    return logging.getLogger("TranslatorCLI")

def parse_args():
    # Setup terminal commands to avoid hardcoded vars
    parser = argparse.ArgumentParser(description="Bulk translation for renpy games using CDP")
    
    # Requisite positional argument
    parser.add_argument("input_file", type=str, help="Path to the .rpy script file to be translated")
    
    # Optional flags
    parser.add_argument("--output", "-o", type=str, default=None, 
                        help="Output file path (default: append '_translated')")
    parser.add_argument("--chrome-path", type=str, default=None,
                        help="Path to Chrome/Edge. Auto-detected if omitted.")
    parser.add_argument("--debug", action="store_true",
                        help="Enable verbose debug logging")
    parser.add_argument("--text-wrap", type=int,
                        help="Text-wrapping utility for overflowing text, set max")
    parser.add_argument("--cdp-debug", action="store_true",
                        help="Launch browser and enter an interactive CDP REPL loop")
    
    return parser.parse_args()

def main():
    args = parse_args()
    logger = setup_logger(args.debug)
    
    # wait to boot the browser until can ascertain that file exist
    input_path = Path(args.input_file)
    if not input_path.exists() or input_path.suffix != ".rpy":
        logger.error(f"Input file/folder not found: {input_path.absolute()}")
        sys.exit(1)
    
    if args.text_wrap:
        try:
            logger.info("Doing the text wrap util thingy...")
            apply_textwrap(input_path, args.text_wrap)
            sys.exit(0)
        except Exception as e:
            logger.error(f"Pipeline error occured: {e}", exc_info=args.debug)
            sys.exit(1)
            
    if args.cdp_debug:
        logger.info("Entering CDP Debug REPL Mode...")
        translator = Translator(exec_path=args.chrome_path)
        import json
        print("\n" + "="*40)
        print(" CDP Debug REPL")
        print(" Type 'exit' or 'quit' to close.")
        print("="*40)
        while True:
            try:
                cmd = input("\nCDP Method (e.g. Network.getCookies)> ").strip()
                if cmd.lower() in ('exit', 'quit'):
                    break
                if not cmd: 
                    continue
                
                # Custom intercept so you can test your new Python method!
                if cmd == "clear_tracking_cookies":
                    translator.clear_tracking_cookies()
                    print("\n[SUCCESS] Tracking cookies cleared!")
                    continue
                
                params_str = input("Params JSON (e.g. {\"urls\": [\"https://deepl.com\"]}) or leave blank> ").strip()
                params = None
                if params_str:
                    params = json.loads(params_str)
                    
                print("Sending...")
                res = translator.client.send_cdp_command(cmd, params)
                print(json.dumps(res, indent=2))
            except Exception as e:
                print(f"ERROR: {e}")
                
        translator.close()
        sys.exit(0)
    
    # output handling
    output_path = args.output if args.output else f"{input_path.stem}.translated"
    logger.info("Initializing Translation Pipeline...")
    logger.info(f"Target: {input_path.name}")
    
    translator = None
    try:
        # Boot up Chromniun and attach Websocket
        logger.info(f"Booting Chrominum from: {args.chrome_path}")
        translator = Translator(exec_path=args.chrome_path)
        
        # Pause for manual user configuration!
        input("\n[PAUSED] The browser is open. Please configure your DeepL glossary and settings in the browser window now. Press ENTER in this terminal when you are ready to begin translating...\n")
        
        # Do file parsing (`for` loops and handle retries internally)
        extract_and_inject(input_path, output_path, translator, logger)
        
        logger.info(f"Translation finished! File saved to {output_path}")
    
    except KeyboardInterrupt:
        logger.warning("\nUser cancelled process. Safely aborting...")
        # figure out safe save logic for rpy_parser if it was mid-file
        sys.exit(0)
    
    except Exception as e:
        logger.error(f"Pipeline error occured: {e}", exc_info=args.debug) # `exc_info = true` required for passing the full stack trace into the message for some reason
        sys.exit(1)    
        
    finally:
        if translator:
            logger.info("Terminating browser connection...")
            translator.close()
        
if __name__ == "__main__":
    main()