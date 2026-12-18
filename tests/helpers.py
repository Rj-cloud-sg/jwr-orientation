def unlock_orientation(client, headers):
    """Finish the lesson and video in the sample module, which unlocks its quiz."""
    for item in ("welcome", "intro-video"):
        r = client.post(f"/me/modules/orientation-1/items/{item}/complete", headers=headers)
        assert r.status_code == 200
