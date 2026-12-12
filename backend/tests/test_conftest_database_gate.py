import os
import sys

import conftest
import pytest

SEEN_AT_IMPORT = os.environ.get("DATABASE_URL", "")

def test_the_gate_is_resolved_before_any_test_module_is_imported():
    if not conftest.DATABASE_URL:
        pytest.skip("no DSN configured at all — there is nothing for the conftest to publish")
    assert SEEN_AT_IMPORT, (
        "a test module read DATABASE_URL at module scope and got nothing, while the conftest had "
        f"already resolved {conftest.DATABASE_URL!r}. Every gated module would skip on this machine."
    )
    assert conftest.is_local_dsn(SEEN_AT_IMPORT) is conftest.HAS_LOCAL_DATABASE, (
        f"the gate disagrees with itself: conftest resolved {conftest.DATABASE_URL!r} but a module "
        f"reading os.environ at import time sees {SEEN_AT_IMPORT!r}"
    )


def test_a_remote_dsn_is_never_treated_as_a_local_one():
    assert conftest.HAS_LOCAL_DATABASE is conftest.is_local_dsn(conftest.DATABASE_URL)

    assert not conftest.is_local_dsn("postgresql://u:p@db.example.net:5432/app")
    assert not conftest.is_local_dsn("postgresql://u:p@managed-pooler.example.net:6543/app")
    assert not conftest.is_local_dsn("postgresql://ci:ci@ci.invalid:5432/no_such_database")
    assert not conftest.is_local_dsn("")

    assert conftest.is_local_dsn("postgresql://postgres:postgres@127.0.0.1:55442/design_workshop")
    assert conftest.is_local_dsn("postgresql://postgres:postgres@localhost:55442/design_workshop")


def test_the_refusal_cannot_be_swallowed_by_the_layers_that_catch_exception():
    assert issubclass(conftest.RemoteDatabaseRefused, BaseException)
    assert not issubclass(conftest.RemoteDatabaseRefused, Exception)

    with pytest.raises(conftest.RemoteDatabaseRefused) as caught:
        try:
            conftest._refuse_remote_database_connection()
        except Exception as exc:  # noqa: BLE001 - the point of the test is that this cannot fire
            pytest.fail(f"a bare `except Exception` swallowed the refusal: {exc!r}")

    message = str(caught.value)
    assert "needs_db" in message
    assert not conftest.DATABASE_URL or conftest.DATABASE_URL not in message


def test_the_refusal_is_armed_exactly_when_the_gate_is_closed():
    prisma_module = sys.modules.get("prisma")
    if conftest.HAS_LOCAL_DATABASE:
        if prisma_module is not None:
            assert (
                getattr(prisma_module.Prisma.connect, "__name__", "")
                != "_refuse_remote_database_connection"
            ), "the gate is OPEN (a local DSN) and connections are being refused anyway"
        return
    armed = conftest._arm_remote_database_refusal()
    assert armed is (prisma_module is not None and hasattr(prisma_module, "Prisma"))
    if armed:
        assert (
            prisma_module.Prisma.connect.__name__ == "_refuse_remote_database_connection"
        ), "the gate is CLOSED and a real Prisma.connect is still reachable"
