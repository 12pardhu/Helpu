"""Verify one-time account-token consumption is serialized by row locking.

This disposable PostgreSQL probe models reset/verification token consumption.
It tests lock semantics, not the full HTTP endpoints.
"""
import os
import threading
import uuid

import psycopg


def main() -> int:
    url = os.getenv("DATABASE_URL", "")
    if url.startswith("postgresql+psycopg://"):
        url = url.replace("postgresql+psycopg://", "postgresql://", 1)
    if not url.startswith("postgresql://"):
        raise SystemExit("DATABASE_URL must point to disposable PostgreSQL")

    table = "nova_account_token_probe_" + uuid.uuid4().hex
    quoted = '"' + table + '"'
    with psycopg.connect(url, autocommit=True) as setup:
        setup.execute(
            f"CREATE TABLE {quoted} (token_hash text PRIMARY KEY, used boolean NOT NULL)"
        )
        setup.execute(
            f"INSERT INTO {quoted} (token_hash, used) VALUES (%s, false)",
            ("synthetic-one-time-token",),
        )

    second_started = threading.Event()
    second_result = []
    second_error = []

    try:
        with psycopg.connect(url) as first:
            row = first.execute(
                f"SELECT token_hash FROM {quoted} WHERE token_hash=%s AND used=false FOR UPDATE",
                ("synthetic-one-time-token",),
            ).fetchone()
            if row is None:
                raise AssertionError("first consumer did not acquire unused token")

            def competing_consumer():
                try:
                    with psycopg.connect(url) as second:
                        second_started.set()
                        result = second.execute(
                            f"SELECT token_hash FROM {quoted} WHERE token_hash=%s AND used=false FOR UPDATE",
                            ("synthetic-one-time-token",),
                        ).fetchone()
                        second_result.append(result)
                except Exception as exc:
                    second_error.append(exc)

            worker = threading.Thread(target=competing_consumer, daemon=True)
            worker.start()
            if not second_started.wait(timeout=5):
                raise AssertionError("second token consumer did not start")

            first.execute(
                f"UPDATE {quoted} SET used=true WHERE token_hash=%s",
                ("synthetic-one-time-token",),
            )
            first.commit()
            worker.join(timeout=10)
            if worker.is_alive():
                raise AssertionError("competing token consumer did not finish")
            if second_error:
                raise second_error[0]
            if second_result != [None]:
                raise AssertionError(
                    f"one-time token was consumed more than once: {second_result!r}"
                )
    finally:
        with psycopg.connect(url, autocommit=True) as cleanup:
            cleanup.execute(f"DROP TABLE IF EXISTS {quoted}")

    print("PASS: concurrent PostgreSQL account-token consumption is single-use.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
