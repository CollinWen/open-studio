# The harness image: what every assistant sandbox has before any run starts.
# Pi, git, gh, Chromium with Playwright, a few tools, and the studio's own
# commands (bin/: studio-log, studio-upload, studio-shot, studio-github-token, git's
# credential helper and a gh wrapper); nothing about a particular run, and no
# keys. At start, start-run.sh fetches the run's setup from the studio with
# the run token (skills, studio connection, prompt) and runs it. Which of
# these a run may use is its add-ons' (backend/app/features/addons/sandbox_addons.py).
#
# The model key (e.g. OPENROUTER_API_KEY) and Pi's model choice belong to
# whoever runs this container, never to the studio: pass them at run time
# (docker run -e, or Fly secrets on the app that runs it). See README.md.
FROM node:24-bookworm-slim

RUN apt-get update \
  && apt-get install -y --no-install-recommends bash ca-certificates curl gh git ripgrep python3 \
  && rm -rf /var/lib/apt/lists/*
# Pinned: the sandbox setup relies on Pi's MCP support and Agent Skills (1.6 or later).
RUN npm install -g --ignore-scripts @earendil-works/pi-coding-agent@1.6.1

# The browser add-on: Chromium and what it needs, where every user can run it, and Playwright
# where any script can require it (studio-shot, or an assistant's own with the code add-on).
ENV PLAYWRIGHT_BROWSERS_PATH=/ms-playwright NODE_PATH=/usr/local/lib/node_modules
RUN npm install -g playwright@1.66.1 \
  && npx playwright install --with-deps chromium \
  && rm -rf /var/lib/apt/lists/*

# The studio's own commands, and git asking the studio for a run's GitHub token (github add-on).
# /usr/local/bin comes first on the PATH, so its gh (the wrapper) runs before /usr/bin/gh.
COPY bin/ /usr/local/bin/
RUN chmod 755 /usr/local/bin/studio-log /usr/local/bin/studio-upload /usr/local/bin/studio-shot /usr/local/bin/studio-github-token \
      /usr/local/bin/git-credential-open-studio /usr/local/bin/gh \
  && git config --system credential.https://github.com.helper /usr/local/bin/git-credential-open-studio \
  && git config --system credential.https://github.com.useHttpPath true

COPY start-run.sh /usr/local/bin/start-run
# Sandboxes are Unix: refuse to build from a start script or command with Windows line endings, which would
# make every machine fail with "start-run: No such file or directory" ("#!/bin/sh\r" isn't a shell).
RUN if grep -l "$(printf '\r')" /usr/local/bin/start-run /usr/local/bin/studio-* /usr/local/bin/git-credential-open-studio /usr/local/bin/gh; then \
      echo "sandbox/start-run.sh or a file in sandbox/bin has Windows line endings. Rewrite it from git (Remove-Item it; git checkout -- sandbox/) and build again." >&2; \
      exit 1; \
    fi \
  && chmod 755 /usr/local/bin/start-run && mkdir /work && chown node:node /work

# The assistant runs as the image's unprivileged user, so nothing it does can change Pi, the
# start script or the rest of the image. Its home holds Pi's own settings (~/.pi/agent).
USER node
WORKDIR /work
ENTRYPOINT ["/usr/local/bin/start-run"]
