"""Collection snapshots carry display labels, so the monitor holds no copy of them."""

from backend.core.engines.data_collection.progress import FETCHING, CollectionTracker


def test_snapshot_labels_the_run_and_each_scraper() -> None:
    tracker = CollectionTracker("ml", limit=10)
    tracker.add_scraper("wikipedia", "Wikipedia", "encyclopedia", quota=5)
    tracker.add_scraper("hf", "Hugging Face", "dataset", quota=5).state = FETCHING
    snap = tracker.snapshot()
    assert snap["state_label"] == "Running"
    labels = {s["id"]: (s["kind_label"], s["state_label"]) for s in snap["scrapers"]}
    assert labels == {"wikipedia": ("Encyclopedia", "Queued"), "hf": ("Dataset", "Collecting")}
