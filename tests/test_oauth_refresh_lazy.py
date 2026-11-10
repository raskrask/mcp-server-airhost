"""Refresh tokens must be loaded lazily from GCS (not bulk-loaded at startup)."""

from __future__ import annotations

import time

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from airhost_mcp import oauth_server
from airhost_mcp.config import reset_settings_cache


@pytest.fixture()
def client(monkeypatch):
    monkeypatch.setenv("MCP_CLIENT_ID", "cid")
    monkeypatch.setenv("MCP_CLIENT_SECRET", "csecret")
    monkeypatch.setenv("MCP_TOKEN_SECRET", "x" * 40)
    reset_settings_cache()
    oauth_server._refresh_tokens.clear()
    saved, deleted = [], []

    async def fake_load(token):
        if token == "persisted-token":
            return {"client_id": "cid", "exp": int(time.time()) + 3600}
        return None

    async def fake_save(token, entry):
        saved.append(token)

    async def fake_delete(token):
        deleted.append(token)

    monkeypatch.setattr(oauth_server, "_gcs_load_rt", fake_load)
    monkeypatch.setattr(oauth_server, "_gcs_save_rt", fake_save)
    monkeypatch.setattr(oauth_server, "_gcs_delete_rt", fake_delete)
    app = FastAPI()
    app.include_router(oauth_server.build_router())
    c = TestClient(app)
    c.saved, c.deleted = saved, deleted
    yield c
    reset_settings_cache()


def _refresh(c, token):
    return c.post(
        "/oauth/token",
        data={
            "grant_type": "refresh_token",
            "client_id": "cid",
            "client_secret": "csecret",
            "refresh_token": token,
        },
    )


def test_refresh_token_found_only_in_gcs_is_accepted_and_rotated(client):
    r = _refresh(client, "persisted-token")
    assert r.status_code == 200
    body = r.json()
    assert body["refresh_token"] != "persisted-token"
    assert client.deleted == ["persisted-token"]
    assert client.saved == [body["refresh_token"]]


def test_unknown_refresh_token_rejected(client):
    assert _refresh(client, "nope").status_code == 400
