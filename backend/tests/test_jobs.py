import queue

from convertor.jobs import JobQueue, free_path


def finish(events):
    while True:
        event = events.get(timeout=60)
        if event["status"] != "running":
            return event


def test_result_never_overwrites(docx_file):
    existing = docx_file.with_suffix(".pdf")
    existing.write_text("al meu")
    events = queue.Queue()
    jobs = JobQueue(events.put, ["dxpdf"])
    jobs.add("1", str(docx_file), "pdf", None)
    event = finish(events)
    assert event["status"] == "done" and event["outputName"] == "raport țintă (1).pdf"
    assert existing.read_text() == "al meu"
    assert not list(docx_file.parent.glob(".convertall-*"))
    jobs.shutdown()


def test_missing_file_and_bad_target(tmp_path, docx_file):
    events = queue.Queue()
    jobs = JobQueue(events.put, ["dxpdf"])
    jobs.add("1", str(tmp_path / "nu.docx"), "pdf", None)
    assert finish(events)["status"] == "error"
    jobs.add("2", str(docx_file), "mp4", None)
    assert finish(events)["error"]["code"] == "unsupported"


def test_cancel_before_start(docx_file):
    events = queue.Queue()
    jobs = JobQueue(events.put, ["dxpdf"])
    jobs.add("1", str(docx_file), "pdf", None)
    jobs.add("2", str(docx_file), "pdf", None)
    jobs.cancel("2")
    assert finish(events)["status"] == "done"
    assert finish(events)["status"] == "cancelled"


def test_free_path(tmp_path):
    assert free_path(tmp_path, "a", "pdf").name == "a.pdf"
    (tmp_path / "a.pdf").touch()
    (tmp_path / "a (1).pdf").touch()
    assert free_path(tmp_path, "a", "pdf").name == "a (2).pdf"
