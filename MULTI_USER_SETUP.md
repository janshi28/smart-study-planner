# Multi-user setup

Tasks and weekly plans are stored in MySQL. Timer settings remain in this
browser's localStorage and are not shared between devices.

## Upgrade an existing installation

1. Back up the MySQL database.
2. Run `database_migrations/001_multi_user_auth.sql` once. It adds the users
   table and nullable ownership columns without removing existing rows.
3. Set a strong, private `SECRET_KEY` in the server environment. Keep
   `ALLOW_REGISTRATION=false` until the first account owns the existing data.
4. From this project folder, run:

   ```powershell
   flask --app app create-first-user
   ```

   Enter the owner's email and a password of at least 12 characters when
   prompted. The command hashes the password and assigns unowned tasks and
   weekly plans to this first account.
5. Verify the task and weekly-plan counts, then run:

   ```powershell
   flask --app app finalize-user-ownership
   ```

6. Set `ALLOW_REGISTRATION=true` when ready to accept more accounts, then
   restart Flask. Serve the site over HTTPS and keep
   `SESSION_COOKIE_SECURE=true` in production. For local HTTP development only,
   `SESSION_COOKIE_SECURE=false` may be needed.

Do not expose the site to other users until the first account is created and
ownership is finalized. Task and weekly-plan APIs require login and CSRF tokens.

## New installation

1. Run `database_setup.sql` to create the tables.
2. Set `SECRET_KEY` and the MySQL connection environment variables.
3. Run `flask --app app create-first-user`.
4. Set `ALLOW_REGISTRATION=true` when ready to accept more accounts.
5. Start Flask and open the site in a browser.

The daily Study Schedule is generated from the signed-in user's unfinished
tasks and is not stored as a separate database record. Deadline reminders are
associated with their owning task.
