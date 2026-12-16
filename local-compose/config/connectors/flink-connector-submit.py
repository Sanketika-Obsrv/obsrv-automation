"""Submit the Live instances of one Flink connector to its job manager, and keep checking for new ones.

Stand-in for the helm install command-api runs on Kubernetes: downloads the connector
package from its release URL (no cloud storage), then runs `flink run` once per Live
connector instance.
"""
import io
import os
import subprocess
import tarfile
import time

import psycopg2
import requests

CONNECTOR_ID = os.environ["CONNECTOR_ID"]
SOURCE = os.environ["CONNECTOR_SOURCE"]
MAIN_PROGRAM = os.environ["CONNECTOR_MAIN_PROGRAM"]
PACKAGE_URL = os.environ["CONNECTOR_PACKAGE_URL"]
JOBMANAGER = os.environ["FLINK_JOBMANAGER"]
STORAGE = "/data/connectors"
CONFIG = "/data/flink/conf/connectors-scala-config.conf"


def ensure_package():
    path = os.path.join(STORAGE, SOURCE)
    if not os.path.exists(os.path.join(path, MAIN_PROGRAM)):
        print(f"downloading {PACKAGE_URL}", flush=True)
        data = requests.get(PACKAGE_URL, timeout=300).content
        with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tar:
            tar.extractall(STORAGE)
    return path


def live_instances():
    conn = psycopg2.connect(host="postgres", dbname="obsrv", user="postgres",
                            password=os.environ["POSTGRES_PASSWORD"])
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT id FROM connector_instances WHERE connector_id = %s AND status = 'Live'",
                        (CONNECTOR_ID,))
            return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def main():
    path = ensure_package()
    submitted = set()
    while True:
        try:
            for instance_id in live_instances():
                if instance_id in submitted:
                    continue
                print(f"submitting {CONNECTOR_ID} instance {instance_id}", flush=True)
                result = subprocess.run([
                    "/opt/flink/bin/flink", "run", "-d", "-m", JOBMANAGER,
                    os.path.join(path, MAIN_PROGRAM),
                    "--config.file.path", CONFIG,
                    "--connector.instance.id", instance_id,
                ])
                if result.returncode == 0:
                    submitted.add(instance_id)
        except Exception as e:
            print(f"error: {e}", flush=True)
        time.sleep(30)


if __name__ == "__main__":
    main()
