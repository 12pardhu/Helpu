"""Verify PostgreSQL serializes competing refresh-token rotations.

Uses a uniquely named disposable table and two independent connections. This
checks PostgreSQL row-lock semantics only; it is not an end-to-end API test.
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

    table = "nova_refresh_lock_probe_" + uuid.uuid4().hex
    quoted = '"' + table + '"'
    with psycopg.connect(url, autocommit=True) as setup:
        setup.execute(
            f"CREATE TABLE {quoted} (token_hash text PRIMARY KEY, revoked boolean NOT NULL)"
        )
        setup.execute(
            f"INSERT INTO {quoted} (token_hash, revoked) VALUES (%s, false)",
            ("synthetic-token",),
        )

    second_started = threading.Event()
    second_result = []
    second_error = []

    try:
        with psycopg.connect(url) as first:
            first_row = first.execute(
                f"SELECT token_hash FROM {quoted} WHERE token_hash=%s AND revoked=false FOR UPDATE",
                ("synthetic-token",),
            ).fetchone()
            if first_row is None:
                raise AssertionError("first transaction failed to lock available token")

            def competing_rotation():
                try:
                    with psycopg.connect(url) as second:
                        second_started.set()
                        row = second.execute(
                            f"SELECT token_hash FROM {quoted} WHERE token_hash=%s AND revoked=false FOR UPDATE",
                            ("synthetic-token",),
                        ).fetchone()
                        second_result.append(row)
                except Exception as exc:  # surfaced in main thread
                    second_error.append(exc)

            worker = threading.Thread(target=competing_rotation, daemon=True)
            worker.start()
            if not second_started.wait(timeout=5):
                raise AssertionError("second transaction did not start")

            # Commit revocation while the competing SELECT FOR UPDATE is waiting.
            first.execute(
                f"UPDATE {quoted} SET revoked=true WHERE token_hash=%s",
                ("synthetic-token",),
            )
            first.commit()
            worker.join(timeout=10)
            if worker.is_alive():
                raise AssertionError("competing refresh lookup did not finish")
            if second_error:
                raise second_error[0]
            if second_result != [None]:
                raise AssertionError(
                    f"competing refresh unexpectedly acquired token: {second_result!r}"
                )
    finally:
        with psycopg.connect(url, autocommit=True) as cleanup:
            cleanup.execute(f"DROP TABLE IF EXISTS {quoted}")

    print("PASS: concurrent PostgreSQL refresh lookup cannot reuse a token after rotation.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
