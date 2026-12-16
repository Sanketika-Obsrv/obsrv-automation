"""Run every Live instance of one Spark (batch) connector on a schedule.

Stand-in for the Kubernetes cron job command-api installs: downloads the connector
package from its release URL (no cloud storage), then runs spark-submit in local
mode once per Live connector instance, every CONNECTOR_INTERVAL_SECONDS.
"""
import io
import os
import subprocess
import tarfile
import time

import psycopg2
import requests

CONNECTOR_IDS = os.environ["CONNECTOR_IDS"].split(",")
SOURCE = os.environ["CONNECTOR_SOURCE"]
MAIN_PROGRAM = os.environ["CONNECTOR_MAIN_PROGRAM"]
MAIN_CLASS = os.environ["CONNECTOR_MAIN_CLASS"]
PACKAGE_URL = os.environ["CONNECTOR_PACKAGE_URL"]
INTERVAL = int(os.environ.get("CONNECTOR_INTERVAL_SECONDS", "300"))
STORAGE = "/data/connectors"
CONFIG = "/data/conf/connectors-scala-config.conf"


def ensure_package():
    path = os.path.join(STORAGE, SOURCE)
    if not os.path.exists(os.path.join(path, MAIN_PROGRAM)):
        print(f"downloading {PACKAGE_URL}", flush=True)
        data = requests.get(PACKAGE_URL, timeout=600).content
        with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tar:
            tar.extractall(STORAGE)
    return path


def live_instances():
    conn = psycopg2.connect(host="postgres", dbname="obsrv", user="postgres",
                            password=os.environ["POSTGRES_PASSWORD"])
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT id FROM connector_instances WHERE connector_id = ANY(%s) AND status = 'Live'",
                        (CONNECTOR_IDS,))
            return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def main():
    path = ensure_package()
    libs = ",".join(os.path.join(path, "libs", f) for f in sorted(os.listdir(os.path.join(path, "libs"))))
    while True:
        try:
            for instance_id in live_instances():
                print(f"running {instance_id}", flush=True)
                subprocess.run([
                    "/opt/spark/bin/spark-submit", "--master", "local[*]",
                    "--jars", libs, "--class", MAIN_CLASS,
                    os.path.join(path, MAIN_PROGRAM),
                    "-f", CONFIG, "-c", instance_id,
                ])
        except Exception as e:
            print(f"error: {e}", flush=True)
        time.sleep(INTERVAL)


if __name__ == "__main__":
    main()
