# Build recipe for Render's Docker service. It contains no application source
# and no secrets: the private source is cloned at build time through a
# Render-provided BuildKit secret mount, then unpacked into an isolated build
# directory with the same layout as apps/api/Dockerfile.
FROM node:22-bookworm-slim AS build

RUN apt-get update \
  && apt-get install -y --no-install-recommends git openssl ca-certificates \
  && rm -rf /var/lib/apt/lists/*

WORKDIR /src
RUN --mount=type=secret,id=github_token,dst=/tmp/github_token,required=true \
  git -c credential.helper='!f() { echo username=x-access-token; echo "password=$(cat /tmp/github_token)"; }; f' \
    clone --depth 1 --branch main https://github.com/Hayredin950/syncourse.git source \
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
