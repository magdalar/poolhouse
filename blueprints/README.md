# Blueprints

Home Assistant blueprints for the PoolHouse. To install one, use Settings →
Automations & scenes → Blueprints → Import blueprint, or copy the YAML file to
`config/blueprints/<automation|script>/<folder>/`. Then create an automation or a
script from it.

| Blueprint | Type | What it does | Docs |
| :--- | :--- | :--- | :--- |
| [Calendar Toggle: Dispatcher](calendar_toggle_dispatcher.yaml) | automation | Hands calendar event starts and ends to the Handler, and recovers active events after a restart. | [calendar_toggle.md](calendar_toggle.md) |
| [Calendar Toggle: Event Handler](calendar_toggle_handler.yaml) | script | Turns the entity in an event's Location on or off, optionally waiting on a sensor named in the Description. | [calendar_toggle.md](calendar_toggle.md) |
| [Gitea: Pull Request Notifications](gitea_pr_notify.yaml) | automation | Sends a notification, with a link, when a Gitea pull request is opened, needs your review, is reviewed or commented on, or is merged or closed. | [gitea_pr_notify.md](gitea_pr_notify.md) |
| [Play Last Audiobook](scripts/play_last_audiobook.yaml) | script | Plays the most recently played Audiobookshelf book on a Music Assistant speaker, with a spoken fallback if none is found. | its blueprint description |

The two Calendar Toggle blueprints work as a pair: create the Handler script
first, then the Dispatcher automation that points at it.
