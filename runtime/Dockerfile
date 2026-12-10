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

USER node
WORKDIR /agentproof
EXPOSE 8000
# Inside a container the runtime must listen on every address. Whoever publishes the port
# decides who can reach it: POST /turn has no login.
ENTRYPOINT ["node", "/runtime/dist/main.js", "--host", "0.0.0.0"]
