"""Unit tests for Stage 7 — PostgreSQL Persistence Layer & Micro-Batching Buffer.

Covers:
- PostgresPool connection lifecycle and fallback simulator.
- TransactionRepository batched inserts, exact monetary precision, and idempotency.
- PersistenceBuffer size-triggered and time-triggered async flushes.
- FraudConsumer end-to-end integration with persistence sink.
"""

import asyncio
from decimal import Decimal
from uuid import uuid4

import pytest

from fraud_detection.storage.postgres_pool import (
    InMemoryPostgresConnection,
    PostgresPool,
)
from fraud_detection.storage.transaction_repository import TransactionRepository
from fraud_detection.streaming.consumer import FraudConsumer
from fraud_detection.streaming.persistence_buffer import PersistenceBuffer


@pytest.fixture
def mock_pool() -> PostgresPool:
    """Provide an in-memory mock PostgresPool fixture."""
    return PostgresPool(mock_mode=True)


@pytest.fixture
def repo(mock_pool: PostgresPool) -> TransactionRepository:
    """Provide a TransactionRepository attached to an in-memory mock pool."""
    return TransactionRepository(mock_pool)


@pytest.mark.asyncio
async def test_postgres_pool_lifecycle(mock_pool: PostgresPool) -> None:
    """Test PostgresPool mock mode initialization, acquire, query execution, and closure."""
    await mock_pool.initialize()
    assert mock_pool.mock_mode is True

    async with mock_pool.acquire() as conn:
        assert isinstance(conn, InMemoryPostgresConnection)
        exec_res = await conn.execute("INSERT INTO users VALUES (1, 'test', 'Test')")
        assert exec_res == "INSERT 0 1"

        many_res = await conn.executemany("INSERT INTO users VALUES ($1)", [("a",), ("b",)])
        assert "2" in many_res

        val = await conn.fetchval("SELECT 1")
        assert val is None or val == 1

        async with conn.transaction():
            pass

    await mock_pool.close()


@pytest.mark.asyncio
async def test_repository_save_and_idempotency(repo: TransactionRepository) -> None:
    """Test multi-row batch save, exact monetary precision, and duplicate idempotency."""
    tx_ref = f"tx_test_{uuid4().hex[:8]}"
    u_id = str(uuid4())
    acc_id = str(uuid4())

    decisions = [
        {
            "transaction_id": tx_ref,
            "user_id": u_id,
            "account_id": acc_id,
            "amount": 149.99,
            "currency": "USD",
            "merchant_category": "retail",
            "merchant_name": "Apple Store",
            "location_country": "US",
            "location_lat": 37.7749,
            "location_lon": -122.4194,
            "device_id": "dev_ios_1",
            "ip_address": "192.168.1.50",
            "status": "APPROVED",
            "risk_score": 0.0450,
            "features": {"amount_scaled": 1.25, "velocity_1h_count": 1.0},
            "rule_violations": [],
            "timestamp": "2026-10-22T10:00:00Z",
        }
    ]

    # 1. Initial batch insert
    inserted = await repo.save_transactions_batch(decisions)
    assert inserted == 1

    # 2. Verify stored record fidelity and exact precision
    record = await repo.get_transaction_by_ref(tx_ref)
    assert record is not None
    assert record["transaction_ref"] == tx_ref
    assert record["amount"] == Decimal("149.99")
    assert record["status"] == "APPROVED"
    assert record["risk_score"] == Decimal("0.0450")
    assert record["feature_snapshot"]["amount_scaled"] == 1.25

    # 3. Test ON CONFLICT (transaction_ref) DO NOTHING idempotency
    dup_inserted = await repo.save_transactions_batch(decisions)
    assert dup_inserted == 0  # Ignored duplicate without error

    total = await repo.count_transactions()
    assert total == 1


@pytest.mark.asyncio
async def test_repository_queries_and_summary(repo: TransactionRepository) -> None:
    """Test user recent queries and aggregate status summary."""
    u1 = str(uuid4())
    u2 = str(uuid4())

    batch = [
        {
            "transaction_id": f"tx_app_{i}",
            "user_id": u1,
            "account_id": str(uuid4()),
            "amount": 50.0 + i,
            "status": "APPROVED",
            "risk_score": 0.10,
            "timestamp": f"2026-10-22T10:0{i}:00Z",
        }
        for i in range(3)
    ]
    batch.append(
        {
            "transaction_id": "tx_rej_1",
            "user_id": u2,
            "account_id": str(uuid4()),
            "amount": 5000.0,
            "status": "REJECTED",
            "risk_score": 0.95,
            "timestamp": "2026-10-22T11:00:00Z",
        }
    )
    batch.append(
        {
            "transaction_id": "tx_flg_1",
            "user_id": u1,
            "account_id": str(uuid4()),
            "amount": 350.0,
            "status": "FLAGGED",
            "risk_score": 0.60,
            "timestamp": "2026-10-22T12:00:00Z",
        }
    )

    await repo.save_transactions_batch(batch)

    # User recent queries
    u1_txs = await repo.get_user_recent_transactions(u1, limit=10)
    assert len(u1_txs) == 4
    assert u1_txs[0]["status"] == "FLAGGED"  # Most recent

    # Status summary
    summary = await repo.get_status_summary()
    assert summary["total"] == 5
    assert summary["approved_count"] == 3
    assert summary["flagged_count"] == 1
    assert summary["rejected_count"] == 1
    assert summary["total_volume"] == 50.0 + 51.0 + 52.0 + 5000.0 + 350.0

    # Empty batch returns 0
    assert await repo.save_transactions_batch([]) == 0


@pytest.mark.asyncio
async def test_persistence_buffer_size_trigger(repo: TransactionRepository) -> None:
    """Verify that buffer automatically flushes when reaching batch_size."""
    batch_size = 5
    buffer = PersistenceBuffer(
        repository=repo,
        batch_size=batch_size,
        flush_interval_seconds=1.0,  # Long interval so time trigger doesn't fire early
    )
    await buffer.start()

    try:
        # Enqueue exactly batch_size items
        for i in range(batch_size):
            await buffer.add(
                {
                    "transaction_id": f"tx_size_{i}",
                    "user_id": str(uuid4()),
                    "account_id": str(uuid4()),
                    "amount": 25.0,
                    "status": "APPROVED",
                }
            )

        # Allow micro-task switch for worker loop
        await asyncio.sleep(0.05)

        # Verify batch was flushed
        assert buffer.total_flushed == batch_size
        assert buffer.batches_count >= 1
    finally:
        await buffer.stop()


@pytest.mark.asyncio
async def test_persistence_buffer_time_trigger(repo: TransactionRepository) -> None:
    """Verify that buffer flushes after flush_interval even if batch_size is not reached."""
    batch_size = 50
    flush_interval = 0.05  # 50 ms
    buffer = PersistenceBuffer(
        repository=repo,
        batch_size=batch_size,
        flush_interval_seconds=flush_interval,
    )
    await buffer.start()

    try:
        # Enqueue only 3 items (< 50)
        for i in range(3):
            await buffer.add(
                {
                    "transaction_id": f"tx_time_{i}",
                    "user_id": str(uuid4()),
                    "account_id": str(uuid4()),
                    "amount": 10.0,
                    "status": "APPROVED",
                }
            )

        # Before interval: items are in queue
        assert buffer.total_flushed == 0

        # Wait past flush interval
        await asyncio.sleep(0.12)

        # Verify time-based flush occurred
        assert buffer.total_flushed == 3
        assert buffer.batches_count >= 1
    finally:
        await buffer.stop()


@pytest.mark.asyncio
async def test_persistence_buffer_drain_on_stop(repo: TransactionRepository) -> None:
    """Verify that stop() drains any pending buffered items cleanly."""
    buffer = PersistenceBuffer(
        repository=repo,
        batch_size=100,
        flush_interval_seconds=10.0,  # Never flushes automatically
    )
    # Note: we do not even need to start worker loop
    for i in range(10):
        await buffer.add(
            {
                "transaction_id": f"tx_drain_{i}",
                "user_id": str(uuid4()),
                "account_id": str(uuid4()),
                "amount": 99.0,
                "status": "APPROVED",
            }
        )

    assert buffer.queue.qsize() == 10
    # Stop flushes all pending items
    await buffer.stop()
    assert buffer.queue.empty()
    assert buffer.total_flushed == 10
    assert await repo.count_transactions() == 10


@pytest.mark.asyncio
async def test_fraud_consumer_with_persistence_integration() -> None:
    """Test FraudConsumer running synthetic transactions with micro-batch persistence."""
    pool = PostgresPool(mock_mode=True)
    repo = TransactionRepository(pool)
    buffer = PersistenceBuffer(
        repository=repo,
        batch_size=5,
        flush_interval_seconds=0.02,
    )

    consumer = FraudConsumer(
        mock_mode=True,
        persistence_buffer=buffer,
        enable_persistence=True,
    )

    # Run for 15 synthetic messages
    await consumer.start(max_messages=15)

    assert consumer.processed_count == 15
    assert consumer.persistence_buffer.total_enqueued == 15
    assert consumer.persistence_buffer.total_flushed == 15
    assert await repo.count_transactions() == 15

    # Verify status summary
    summary = await repo.get_status_summary()
    assert summary["total"] == 15
    assert summary["total_volume"] > 0


class _FakeKafkaMessage:
    """Minimal Kafka message stub for testing offset commits."""

    def __init__(self, topic: str, partition: int, offset: int) -> None:
        self._topic = topic
        self._partition = partition
        self._offset = offset

    def topic(self) -> str:
        return self._topic

    def partition(self) -> int:
        return self._partition

    def offset(self) -> int:
        return self._offset


class _FakeKafkaConsumer:
    """Minimal Kafka consumer stub recording commits, pauses, and resumes."""

    def __init__(self, partitions: list[str] | None = None) -> None:
        self._partitions = partitions or ["p0", "p1"]
        self.committed: list[tuple[str, int, int]] = []
        self.paused_calls: list[list[str]] = []
        self.resumed_calls: list[list[str]] = []

    def assignment(self) -> list[str]:
        return list(self._partitions)

    def pause(self, partitions: list[str]) -> None:
        self.paused_calls.append(list(partitions))

    def resume(self, partitions: list[str]) -> None:
        self.resumed_calls.append(list(partitions))

    def commit(self, msg: _FakeKafkaMessage | None = None, asynchronous: bool = True) -> None:
        if msg is not None:
            self.committed.append((msg.topic(), msg.partition(), msg.offset()))

    def close(self) -> None:
        pass


@pytest.mark.asyncio
async def test_persistence_buffer_flush_ack_and_no_ack_on_failure(
    repo: TransactionRepository,
) -> None:
    """on_flush_complete fires only after DB write succeeds, never on failure."""
    acked_batches: list[list[str]] = []
    buffer = PersistenceBuffer(
        repository=repo,
        batch_size=10,
        flush_interval_seconds=10.0,
        on_flush_complete=lambda metas: acked_batches.append(list(metas)),
    )

    await buffer.add(
        {
            "transaction_id": "tx_ack_1",
            "user_id": str(uuid4()),
            "account_id": str(uuid4()),
            "amount": 50.0,
            "status": "APPROVED",
        },
        metadata="meta_1",
    )
    assert acked_batches == []

    await buffer.flush()
    assert acked_batches == [["meta_1"]]

    # Simulate DB write failure: callback must NOT fire
    async def _failing_save(_items: list[dict]) -> int:
        raise RuntimeError("DB connection lost")

    repo.save_transactions_batch = _failing_save  # type: ignore[method-assign]
    await buffer.add(
        {
            "transaction_id": "tx_ack_fail",
            "user_id": str(uuid4()),
            "account_id": str(uuid4()),
            "amount": 75.0,
            "status": "APPROVED",
        },
        metadata="meta_fail",
    )
    with pytest.raises(RuntimeError, match="DB connection lost"):
        await buffer.flush()

    assert acked_batches == [["meta_1"]]


@pytest.mark.asyncio
async def test_persistence_buffer_backpressure_blocks_instead_of_dropping(
    repo: TransactionRepository,
) -> None:
    """block=True drains instead of dropping when queue is full; block=False drops."""
    buffer = PersistenceBuffer(
        repository=repo,
        batch_size=2,
        flush_interval_seconds=10.0,
        max_queue_size=2,
    )

    def _make_tx(idx: int) -> dict:
        return {
            "transaction_id": f"tx_bp_{idx}",
            "user_id": str(uuid4()),
            "account_id": str(uuid4()),
            "amount": 10.0 + idx,
            "status": "APPROVED",
        }

    assert await buffer.add(_make_tx(1), block=False) is True
    assert await buffer.add(_make_tx(2), block=False) is True
    # Non-blocking drops when saturated
    assert await buffer.add(_make_tx(3), block=False) is False
    assert buffer.dropped_count == 1

    # Blocking mode applies backpressure and persists without dropping
    assert await buffer.add(_make_tx(4), block=True) is True
    assert buffer.backpressure_events == 1
    await buffer.flush()
    assert await repo.count_transactions() == 3


@pytest.mark.asyncio
async def test_consumer_commits_offsets_only_after_flush_and_applies_backpressure(
    repo: TransactionRepository,
) -> None:
    """FraudConsumer commits highest offset per partition after DB flush and pauses/resumes."""
    buffer = PersistenceBuffer(
        repository=repo,
        batch_size=10,
        flush_interval_seconds=10.0,
        max_queue_size=4,
        high_watermark_ratio=0.75,  # high_watermark = 3
        low_watermark_ratio=0.25,  # low_watermark = 1
    )
    consumer = FraudConsumer(
        mock_mode=True,
        persistence_buffer=buffer,
        enable_persistence=True,
    )
    fake_kafka = _FakeKafkaConsumer(partitions=["p0", "p1"])
    consumer._consumer = fake_kafka

    # Enqueue 3 messages across 2 partitions without flushing yet
    msgs = [
        _FakeKafkaMessage("transactions", 0, 10),
        _FakeKafkaMessage("transactions", 0, 11),
        _FakeKafkaMessage("transactions", 1, 5),
    ]
    for idx, msg in enumerate(msgs):
        await buffer.add(
            {
                "transaction_id": f"tx_k_{idx}",
                "user_id": str(uuid4()),
                "account_id": str(uuid4()),
                "amount": 40.0,
                "status": "APPROVED",
            },
            metadata=msg,
            block=True,
        )

    # Before flush: NO Kafka offsets committed yet (crash-safe)
    assert fake_kafka.committed == []

    # Queue size (3) >= high_watermark (3) -> consumer pauses partitions
    assert consumer._manage_backpressure() is True
    assert len(fake_kafka.paused_calls) == 1
    assert consumer.backpressure_pause_count == 1

    # Flush persists to DB and commits highest offset per partition (p0->11, p1->5)
    await buffer.flush()
    assert sorted(fake_kafka.committed) == [
        ("transactions", 0, 11),
        ("transactions", 1, 5),
    ]
    assert consumer.committed_offsets_count == 2

    # Queue drained (0 <= low_watermark 1) -> consumer resumes partitions
    assert consumer._manage_backpressure() is False
    assert len(fake_kafka.resumed_calls) == 1
