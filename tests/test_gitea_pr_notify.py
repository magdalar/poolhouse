"""Behaviour of the Gitea: Pull Request Notifications automation blueprint.

Payloads are shaped like Gitea's (modules/structs/hook.go) and are POSTed to
the real webhook endpoint; notify.phone is a mock that records the calls.
"""

from __future__ import annotations

import shutil
from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import Any

import pytest

from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.setup import async_setup_component

from pytest_homeassistant_custom_component.common import async_mock_service

from .conftest import BLUEPRINTS, _mkdir, settle

WEBHOOK = "gitea-test-hook"
REPO = "rovnl/ha-poolhouse"
PR_URL = f"https://gitea.example/{REPO}/pulls/7"


def pr_payload(action: str, sender: str = "claude-code", **extra: Any) -> dict:
    payload = {
        "action": action,
        "number": 7,
        "pull_request": {
            "number": 7,
            "title": "Add PR notifications",
            "html_url": PR_URL,
            "merged": False,
        },
        "repository": {"full_name": REPO},
        "sender": {"login": sender},
    }
    payload.update(extra)
    return payload


def review_payload(review_type: str, content: str = "Looks good") -> dict:
    return pr_payload(
        "reviewed",
        sender="magdalar",
        requested_reviewer={"login": "magdalar"},
        review={"type": review_type, "content": content},
    )


def comment_payload(body: str, is_pull: bool = True, sender: str = "magdalar") -> dict:
    return {
        "action": "created",
        "issue": {"number": 7, "title": "Add PR notifications", "html_url": PR_URL},
        "comment": {"body": body, "html_url": f"{PR_URL}#issuecomment-1"},
        "repository": {"full_name": REPO},
        "sender": {"login": sender},
        "is_pull": is_pull,
    }


Setup = Callable[..., Awaitable[list[ServiceCall]]]
Post = Callable[[dict], Awaitable[None]]


@pytest.fixture
async def setup(hass: HomeAssistant, tmp_path: Path) -> Setup:
    """Create the automation from the blueprint with the given inputs."""

    async def _setup(**inputs: Any) -> list[ServiceCall]:
        hass.config.config_dir = str(tmp_path)
        shutil.copy(
            BLUEPRINTS / "gitea_pr_notify.yaml",
            _mkdir(tmp_path / "blueprints/automation/poolhouse"),
        )
        calls = async_mock_service(hass, "notify", "phone")
        assert await async_setup_component(hass, "webhook", {})
        assert await async_setup_component(
            hass,
            "automation",
            {
                "automation": {
                    "use_blueprint": {
                        "path": "poolhouse/gitea_pr_notify.yaml",
                        "input": {
                            "webhook_id": WEBHOOK,
                            "notify_action": "notify.phone",
                            **inputs,
                        },
                    }
                }
            },
        )
        await hass.async_block_till_done()
        return calls

    return _setup


@pytest.fixture
async def post(hass: HomeAssistant, hass_client_no_auth) -> Post:
    async def _post(payload: dict) -> None:
        client = await hass_client_no_auth()
        resp = await client.post(f"/api/webhook/{WEBHOOK}", json=payload)
        assert resp.status == 200
        await settle(hass)

    return _post


async def test_review_request_notifies_with_link(setup: Setup, post: Post) -> None:
    calls = await setup()
    await post(pr_payload("review_requested", requested_reviewer={"login": "magdalar"}))

    assert len(calls) == 1
    data = calls[0].data
    assert data["title"] == f"Review requested · {REPO}#7"
    assert data["message"] == "claude-code: Add PR notifications\nAsked magdalar to review."
    assert data["data"]["url"] == PR_URL
    assert data["data"]["clickAction"] == PR_URL
    assert data["data"]["tag"] == f"gitea-{REPO}-7"


async def test_opened_is_off_by_default(setup: Setup, post: Post) -> None:
    calls = await setup()
    await post(pr_payload("opened"))
    assert calls == []


@pytest.mark.parametrize(("action", "heading"), [("opened", "Opened"), ("reopened", "Reopened")])
async def test_opened_and_reopened_when_selected(
    setup: Setup, post: Post, action: str, heading: str
) -> None:
    calls = await setup(events=["opened"])
    await post(pr_payload(action))
    assert [c.data["title"] for c in calls] == [f"{heading} · {REPO}#7"]
    assert calls[0].data["message"] == "claude-code: Add PR notifications"


@pytest.mark.parametrize(
    ("review_type", "kind", "heading"),
    [
        ("pull_request_review_approved", "approved", "Approved"),
        ("pull_request_review_rejected", "changes_requested", "Changes requested"),
        ("pull_request_review_comment", "review_comment", "Reviewed"),
    ],
)
async def test_reviews(
    setup: Setup, post: Post, review_type: str, kind: str, heading: str
) -> None:
    calls = await setup(events=[kind])
    await post(review_payload(review_type, content="Please rename this"))
    assert len(calls) == 1
    assert calls[0].data["title"] == f"{heading} · {REPO}#7"
    assert calls[0].data["message"] == "magdalar: Add PR notifications\nPlease rename this"


async def test_review_kinds_are_told_apart(setup: Setup, post: Post) -> None:
    calls = await setup(events=["changes_requested"])
    await post(review_payload("pull_request_review_approved"))
    await post(review_payload("pull_request_review_comment"))
    assert calls == []


async def test_pr_comment_links_to_comment_and_truncates(setup: Setup, post: Post) -> None:
    calls = await setup()
    await post(comment_payload("word " * 100))
    assert len(calls) == 1
    data = calls[0].data
    assert data["title"] == f"Comment · {REPO}#7"
    assert data["data"]["url"] == f"{PR_URL}#issuecomment-1"
    first, detail = data["message"].split("\n", 1)
    assert first == "magdalar: Add PR notifications"
    assert len(detail) <= 205 and detail.endswith("...")


async def test_issue_comment_is_ignored(setup: Setup, post: Post) -> None:
    calls = await setup()
    await post(comment_payload("On an issue", is_pull=False))
    assert calls == []


async def test_merged_and_closed(setup: Setup, post: Post) -> None:
    calls = await setup(events=["merged", "closed"])
    merged = pr_payload("closed", sender="magdalar")
    merged["pull_request"]["merged"] = True
    await post(merged)
    await post(pr_payload("closed", sender="magdalar"))
    assert [c.data["title"] for c in calls] == [f"Merged · {REPO}#7", f"Closed · {REPO}#7"]


async def test_merged_only(setup: Setup, post: Post) -> None:
    calls = await setup(events=["merged"])
    await post(pr_payload("closed"))
    assert calls == []


async def test_other_actions_are_ignored(setup: Setup, post: Post) -> None:
    calls = await setup(
        events=["opened", "review_requested", "approved", "changes_requested",
                "review_comment", "comment", "merged", "closed"]
    )
    await post(pr_payload("synchronized"))
    await post(pr_payload("label_updated"))
    await post({"ref": "refs/heads/main", "repository": {"full_name": REPO}})
    assert calls == []


async def test_ignored_senders(setup: Setup, post: Post) -> None:
    calls = await setup(ignore_senders=" Magdalar , someone-else,")
    await post(comment_payload("My own comment", sender="magdalar"))
    await post(comment_payload("From claude", sender="claude-code"))
    assert [c.data["message"].split(":")[0] for c in calls] == ["claude-code"]


async def test_repository_filter(setup: Setup, post: Post) -> None:
    calls = await setup(repositories="magdalar/claude-rc, rovnl/HA-poolhouse")
    await post(comment_payload("Listed"))
    other = comment_payload("Not listed")
    other["repository"]["full_name"] = "rovnl/other"
    await post(other)
    assert len(calls) == 1
    assert calls[0].data["message"].endswith("Listed")


async def test_reviewer_filter(setup: Setup, post: Post) -> None:
    calls = await setup(reviewer="Magdalar")
    await post(pr_payload("review_requested", requested_reviewer={"login": "someone"}))
    await post(pr_payload("review_requested", requested_reviewer={"login": "magdalar"}))
    assert len(calls) == 1
    assert calls[0].data["message"].endswith("Asked magdalar to review.")


async def test_reviewer_filter_leaves_other_events(setup: Setup, post: Post) -> None:
    calls = await setup(reviewer="magdalar", events=["comment"])
    await post(comment_payload("Still notifies", sender="someone"))
    assert len(calls) == 1


async def test_extra_data_is_merged(setup: Setup, post: Post) -> None:
    calls = await setup(extra_data={"priority": 1, "url_title": "Review it"})
    await post(pr_payload("review_requested", requested_reviewer={"login": "magdalar"}))
    data = calls[0].data["data"]
    assert data["priority"] == 1
    assert data["url_title"] == "Review it"
    assert data["url"] == PR_URL
