# Reading Pulse

A compact reading dashboard with a Python JSON API, SQLite persistence, and a responsive browser interface. Track books, update reading progress, and see totals at a glance.

## Run locally

Requires Python 3.10 or newer. No third-party packages are required.

```sh
python3 app.py
```

Open http://127.0.0.1:8000. The app creates `reading.sqlite3` beside the source on first use.

## API

| Method | Path | Body | Result |
| --- | --- | --- | --- |
| GET | /api/books | — | List of books |
| POST | /api/books | `{"title":"Atlas","author":"A. Reader","pages":120}` | Created book |
| PATCH | /api/books/{id} | `{"progress":80}` | Updated book |

The list endpoint accepts optional `q` and `status` query parameters.
Search matches titles and authors without regard to case. Status can be
`all`, `unread`, `reading`, or `finished`. For example,
`/api/books?q=atlas&status=reading` returns matching books in progress.
The dashboard includes the same filters. Statistics always cover the full shelf.

Invalid input returns HTTP 400. Unknown book IDs return HTTP 404.

## Tests

```sh
python3 -m unittest discover -s tests -v
```

## Design

The HTTP layer handles requests and JSON responses. Separate data functions validate inputs and manage SQLite transactions. Each operation opens its own connection, allowing the threaded local server to handle independent requests.

This is a local demonstration. The built-in server is intended for development. A hosted deployment would need a production server, user authentication, and a deployment-specific persistence strategy.
