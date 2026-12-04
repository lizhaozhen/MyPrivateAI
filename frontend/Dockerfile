FROM node:22-alpine

WORKDIR /app

COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci

COPY frontend/ ./

EXPOSE 5173
CMD ["./node_modules/.bin/next", "dev", "--hostname", "0.0.0.0", "--port", "5173"]
