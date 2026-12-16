# Blueprints

Home Assistant blueprints for the PoolHouse.

- [Calendar Toggle](#calendar-toggle)
- [Gitea: Pull Request Notifications](#gitea-pull-request-notifications)
- [Play Last Audiobook](#play-last-audiobook)

To install a blueprint, use Settings → Automations & scenes → Blueprints → Import
blueprint, or copy its YAML file to `config/blueprints/<automation|script>/<folder>/`.
Then create an automation or a script from it.

## Calendar Toggle

Uses a Home Assistant calendar as a scheduler: each event turns the entity named in
its Location on or off, optionally waiting on a sensor named in its Description. It
recovers active events after a restart. It's a pair of blueprints: the
[Dispatcher](calendar_toggle_dispatcher.yaml) automation and the
[Event Handler](calendar_toggle_handler.yaml) script.

Setup, event syntax and examples: [calendar_toggle.md](calendar_toggle.md).

## Gitea: Pull Request Notifications

An [automation](gitea_pr_notify.yaml) that takes Gitea's pull request webhooks and
sends the events you pick (review requested, changes requested, comments, merges
and others) to a notify action, with a link to the pull request.

Setup and the list of events: [gitea_pr_notify.md](gitea_pr_notify.md).

## Play Last Audiobook

A [script](scripts/play_last_audiobook.yaml) that resumes a person's most recent
Audiobookshelf book on a Music Assistant speaker, and says so out loud when there's
nothing to play.

Setup, including the REST command: [scripts/play_last_audiobook.md](scripts/play_last_audiobook.md).
