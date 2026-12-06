"""A scheduled run writes its shard back only on a status change or once an hour."""

import asyncio
import json
import types
from datetime import datetime, timedelta, timezone

from test_cron_dispatch import _load_worker


class _KV:
    def __init__(self, values=None):
        self.values = dict(values or {})
        self.puts = []

    async def get(self, key):
        return self.values.get(key)

    async def put(self, key, value):
        self.puts.append(key)
        self.values[key] = value


def _run(stored, status, now):
    worker = _load_worker()
    shard = worker.Default.monitor_shard("site")
    kv = _KV({worker.Default.histories_key(shard): json.dumps(stored)} if stored else {})
    entry = worker.Default(env=types.SimpleNamespace(**{worker.HISTORY_BINDING: kv}))

    async def load_monitors(env=None):
        return [{"id": "site", "name": "Site", "url": "https://site.example/"}]

    async def check_monitor(monitor):
        return {"datetime": now.isoformat(), "duration_ms": 10, "status": status,
                "keyword_status": "found"}

    async def notify_changes(monitors, results, env=None):
        return False

    entry.load_monitors = load_monitors
    entry.check_monitor = check_monitor
    entry.notify_changes = notify_changes
    asyncio.run(entry.run_monitors(shard))
    return kv


def _stored(status, age):
    when = datetime.now(timezone.utc) - age
    return {"site": [{"datetime": when.isoformat(), "duration_ms": 9, "status": status,
                      "keyword_status": "found"}]}


def test_a_steady_check_inside_the_hour_is_not_written():
    now = datetime.now(timezone.utc)
    assert _run(_stored("success", timedelta(minutes=20)), "success", now).puts == []


def test_a_status_change_is_written_at_once():
    now = datetime.now(timezone.utc)
    kv = _run(_stored("success", timedelta(minutes=20)), "failure", now)
    assert len(kv.puts) == 1
    history = next(iter(json.loads(v) for v in kv.values.values()))["site"]
    assert [item["status"] for item in history] == ["success", "failure"]


def test_a_steady_check_an_hour_on_is_written():
    now = datetime.now(timezone.utc)
    assert len(_run(_stored("success", timedelta(minutes=61)), "success", now).puts) == 1


def test_the_first_check_of_a_monitor_is_written():
    now = datetime.now(timezone.utc)
    assert len(_run({}, "success", now).puts) == 1


def test_should_save_reads_naive_and_missing_times():
    worker = _load_worker()
    now = datetime(2026, 12, 6, 12, 0, tzinfo=timezone.utc)
    newest = worker.Default.newest_entry_time({
        "a": [{"datetime": "2026-12-06T11:30:00"}], "b": [{"datetime": "bad"}], "c": []})
    assert newest == datetime(2026, 12, 6, 11, 30, tzinfo=timezone.utc)
    steady = [{"status": "success", "previous_status": "success"}]
    assert worker.Default.should_save(steady, newest, now) is False
    assert worker.Default.should_save(steady, None, now) is True
