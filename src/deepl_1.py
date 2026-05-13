import time
from cdp_helper import Browserclient

class Translator():
    def __init__(self, exec_path=None):
        self.client = Browserclient(exec_path)
        self.client.setup_connection("https://www.deepl.com/en/translator")
    
    def translate(self, text):
        print(f"\nTranslating: {text}")
        client : Browserclient = self.client
        client.evaluate_js(
            """document.getElementsByTagName("d-textarea")[1].children[0].innerHTML = ''"""
        )
        client.evaluate_js(
            """document.querySelector('button[data-testid="translator-source-clear-button"]').click()"""
        )
        
        # --- FIX: DOM Race Condition ---
        # We must wait for the clear button to actually wipe the output box.
        # Otherwise, the script instantly reads the OLD translation before it disappears!
        for _ in range(20):
            res = client.evaluate_js("""document.getElementsByTagName("d-textarea")[1].textContent""")
            if not res.get("result", {}).get("value"):
                break
            time.sleep(0.05)
            
        client.evaluate_js(
            """document.getElementsByTagName("d-textarea")[0].focus()"""
        )
        client.send_cdp_command("Input.insertText", {"text": text})
        # wait for translation to complete
        for i in range(1000):
            res = client.evaluate_js(
                """document.getElementsByTagName("d-textarea")[1].textContent"""
            )
            if res.get("exceptionDetails"):
                print(res)
                raise Exception(res.get("result", {}).get("description"))
            else:
                value = res.get("result", {}).get("value")
                if value:
                    return value
            time.sleep(0.1)
        
    def clear_tracking_cookies(self):
        print("\n[SYSTEM] Fetching all cookies to perform selective wipe...")
        
        # 1. Get every cookie for both deepL domains
        res = self.client.send_cdp_command("Network.getCookies", {"urls": ["https://deepl.com", "https://www.deepl.com"]})
        cookies = res.get("cookies", [])
        
        # 2. Iterate through them and delete everything EXCEPT 'il'
        for cookie in cookies:
            cookie_name = cookie.get("name")
            
            # The 'il' cookie is safe!
            if cookie_name == "il":
                print(f"[SAFE] Preserving cookie: {cookie_name}")
                continue
                
            # Delete the tracking cookie
            self.client.send_cdp_command("Network.deleteCookies", {
                "name": cookie_name,
                "domain": cookie.get("domain"),
                "path": cookie.get("path")
            })
            print(f"[DELETED] Nuked cookie: {cookie_name}")
            
        # 3. Wipe the DOM storage just to be safe, then refresh!
        self.client.evaluate_js("window.localStorage.clear(); window.sessionStorage.clear();")
        self.client.send_cdp_command("Page.reload")
        time.sleep(3)

    def close(self):
        self.client.close()