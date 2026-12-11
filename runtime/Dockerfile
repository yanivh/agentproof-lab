# The Agent runtime's container. Build it from this folder: docker build -t agentproof-runtime runtime/
#
# It carries the runtime's copy of the schema files (Spec C1, decision 1). The folder
# with the Agent definition is mounted at /agentproof, and the runtime is started in it.

FROM node:24-slim AS build
WORKDIR /runtime
COPY package.json package-lock.json ./
RUN npm ci
COPY tsconfig.json tsconfig.build.json ./
COPY src ./src
RUN npm run build && npm prune --omit=dev

FROM node:24-slim
WORKDIR /runtime
COPY --from=build /runtime/node_modules ./node_modules
COPY --from=build /runtime/dist ./dist
COPY package.json ./
COPY schemas ./schemas

# The runtime's SQLite file, with the Turn records, is kept in /data and not in the mounted
# folder. Mount a volume here to keep it when the container is removed. The folder belongs
# to the user the runtime runs as, and a new named volume takes that over.
RUN mkdir /data && chown node:node /data
VOLUME /data

USER node
WORKDIR /agentproof
EXPOSE 8000
# Inside a container the runtime must listen on every address. Whoever publishes the port
# decides who can reach it: POST /turn has no login.
# Node.js 24 still calls its built-in SQLite experimental and would say so at every start.
ENTRYPOINT ["node", "--disable-warning=ExperimentalWarning", "/runtime/dist/main.js", "--host", "0.0.0.0", "--sqlite-file", "/data/runtime.sqlite"]
