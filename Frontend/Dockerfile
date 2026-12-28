# Campus Pulse Frontend: production build served by nginx.
# For development use `npm run dev` (Vite dev server) instead.

FROM node:24-alpine AS build
WORKDIR /app

COPY package.json package-lock.json ./
RUN npm ci

COPY . .

# Vite puts VITE_* values into the bundle when it builds. Left empty, the app
# calls the API on the same host at port 8000 (see src/api/axios.js).
ARG VITE_API_BASE_URL=
ENV VITE_API_BASE_URL=$VITE_API_BASE_URL
RUN npm run build

FROM nginx:1.29-alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
