"""Jadwal scheduler tanpa menjalankan job."""

from datetime import datetime

from pipeline import scheduler


def test_jobs_and_next_fire_times():
    sched = scheduler.build_scheduler()
    jobs = {j.id: j for j in sched.get_jobs()}
    assert set(jobs) == {"hourly", "daily", "alerts"}
    now = datetime(2026, 11, 26, 14, 40, tzinfo=scheduler.TZ)
    assert jobs["hourly"].trigger.get_next_fire_time(None, now) == datetime(2026, 11, 26, 15, 5, tzinfo=scheduler.TZ)
    assert jobs["daily"].trigger.get_next_fire_time(None, now) == datetime(2026, 11, 27, 5, 30, tzinfo=scheduler.TZ)
    assert jobs["alerts"].trigger.get_next_fire_time(None, now) == datetime(2026, 11, 26, 14, 45, tzinfo=scheduler.TZ)


def test_hourly_reads_only_recent_snapshots(monkeypatch):
    calls = []
    monkeypatch.setattr(scheduler.run, "main", lambda argv: calls.append(argv) or 0)
    scheduler.hourly()
    assert calls == [["snapshot", "raw", "forecasts", "views", "--since-days", "2"]]
    assert scheduler.DAILY[-2:] == ["predict", "predict_flood"]  # prediksi dihitung setelah data harian segar


class FakeSched:
    """Cukup untuk daily_with_retry: mencatat job yang dijadwalkan."""

    def __init__(self, pending=None):
        self.added, self.removed, self.pending = [], [], pending

    def add_job(self, func, trigger, args, id, **kw):
        self.added.append({"run_date": trigger.run_date, "args": args, "id": id})

    def get_job(self, id):
        return self.pending if id == "daily-retry" else None

    def remove_job(self, id):
        self.removed.append(id)


def _fake_run(monkeypatch, *results):
    calls, results = [], list(results)
    monkeypatch.setattr(scheduler.run, "run_jobs", lambda jobs: calls.append(jobs) or results.pop(0))
    return calls


def test_retry_jobs_adds_derived_only_when_data_failed():
    assert scheduler.retry_jobs(["predict"]) == ["predict"]
    assert scheduler.retry_jobs(["views", "predict"]) == ["views", "predict"]
    assert scheduler.retry_jobs(["predict_flood"]) == ["predict_flood"]
    assert scheduler.retry_jobs(["archive"]) == ["archive", "views", "predict", "predict_flood"]
    assert scheduler.retry_jobs(["floods", "predict"]) == ["floods", "views", "predict", "predict_flood"]


def test_daily_success_schedules_no_retry(monkeypatch):
    calls = _fake_run(monkeypatch, [])
    sched = FakeSched()
    assert scheduler.daily_with_retry(sched) == []
    assert calls == [scheduler.DAILY] and sched.added == []


def test_daily_failure_retries_only_needed_jobs(monkeypatch):
    _fake_run(monkeypatch, ["archive"])
    sched = FakeSched()
    before = datetime.now(scheduler.TZ)
    scheduler.daily_with_retry(sched)
    [job] = sched.added
    assert job["id"] == "daily-retry"
    assert job["args"][1:] == [1, ["archive", "views", "predict", "predict_flood"]]
    delay = (job["run_date"] - before).total_seconds()
    assert 59 <= delay <= 61  # percobaan pertama setelah 1 menit


def test_retry_delays_grow_then_stop(monkeypatch):
    for attempt, minutes in enumerate(scheduler.RETRY_DELAYS_MIN):
        _fake_run(monkeypatch, ["predict"])
        sched = FakeSched()
        before = datetime.now(scheduler.TZ)
        scheduler.daily_with_retry(sched, attempt, ["predict"])
        assert sched.added[0]["args"][1:] == [attempt + 1, ["predict"]]
        assert abs((sched.added[0]["run_date"] - before).total_seconds() - minutes * 60) <= 1
    _fake_run(monkeypatch, ["predict"])
    sched = FakeSched()
    scheduler.daily_with_retry(sched, len(scheduler.RETRY_DELAYS_MIN), ["predict"])
    assert sched.added == []  # habis: menunggu jadwal 05.30


def test_full_run_replaces_pending_retry(monkeypatch):
    _fake_run(monkeypatch, [], [])
    sched = FakeSched(pending=object())
    scheduler.daily_with_retry(sched)
    assert sched.removed == ["daily-retry"]
    sched = FakeSched(pending=object())
    scheduler.daily_with_retry(sched, 1, ["predict"])  # percobaan ulang tidak menghapus dirinya sendiri
    assert sched.removed == []
