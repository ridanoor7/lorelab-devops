# LoreLab frontend (tier 1). Stage 1 builds/checks the static site with Node; stage 2 serves it with nginx.
FROM node:22-alpine AS build
WORKDIR /src
COPY package.json build.js ./
COPY public/ public/
RUN npm run build

FROM nginx:1.27-alpine
ENV BACKEND_HOST=backend:5000
# nginx's own start script runs envsubst on /etc/nginx/templates/*.template -> /etc/nginx/conf.d/
COPY nginx.conf.template /etc/nginx/templates/default.conf.template
COPY --from=build /src/dist/ /usr/share/nginx/html/
EXPOSE 80
HEALTHCHECK --interval=15s --timeout=5s --retries=5 CMD wget -q -O /dev/null http://127.0.0.1/ || exit 1
