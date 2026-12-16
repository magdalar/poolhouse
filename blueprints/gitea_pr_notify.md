# Gitea: Pull Request Notifications

`gitea_pr_notify.yaml` is an automation blueprint. Gitea posts pull request events
to a Home Assistant webhook, and the automation sends the ones you pick to a notify
action, with a link to the pull request.

## Setup

1. **Import the blueprint** (Settings → Automations & scenes → Blueprints → Import),
   or copy it to `config/blueprints/automation/poolhouse/`.
2. **Create an automation from it:**
   - **Webhook ID:** a long random string, e.g. from `openssl rand -hex 16`. Anyone
     who knows it can send you notifications.
   - **Notify action:** `notify.mobile_app_<phone>` for the companion app, or
     `notify.<name>` for a Pushover notifier.
   - **Ignore events by:** your own Gitea user, so your own comments and merges
     stay quiet.
3. **Add the webhook in Gitea.** Use the repository's settings (Settings → Webhooks →
   Add webhook → Gitea), or an organization's settings to cover all its
   repositories:
   - **Target URL:** `http://<home-assistant>:8123/api/webhook/<webhook ID>`
   - **HTTP method:** POST. **POST content type:** `application/json`. The
     automation only reads JSON.
   - **Trigger on:** custom events: *Pull Request*, *Pull Request Review Requested*,
     *Pull Request Reviewed* (approved, rejected and comment), and *Pull Request
     Comment*.
   - Leave **Secret** empty. Home Assistant can't check Gitea's signature, so the
     webhook ID is the secret.
4. **Test it:** on the webhook's page in Gitea, *Test Delivery* sends a push event,
   which the automation ignores. Requesting a review on a pull request is a real test.

**Local network only** (on by default) accepts the webhook only from private
addresses. Turn it off if Gitea reaches Home Assistant through a public URL.

## What notifies you

The **Events** input picks from these. The defaults are review requested, changes
requested and comment.

| Event | When | Message detail |
|---|---|---|
| Opened or reopened | `pull_request` `opened` or `reopened` | none |
| Review requested | `pull_request` `review_requested` | who was asked |
| Approved | `reviewed`, `pull_request_review_approved` | review text |
| Changes requested | `reviewed`, `pull_request_review_rejected` | review text |
| Reviewed with comments only | `reviewed`, `pull_request_review_comment` | review text |
| Comment | a new comment on a pull request (not on an issue) | comment text |
| Merged | `closed` with `merged: true` | none |
| Closed without merging | `closed` with `merged: false` | none |

The title is `<event> · <owner/repo>#<number>`. The message is `<user>: <PR title>`,
then the detail cut to 200 characters. Other actions (new commits, labels, edits)
and other events (pushes, issues) never notify.

A pull request opened with you as reviewer sends both *Opened* and *Review
requested*. Pick one of the two if you don't want two notifications. The companion
app replaces earlier notifications for the same pull request, because each one carries
`tag: gitea-<repo>-<number>`.

Gitea's event header isn't passed to automations, so the blueprint tells events apart
by the shape of the payload.

## Notification data

`data` holds `url` and `clickAction` (the pull request, or the comment), `url_title`,
`tag` and `group`. That covers the iOS and Android companion apps and Pushover.
**Extra notification data** is merged on top, and its keys win, e.g.
`{"priority": 1, "sound": "magic"}` for Pushover or `{"channel": "Gitea"}` for
Android.

**Filters:** *Only review requests for* limits review requests to one reviewer.
*Repositories* limits everything to a comma-separated list of `owner/name`. Both
filters and *Ignore events by* ignore case.
