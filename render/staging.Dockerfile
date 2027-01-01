# Staging build recipe for Render. It mirrors render/Dockerfile but clones the
# private application repository with the read-only GitHub deploy key supplied
# as the Render BuildKit secret `source_read_key`, because the Render GitHub
# connection for the former staging service lost access to the private repo.
FROM node:22-bookworm-slim AS build

RUN apt-get update \
  && apt-get install -y --no-install-recommends git openssh-client openssl ca-certificates \
  && rm -rf /var/lib/apt/lists/*

WORKDIR /src
COPY github_known_hosts /root/.ssh/known_hosts
RUN --mount=type=secret,id=source_read_key,dst=/tmp/source_read_key,required=true \
  sh -c 'set -eu; \
    install -m 600 /tmp/source_read_key /tmp/deploy_key; \
    if [ -n "$(tail -c1 /tmp/deploy_key)" ]; then echo >> /tmp/deploy_key; fi; \
    GIT_SSH_COMMAND="ssh -i /tmp/deploy_key -o IdentitiesOnly=yes -o UserKnownHostsFile=/root/.ssh/known_hosts -o StrictHostKeyChecking=yes" \
      git clone --depth 1 --branch main git@github.com:Hayredin950/syncourse.git source; \
    rm -f /tmp/deploy_key' \
  && git -C /src/source rev-parse HEAD > /tmp/build-commit \
  && mv /src/source/apps/api /app \
  && cp /tmp/build-commit /app/build-commit \
  && rm -rf /src

WORKDIR /app
RUN npm install --no-audit --no-fund --ignore-scripts
RUN npx prisma generate
RUN npm run build

FROM node:22-bookworm-slim AS runtime
WORKDIR /app

RUN apt-get update \
  && apt-get install -y --no-install-recommends openssl ca-certificates \
  && rm -rf /var/lib/apt/lists/*

ENV NODE_ENV=production
ENV PORT=10000

COPY --from=build /app/node_modules ./node_modules
COPY --from=build /app/dist ./dist
COPY --from=build /app/prisma ./prisma
COPY --from=build /app/assets ./assets
COPY --from=build /app/package.json ./package.json
COPY --from=build /app/build-commit ./build-commit

EXPOSE 10000
CMD ["node", "dist/main.js"]
