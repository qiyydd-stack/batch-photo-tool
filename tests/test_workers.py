from batch_photo_tool.workers import BatchWorker


def test_batch_worker_is_exposed_from_workers_module():
    assert BatchWorker.__name__ == "BatchWorker"
