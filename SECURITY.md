# Security

## Reporting a problem

Please report a security problem privately through **Security, Report a vulnerability** on this
repository (GitHub private vulnerability reporting), not in a public issue. You should hear back
within a week.

## What Jobs4Conservation does to stay safe

- **Secrets stay in GitHub secrets.** The inbox address and app password are read from
  `J4C_EMAIL_USER` and `J4C_EMAIL_APP_PASSWORD` and never written to the feed or the logs.
  Use an app password, never your main password, and revoke it if you stop using Jobs4Conservation.
- **Read-only mail access.** The inbox is opened read-only and searched sender by sender; no other mail
  is fetched.
- **Posts are untrusted data.** The dashboard renders every post with `textContent`, opens only
  `http` and `https` links, and the `/rank` command tells Claude never to follow instructions found in
  a post.
- **Contact details are removed** from newsletter text before anything is saved.
- **Pinned actions and least privilege.** Workflows pin each action to a commit, ask only for the
  permissions they need, and Dependabot keeps the pins and the Python packages current.
