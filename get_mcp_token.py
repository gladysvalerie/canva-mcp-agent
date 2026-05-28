# get_mcp_token.py
import base64
import hashlib
import json
import secrets
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer

REDIRECT_URI = "http://127.0.0.1:8000/callback"
MCP_RESOURCE = "https://mcp.canva.com/mcp"


def post_json(url, payload):
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
    )
    try:
        return json.loads(urllib.request.urlopen(req).read())
    except urllib.error.HTTPError as e:
        print(f"\nRequest failed: HTTP {e.code} {e.reason}")
        print(e.read().decode())
        raise


def post_form(url, payload, client_id, client_secret=None):
    headers = {"Content-Type": "application/x-www-form-urlencoded"}
    if client_secret:
        credentials = base64.b64encode(f"{client_id}:{client_secret}".encode()).decode()
        headers["Authorization"] = f"Basic {credentials}"
    else:
        payload["client_id"] = client_id

    req = urllib.request.Request(
        url,
        data=urllib.parse.urlencode(payload).encode(),
        headers=headers,
    )
    try:
        return json.loads(urllib.request.urlopen(req).read())
    except urllib.error.HTTPError as e:
        print(f"\nToken exchange failed: HTTP {e.code} {e.reason}")
        print(e.read().decode())
        raise


client = post_json(
    "https://mcp.canva.com/register",
    {
        "client_name": "Local Canva MCP test client",
        "redirect_uris": [REDIRECT_URI],
        "grant_types": ["authorization_code"],
    },
)

client_id = client["client_id"]
client_secret = client.get("client_secret")

verifier = secrets.token_urlsafe(96)
challenge = base64.urlsafe_b64encode(
    hashlib.sha256(verifier.encode()).digest()
).rstrip(b"=").decode()
state = secrets.token_urlsafe(32)

auth_url = (
    "https://mcp.canva.com/authorize"
    f"?client_id={urllib.parse.quote(client_id)}"
    f"&response_type=code"
    f"&redirect_uri={urllib.parse.quote(REDIRECT_URI)}"
    f"&code_challenge={challenge}"
    f"&code_challenge_method=S256"
    f"&state={state}"
    f"&resource={urllib.parse.quote(MCP_RESOURCE)}"
)

print("\nOpening browser for Canva MCP authorization...")
webbrowser.open(auth_url)

auth_code = None


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        global auth_code
        params = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(self.path).query))
        if params.get("state") != state:
            print("\nWarning: callback state did not match.")
        if "error" in params:
            print(f"\nCanva MCP authorization error: {params.get('error')}")
            print(f"Description: {params.get('error_description', '')}")
        auth_code = params.get("code")
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"<h2>Done! You can close this tab.</h2>")

    def log_message(self, *_):
        pass


HTTPServer(("127.0.0.1", 8000), Handler).handle_request()

if not auth_code:
    raise SystemExit("No authorization code received from Canva MCP.")

token_data = post_form(
    "https://mcp.canva.com/token",
    {
        "grant_type": "authorization_code",
        "code": auth_code,
        "code_verifier": verifier,
        "redirect_uri": REDIRECT_URI,
        "resource": MCP_RESOURCE,
    },
    client_id,
    client_secret,
)

print(f"\nCANVA_ACCESS_TOKEN={token_data['access_token']}")
if "refresh_token" in token_data:
    print(f"\nCANVA_REFRESH_TOKEN={token_data['refresh_token']}")
print("\nCopy CANVA_ACCESS_TOKEN into your .env.")
