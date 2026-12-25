# Triple S Remote and Triple S Viewer

Remote support programs by Triple S Solutions, https://triples.co.za

| Program | For |
|---|---|
| `remote.exe` | Clients who receive support. It cannot control other computers. |
| `viewer.exe` | Triple S staff. |

Both are modified versions of [RustDesk](https://github.com/rustdesk/rustdesk) 1.5.5.
RustDesk is copyright Purslane Tech Pte. Ltd. This project is not made or endorsed by RustDesk.
Changes by Triple S Solutions, December 2026: name, logo, colours, a fixed support
server, and automatic updates from RustDesk switched off.

## Source code

`.github/workflows/build.yml` downloads the official source at a fixed version, and
`brand.py` makes every change. Together they are the complete source of these programs.

To build: **Actions**, **Build Triple S programs**, **Run workflow**.

## Licence

GNU AGPL v3, the same as RustDesk. See `LICENSE`.

The Triple S name and logo belong to Triple S Solutions and are not covered by that licence.
