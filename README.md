# notes-mcp

An [MCP](https://modelcontextprotocol.io) server that lets Claude search a folder of Markdown notes, such as an Obsidian vault. It runs on your computer, only reads, and needs no API key or database.

Ask "how do I reset my router?" and Claude finds the section of the note where you wrote it down.

## Set it up

You need [uv](https://docs.astral.sh/uv/). For Claude Code:

```bash
git clone https://github.com/arifjamaluddin/notes-mcp
claude mcp add notes -- uv run --directory "$PWD/notes-mcp" notes-mcp ~/path/to/notes
```

For the Claude desktop app, add this to `claude_desktop_config.json`, with full paths:

```json
{
  "mcpServers": {
    "notes": {
      "command": "uv",
      "args": ["run", "--directory", "/full/path/to/notes-mcp", "notes-mcp", "/full/path/to/notes"]
    }
  }
}
```

## The tools

| Tool | What it does |
| --- | --- |
| `search_notes` | finds the best matching sections |
| `read_note` | reads one whole note |
| `list_notes` | lists every note |

## How search works

Notes are split at their headings, so a result is the right part of a long note. Sections are ranked with BM25, which favors sections that contain the rarer words of your question. It is written from scratch, in about 50 lines of [`search.py`](src/notes_mcp/search.py), with two additions: word endings are cut so "batteries" finds "battery", and a word that no note contains is matched to similar ones, so "postgers" finds "postgres".

I measured what each addition is worth on 28 questions over 16 small sample notes:

| Search | Right section first | In the top 3 |
| --- | --- | --- |
| Everything on | 23 of 28 | 27 of 28 |
| No stemming | 21 of 28 | 26 of 28 |
| No typo fixing | 21 of 28 | 26 of 28 |
| Plain BM25 (both off) | 17 of 28 | 24 of 28 |

Run it yourself with `uv run python eval/run.py`. The notes and questions were written for this test, so read the table as a comparison between versions, not as a promise about your notes. It also decided what to leave out: counting headings three times as much didn't help, so that code is gone.

## Decisions worth explaining

**No embeddings.** Keyword search can't tell that "stay focused" is about a note on deep work, and that is the one question it misses. But the one searching is a language model, so the tool's description tells it to try other words when nothing useful comes back. That avoids a model download, an API key, and sending your notes somewhere to be indexed.

**The model can't reach other files.** `read_note` looks the path up in the index and never opens a file by a name it was given, so `../../.ssh/id_rsa` finds nothing. Links that point outside the folder are skipped.

**Edits show up right away.** Each call checks which files changed and re-reads only those.

**Cut text says it was cut.** Otherwise the model would take half a note for the whole one.

## Limits

- Word endings and common words are handled for English only.
- The sections Claude finds become part of your conversation, so they are sent to the model like anything else you type.
- The index is in memory and rebuilt when something changes. That is fine for a personal folder, but not meant for a company wiki.

## Tests

`uv run pytest` covers splitting, ranking and file safety, and starts the real server to talk to it over stdin and stdout.

## License

MIT
