import requests

base = "http://python-backend:5187"

for endpoint in ("/health", "/api/message", "/api/compute?seconds=1"):
    response = requests.get(base + endpoint, timeout=20)
    response.raise_for_status()
    print(endpoint, "->", response.status_code, response.json())

hostnames = set()

for _ in range(20):
    response = requests.get(base + "/api/info", timeout=10)
    response.raise_for_status()
    hostnames.add(response.json()["hostname"])

print("\nA Service-en keresztul elert backendpeldanyok:")
for hostname in sorted(hostnames):
    print(" -", hostname)

print("Kulonbozo backendpeldanyok szama:", len(hostnames))
if len(hostnames) < 2:
    raise SystemExit("A ket backend elereset meg nem sikerult igazolni.")
