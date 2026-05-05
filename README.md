# 🔒 envguard

**Audit, encrypt and manage your .env files — never leak a secret again.**

`envguard` is a CLI tool that helps you keep your `.env` files clean, secure, and consistent across environments.

## Features

- 🔍 **`envguard check`** — Audit `.env` for missing variables, duplicates, and weak secrets
- 📊 **`envguard compare`** — Diff two `.env` files (e.g. local vs production)
- 🔑 **`envguard generate`** — Generate strong secrets (API keys, JWT secrets, DB passwords)
- 🔐 **`envguard encrypt`** — Encrypt `.env` with AES-256-GCM (password-based)
- 🔓 **`envguard decrypt`** — Decrypt encrypted `.env` files
- 📄 **`envguard template`** — Generate a `.env.example` with hidden values
- ✅ **`envguard validate`** — Validate `.env` against a JSON schema
- 🎨 Colored terminal output with [Rich](https://github.com/Textualize/rich)

## Installation

```bash
pip install envguard
```

Or from source:

```bash
git clone https://github.com/zehedisodef1-oss/envguard.git
cd envguard
pip install .
```

## Usage

### Check for issues

```bash
# Check .env in current directory
envguard check

# Check a specific file with required keys
envguard check .env.production --require DATABASE_URL --require SECRET_KEY
```

### Compare two environments

```bash
envguard compare .env.local .env.production
```

### Generate secrets

```bash
# Generate a generic secret
envguard generate

# Generate an API key
envguard generate --type api-key

# Generate 3 JWT secrets
envguard generate --type jwt-secret --count 3

# Generate a database password
envguard generate --type db-password
```

### Encrypt & Decrypt

```bash
# Encrypt (prompts for password)
envguard encrypt .env

# Decrypt (prompts for password)
envguard decrypt .env.enc

# Specify output path
envguard encrypt .env -o secrets.enc
envguard decrypt secrets.enc -o .env
```

### Generate template

```bash
# Output to stdout
envguard template .env

# Save to .env.example
envguard template .env > .env.example
```

### Validate against schema

Create a `schema.json`:

```json
{
  "DATABASE_URL": {
    "required": true,
    "type": "url"
  },
  "PORT": {
    "required": true,
    "type": "integer",
    "min": 1,
    "max": 65535
  },
  "DEBUG": {
    "required": false,
    "type": "boolean"
  },
  "API_KEY": {
    "required": true,
    "type": "string",
    "min_length": 20
  },
  "NODE_ENV": {
    "required": true,
    "enum": ["development", "staging", "production"]
  }
}
```

```bash
envguard validate .env schema.json
```

**Schema rules supported:**

| Rule | Description |
|------|-------------|
| `required` | Key must be present |
| `type` | `string`, `integer`, `boolean`, `url`, `email` |
| `min` / `max` | Numeric range (for integers) |
| `min_length` / `max_length` | String length constraints |
| `pattern` | Regex pattern the value must match |
| `enum` | List of allowed values |

## Example Output

```
$ envguard check .env

🔍 Checking .env
────────────────────────────────

⚠ Weak Secrets:
  Line 3: SECRET_KEY — Secret looks like a placeholder/default value
  Line 5: DB_PASSWORD — Password too short (< 9 chars)

⚠ Duplicate Keys:
  API_KEY found on lines [8, 12]

Found 3 issue(s) in 9 variables.
```

## Requirements

- Python 3.8+
- [Rich](https://pypi.org/project/rich/) >= 13.0
- [cryptography](https://pypi.org/project/cryptography/) >= 41.0

## License

MIT © zehedisodef1-oss
