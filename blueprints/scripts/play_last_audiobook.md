# Play Last Audiobook

`play_last_audiobook.yaml` is a script blueprint. It asks Audiobookshelf for a
person's in-progress book through a `rest_command`, then plays that book on a
speaker through Music Assistant. If there's no book in progress, it speaks a message
on that speaker instead.

Create one script per person: each script uses that person's `rest_command`.

## Requirements

- **Audiobookshelf**, with an API key (or API token) for each person.
- **Music Assistant**, with the Audiobookshelf provider set up, and the speakers
  added as Music Assistant players.
- **A TTS entity** for the "not found" message, e.g. `tts.home_assistant_cloud`.

## Setup

### 1. A REST command per person

The script calls a `rest_command` that returns the person's in-progress items.
Audiobookshelf answers `/api/me/items-in-progress` for whoever owns the key, so each
person needs a command of their own. In `configuration.yaml`:

```yaml
rest_command:
  alice_latest_audiobook:
    url: "http://audiobookshelf.local:13378/api/me/items-in-progress?limit=1"
    headers:
      authorization: !secret audiobookshelf_alice
  bob_latest_audiobook:
    url: "http://audiobookshelf.local:13378/api/me/items-in-progress?limit=1"
    headers:
      authorization: !secret audiobookshelf_bob
```

In `secrets.yaml`, put each key after `Bearer`:

```yaml
audiobookshelf_alice: "Bearer <Alice's API key>"
audiobookshelf_bob: "Bearer <Bob's API key>"
```

Restart Home Assistant, or reload *REST commands* in Developer Tools → YAML. To check
a command, run it in Developer Tools → Actions. The response should hold
`libraryItems`, and its first entry is the book that will play.

### 2. The Music Assistant media ID prefix

Music Assistant names an Audiobookshelf book
`audiobookshelf--<instance_id>://audiobook/<book id>`. The script appends the book ID
to the prefix you give it, so you need the part before the book ID. To find it, play
any audiobook through Music Assistant and look at the player's `media_content_id` in
Developer Tools → States. The prefix is everything up to and including
`audiobook/`.

### 3. A script per person

Settings → Automations & scenes → Blueprints → *Play Last Audiobook* → Create script,
then set:

| Input | Example |
| :--- | :--- |
| **Default Media Player** | `media_player.living_room` |
| **Audiobookshelf Media ID Prefix** | `audiobookshelf--by4yKncv://audiobook/` |
| **Latest Audiobook REST Command** | `rest_command.alice_latest_audiobook` |
| **TTS Entity** | `tts.home_assistant_cloud` |
| **Not Found Message** | `Couldn't find a book to play` |

## Usage

Run the script to play on its default speaker. To play somewhere else, pass
`target_media_player`:

```yaml
action: script.alice_play_last_audiobook   # your script's entity id
data:
  target_media_player: media_player.bedroom
```

The script runs in `restart` mode, so running it again while it's still running
starts over.
