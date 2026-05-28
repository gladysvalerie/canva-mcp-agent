# get_token.py
import os, hashlib, base64, secrets, urllib.parse, webbrowser
from http.server import HTTPServer, BaseHTTPRequestHandler
import urllib.request, urllib.error, json

CLIENT_ID     = input("Client ID: ").strip()
CLIENT_SECRET = input("Client Secret: ").strip()
REDIRECT_URI  = "http://127.0.0.1:8000/callback"
SCOPES = "design:meta:read profile:read"

# PKCE
verifier  = secrets.token_urlsafe(96)
challenge = base64.urlsafe_b64encode(
    hashlib.sha256(verifier.encode()).digest()
).rstrip(b"=").decode()
state = secrets.token_urlsafe(32)

auth_url = (
    "https://www.canva.com/api/oauth/authorize"
    f"?client_id={CLIENT_ID}"
    f"&response_type=code"
    f"&redirect_uri={urllib.parse.quote(REDIRECT_URI)}"
    f"&scope={urllib.parse.quote(SCOPES)}"
    f"&code_challenge={challenge}"
    f"&code_challenge_method=S256"
    f"&state={state}"
)

print(f"\nOpening browser for Canva authorization...")
webbrowser.open(auth_url)

# Catch the redirect
auth_code = None
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        global auth_code
        params = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(self.path).query))
        if "error" in params:
            print(f"\nCanva authorization error: {params.get('error')}")
            print(f"Description: {params.get('error_description', '')}")
        auth_code = params.get("code")
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"<h2>Done! You can close this tab.</h2>")
    def log_message(self, *_): pass

HTTPServer(("127.0.0.1", 8000), Handler).handle_request()

if not auth_code:
    raise SystemExit("No authorization code received from Canva. Check the browser redirect URL/error.")

# Exchange code for token
credentials = base64.b64encode(f"{CLIENT_ID}:{CLIENT_SECRET}".encode()).decode()
req = urllib.request.Request(
    "https://api.canva.com/rest/v1/oauth/token",
    data=urllib.parse.urlencode({
        "grant_type":    "authorization_code",
        "code":          auth_code,
        "code_verifier": verifier,
        "redirect_uri":  REDIRECT_URI,
    }).encode(),
    headers={
        "Authorization": f"Basic {credentials}",
        "Content-Type":  "application/x-www-form-urlencoded",
    }
)
try:
    token_data = json.loads(urllib.request.urlopen(req).read())
except urllib.error.HTTPError as e:
    print(f"\nToken exchange failed: HTTP {e.code} {e.reason}")
    print(e.read().decode())
    raise

print(f"\nACCESS_TOKEN={token_data['access_token']}")
print(f"\nCopy that into your .env as CANVA_ACCESS_TOKEN=...")
