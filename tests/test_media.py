from tests.test_api import client  # noqa: F401  (reuse the fixture)


def test_sample_video_is_served(client):
    r = client.get("/media/sample.mp4")
    assert r.status_code == 200
    assert r.headers["content-type"] == "video/mp4"
    assert len(r.content) > 0


def test_missing_file_is_404(client):
    assert client.get("/media/nope.mp4").status_code == 404


def test_path_traversal_is_refused(client):
    r = client.get("/media/..%2f..%2f.env")
    assert r.status_code == 404
    assert client.get("/media/../app/main.py").status_code in (404, 422)
