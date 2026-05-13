import os
import subprocess
import requests
import json
import time
import websocket

def get_default_browser_path():
    # Logic to dynamically find Chrome or Edge
    common_path = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"
    ]
    for path in common_path:
        if os.path.exists(path) and os.path.isfile(path):
            return path
    return None

class Browserclient:
    def __init__(self, exec_path=None, port=9222):
        self.port = port
        self.req_id = 0
        self.ws = None
        
        # Fallback Logic
        if exec_path is None:
            exec_path = get_default_browser_path()
        if exec_path is None:
            raise FileNotFoundError("Could not find Chrome/Edge. Please explicitly pass a valid --chrome-path.")
        
        # Booting Chromium
        print(f"Booting engine: {exec_path}")
        cache = os.path.abspath("browser_cache")
        subprocess.Popen([exec_path, "--no-first-run", f"--remote-debugging-port={port}", f"--user-data-dir={cache}", "--remote-allow-origins=*"])
        time.sleep(2) # wait for browser to open
            
        
    def setup_connection(self, target_url):
        res = requests.put(f"http://127.0.0.1:{self.port}/json/new?{target_url}").json()
        ws_url = res["webSocketDebuggerUrl"]
        #print(res)
        self.ws = websocket.create_connection(ws_url)
    
    def send_cdp_command(self, method, params=None):
        # send json-rpc message over the websocket to the browser
        ws = self.ws
        self.req_id += 1
        rpc_msg = {
            "id": self.req_id,
            "method": method,
            "params": params or {}
        }
        ws.send(json.dumps(rpc_msg))
        
        while True:
            res: dict = json.loads(ws.recv())
            if res.get("id") == self.req_id:
                if "error" in res:
                    raise Exception(f"CDP error occurred: {res['error']}")
                return res.get("result", {})
            
    def evaluate_js(self, expression):
        # helper to run JS inside browser
        return self.send_cdp_command("Runtime.evaluate", {"expression": expression})
    
    def close(self):
        # socket cleanup
        if self.ws:
            self.ws.close()