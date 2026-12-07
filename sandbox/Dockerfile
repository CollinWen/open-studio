# The harness image: what every assistant sandbox has before any run starts.
# Pi, git and a few tools; nothing about a particular run, and no keys. At
# start, start-run.sh fetches the run's setup from the studio with the run
# token (skills, studio connection, prompt) and runs it.
#
# The model key (e.g. OPENROUTER_API_KEY) and Pi's model choice belong to
# whoever runs this container, never to the studio: pass them at run time
# (docker run -e, or Fly secrets on the app that runs it). See README.md.
FROM node:24-bookworm-slim

RUN apt-get update \
  && apt-get install -y --no-install-recommends bash ca-certificates curl git ripgrep python3 \
  && rm -rf /var/lib/apt/lists/*
# Pinned: the sandbox setup relies on Pi's MCP support and Agent Skills (1.6 or later).
RUN npm install -g --ignore-scripts @earendil-works/pi-coding-agent@1.6.1

COPY start-run.sh /usr/local/bin/start-run
# Strip Windows line endings, in case the image is built from a checkout that added them: with
# "#!/bin/sh\r" as its first line the script can't start ("No such file or directory").
RUN sed -i 's/\r$//' /usr/local/bin/start-run \
  && chmod 755 /usr/local/bin/start-run && mkdir /work && chown node:node /work

# The assistant runs as the image's unprivileged user, so nothing it does can change Pi, the
# start script or the rest of the image. Its home holds Pi's own settings (~/.pi/agent).
USER node
WORKDIR /work
ENTRYPOINT ["start-run"]
