async def test_every_response_carries_the_security_headers(client):
    response = await client.get("/login.html")
    assert response.status_code == 200
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["referrer-policy"] == "strict-origin-when-cross-origin"
    assert "camera=()" in response.headers["permissions-policy"]
    assert "strict-transport-security" not in response.headers


async def test_hsts_when_the_proxy_says_https(client):
    response = await client.get("/login.html", headers={"x-forwarded-proto": "https"})
    assert "max-age=31536000" in response.headers["strict-transport-security"]


async def test_api_errors_carry_the_headers_too(client):
    response = await client.get("/orgs")
    assert response.status_code == 401
    assert response.headers["x-frame-options"] == "DENY"
