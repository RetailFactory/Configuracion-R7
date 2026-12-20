import base64, json, hashlib, secrets, subprocess
# Bootstrap only. Never replace an existing definition or client credential.
def available(resource):
    result = subprocess.run(
        ["kubectl", "-n", "r7-dev", "get", resource, "--ignore-not-found", "-o", "name"],
        check=True, capture_output=True, text=True,
    )
    return not result.stdout.strip()


for resource in ["secret/r7-rabbitmq-client", "secret/r7-rabbitmq-definitions",
                 "pvc/data-r7-rabbitmq-0", "statefulset/r7-rabbitmq"]:
    if not available(resource):
        raise SystemExit("Instalación existente. Restablezca el respaldo antes de continuar.")


password=secrets.token_hex(32)
salt=secrets.token_bytes(4)
pwdhash=base64.b64encode(salt+hashlib.sha256(salt+password.encode()).digest()).decode()
scope=r'^r7\.external-transfers\..+$'
definitions={
 'vhosts':[{'name':'transfers'}],
 'users':[{'name':'r7dev','password_hash':pwdhash,'hashing_algorithm':'rabbit_password_hashing_sha256','tags':[]}],
 'permissions':[{'user':'r7dev','vhost':'transfers','configure':scope,'write':'('+scope+'|^amq.default$)','read':scope}],
 'policies':[{'name':'bound-queues','vhost':'transfers','pattern':scope,'apply-to':'queues','priority':10,'definition':{'max-length-bytes':33554432,'max-length':2000,'overflow':'reject-publish'}}]
}
url='amqp://r7dev:'+password+'@r7-rabbitmq:5672/transfers?heartbeat=30'

for name, key, value in [
    ("r7-rabbitmq-definitions", "definitions.json", json.dumps(definitions)),
    ("r7-rabbitmq-client", "RABBITMQ_URL", url),
]:
    obj = {
        "apiVersion": "v1", "kind": "Secret", "type": "Opaque",
        "metadata": {"name": name, "namespace": "r7-dev"},
        "stringData": {key: value},
    }
    subprocess.run(["kubectl", "create", "-f", "-"], input=json.dumps(obj), text=True, check=True)
