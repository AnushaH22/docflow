def upload(client, name, data, ctype="application/octet-stream"):
    return client.post("/upload", files={"file": (name, data, ctype)})


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_upload_png_completes_and_downloads(client, samples):
    res = upload(client, "Poster.png", samples["png"](), "image/png")
    assert res.status_code == 200
    job_id = res.json()["id"]

    job = client.get(f"/jobs/{job_id}").json()
    assert job["status"] == "done"
    assert job["pages"] == 1
    assert job["output_name"] == "Poster_ocr.pdf"
    assert "output" not in job  # no local paths leaked

    dl = client.get(f"/jobs/{job_id}/download")
    assert dl.status_code == 200
    assert dl.headers["content-type"] == "application/pdf"
    assert dl.content.startswith(b"%PDF")


def test_unsupported_extension_rejected(client):
    res = upload(client, "notes.txt", b"hello")
    assert res.status_code == 400
    assert "Unsupported" in res.json()["detail"]


def test_bad_zip_job_fails_with_message(client, samples):
    z = samples["zip"]({"data.json": b"{}"})
    job_id = upload(client, "bad.zip", z).json()["id"]
    job = client.get(f"/jobs/{job_id}").json()
    assert job["status"] == "failed"
    assert "no supported files" in job["error"]


def test_mixed_zip_lists_skipped(client, samples):
    z = samples["zip"]({"a.png": samples["png"](), "x.json": b"{}"})
    job_id = upload(client, "mixed.zip", z).json()["id"]
    job = client.get(f"/jobs/{job_id}").json()
    assert job["status"] == "done"
    assert job["skipped"] == ["x.json"]


def test_unknown_job_404(client):
    assert client.get("/jobs/nope").status_code == 404
    assert client.get("/jobs/nope/download").status_code == 404


def test_jobs_list(client, samples):
    upload(client, "a.png", samples["png"]())
    upload(client, "b.png", samples["png"]())
    assert len(client.get("/jobs").json()) == 2

def test_upload_too_large_rejected(client, monkeypatch):
    import app.main as main
    monkeypatch.setattr(main, "MAX_UPLOAD_MB", 1)
    res = upload(client, "big.png", b"0" * (2 * 1024 * 1024))
    assert res.status_code == 413
    assert "too large" in res.json()["detail"]