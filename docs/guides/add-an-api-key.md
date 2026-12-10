# Add an API key

**You need this when** you want to run an agent or a Run with a real LLM. The project's own tests and its CI need no key.

**You end with** a `.env` file at the top of the repository that holds your key and that git never sees.

## Which keys there are

| Name in `.env` | Where to get it | What it is for |
|---|---|---|
| `ANTHROPIC_API_KEY` | https://console.anthropic.com | The agent's LLM and the Simulated caller |
| `OPENAI_API_KEY` | https://platform.openai.com | Embeddings for Knowledge search, and the Judge |

Add only the keys you need. An agent with no Skills needs `ANTHROPIC_API_KEY` alone.

## Before you start

- Never paste a key into a chat with an AI coding agent, into an issue, a pull request or a commit. A key that was pasted there must be revoked.
- Use a key made only for this project, with a low spending limit. Then a leaked key costs little and is easy to replace.

## Steps

### 1. Create the key

1. Sign in at the provider's console (see the table above).
2. Go to **API keys** and choose **Create key**. Give it a name you will recognise, such as `agentproof-lab`.
3. Copy the key. The console shows it only once.
4. If the console offers a spending limit, set a low one.

### 2. Create `.env`

Open a terminal of your own, not a prompt of an AI coding agent, and go to the top of the repository. Then run:

```sh
[ -f .env ] || cp .env.example .env 2>/dev/null || touch .env
chmod 600 .env
```

The first line keeps a `.env` you already have. Otherwise it copies `.env.example`, or starts an empty file when there is none. The second line lets only your own user read the file.

### 3. Put the key in the file

Open `.env` in a text editor. On macOS, `open -e .env` opens it in TextEdit. Write one line per key:

```
ANTHROPIC_API_KEY=<your key>
```

Write no quotes and no spaces around the `=`. Save and close the file.

Use an editor and not `echo`, so that the key does not stay in your shell history.

### 4. Check it, without showing the key

```sh
grep -c '^ANTHROPIC_API_KEY=.' .env
git status --short .env
```

The first command prints `1`. The second prints nothing, because `.env` is git-ignored.

## How the key is used

You do not need to load the key into your shell. `docker compose up` reads `.env` by itself and hands the key to the Agent runtime. To try it, follow [Make the first real Run](first-real-run.md).

## If something goes wrong

| What you see | What to do |
|---|---|
| `git status` lists `.env` | Do not commit. Check that `.gitignore` still has the line `.env`. |
| The first check prints `0` | The name is misspelled, the line starts with a space, or nothing follows the `=`. |
| The provider answers "invalid API key" | Copy the key again. A space or a line break at the end is the usual cause. |
| The key was pasted or committed somewhere | Revoke it in the provider's console, create a new one, and put the new one in `.env`. |

## To replace or remove a key

Change or delete its line in `.env`, and start the services again. Revoke the old key in the provider's console.
